"""Device reader (DC2f). Reads three things the time table needs and writes ONE line per wall-clock minute to
device.jsonl (beside input.jsonl): sound (which programs make sound, in seconds), lock (seconds the screen was
locked) and battery (percent, plugged in, charger changes). Nothing here is a verdict; it only counts.
Windows only; elsewhere it logs one line and stops. Every failure goes to symbiote_data.log.
Sound needs the optional package pycaw; without it `sound` is null (no data), which is not the same as silence.
Settings (config.json): device_enabled, device_poll_seconds, device_sound_enabled.

A line:  {"t": minute_start, "seconds": covered, "samples": n,
          "sound_secs": null | seconds any program was audible, "sound_programs": {exe: secs},
          "sound_known": bool, "locked_secs": null | seconds locked, "lock_known": bool,
          "has_battery": bool|null, "battery_percent": int|null, "plugged_in": bool|null, "plug_changes": n}
"""
import os, sys, time, json, threading, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import symbiote_front


class Aggregator:
    """Samples in, one minute line out. A sample is a dict: audio (list of exe names, or None = unknown),
    locked (bool or None), has_battery, battery_percent, plugged_in. dt = seconds this sample stands for."""

    def __init__(self):
        self.reset()
        self.last_plug = None          # carried across minutes so a change on a minute boundary is not lost

    def reset(self):
        self.n = 0
        self.snd_known = self.lock_known = 0.0
        self.snd_secs = 0.0
        self.progs = collections.Counter()
        self.locked = 0.0
        self.batt = {}
        self.plug_changes = 0

    def sample(self, s, dt):
        self.n += 1
        a = s.get('audio')
        if a is not None:
            self.snd_known += dt
            if a:
                self.snd_secs += dt
                for p in a:
                    self.progs[p] += dt
        lk = s.get('locked')
        if lk is not None:
            self.lock_known += dt
            if lk:
                self.locked += dt
        for k in ('has_battery', 'battery_percent', 'plugged_in'):
            if s.get(k) is not None:
                self.batt[k] = s[k]
        pl = s.get('plugged_in')
        if pl is not None:
            if self.last_plug is not None and pl != self.last_plug:
                self.plug_changes += 1
            self.last_plug = pl

    def flush(self, t_start, seconds):
        r = {'t': float(int(t_start // 60) * 60),
             'seconds': round(seconds, 1), 'samples': self.n,
             'sound_known': self.snd_known > 0,
             'sound_secs': round(self.snd_secs, 1) if self.snd_known > 0 else None,
             'sound_programs': {k: round(v, 1) for k, v in self.progs.most_common(8)},
             'lock_known': self.lock_known > 0,
             'locked_secs': round(self.locked, 1) if self.lock_known > 0 else None,
             'has_battery': self.batt.get('has_battery'), 'battery_percent': self.batt.get('battery_percent'),
             'plugged_in': self.batt.get('plugged_in'), 'plug_changes': self.plug_changes}
        self.reset()
        return r


def windows_readers(cfg_fn, log):
    """Returns {'locked': fn, 'battery': fn, 'audio': fn}. Each fn returns None when it cannot read."""
    import ctypes as ct
    from ctypes import wintypes as wt
    u, k = ct.windll.user32, ct.windll.kernel32
    u.OpenInputDesktop.restype = wt.HANDLE

    class SPS(ct.Structure):
        _fields_ = [('ac', ct.c_ubyte), ('flag', ct.c_ubyte), ('pct', ct.c_ubyte), ('sys', ct.c_ubyte),
                    ('life', wt.DWORD), ('full', wt.DWORD)]

    def locked():
        try:
            h = u.OpenInputDesktop(0, False, 0x100)     # fails while the lock screen has the input desktop
            if h:
                u.CloseDesktop(h)
            return not h
        except Exception:
            return None

    def battery():
        try:
            p = SPS()
            if not k.GetSystemPowerStatus(ct.byref(p)):
                return None
            return {'has_battery': p.flag != 128, 'battery_percent': None if p.pct == 255 else int(p.pct),
                    'plugged_in': {0: False, 1: True}.get(p.ac)}
        except Exception:
            return None

    state = {'fail': 0, 'warned': False}

    def audio():
        if state['fail'] >= 3 or not cfg_fn().get('device_sound_enabled', True):
            return None
        try:
            from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
        except Exception:
            if not state['warned']:
                log.info('device reader: sound unavailable (pip install pycaw); sound will be null')
                state['warned'] = True
            state['fail'] = 99
            return None
        try:
            out = set()
            for sess in AudioUtilities.GetAllSessions():
                p = sess.Process
                if not p:
                    continue
                try:
                    peak = sess._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue()
                except Exception:
                    peak = 1.0 if getattr(sess, 'State', 0) == 1 else 0.0
                if peak > 0.001:
                    out.add(p.name().lower())
            state['fail'] = 0
            return sorted(out)
        except Exception as ex:
            state['fail'] += 1
            log.warning('device reader: sound read failed (%s: %s)', type(ex).__name__, ex)
            return None

    return {'locked': locked, 'battery': battery, 'audio': audio}


class DeviceReader:
    def __init__(self, cfg_fn=lambda: {}, now=time.time, out_dir=None, readers=None):
        self.cfg_fn, self.now = cfg_fn, now
        self.out_dir = out_dir or symbiote_front.LOG_DIR
        self.readers = readers
        self.agg = Aggregator()
        self.stop_ev = threading.Event()
        self.thread = None
        self.errors = 0
        self.t_start = self.t_last = self.now()
        self.t_battery = -1e9
        self.battery = {}
        self.log = symbiote_front.get_logger()

    def path(self):
        return os.path.join(self.out_dir, 'device.jsonl')

    def flush(self):
        t = self.now()
        rec = self.agg.flush(self.t_start, t - self.t_start)
        self.t_start = t
        with open(self.path(), 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        return rec

    def tick(self):
        """One sample, then a flush when the wall-clock minute changed."""
        t = self.now()
        dt = max(0.0, min(t - self.t_last, 30.0))      # a long gap (sleep) is not counted as sound or lock
        self.t_last = t
        s = {'locked': self.readers['locked'](), 'audio': self.readers['audio']()}
        if t - self.t_battery >= 30:                   # battery changes slowly
            self.t_battery = t
            self.battery = self.readers['battery']() or {}
        s.update(self.battery)
        self.agg.sample(s, dt)
        if int(t // 60) != int(self.t_start // 60):
            self.flush()

    def run(self):
        self.log.info('device reader started')
        while not self.stop_ev.is_set():
            cfg = self.cfg_fn()
            try:
                if cfg.get('device_enabled', True):
                    self.tick()
            except Exception:
                self.errors += 1
                self.log.exception('device reader tick failed (%d so far)', self.errors)
                if self.errors > 50:
                    self.log.error('device reader giving up after 50 errors')
                    return
            self.stop_ev.wait(max(1.0, float(cfg.get('device_poll_seconds', 5.0))))
        try:
            self.flush()
        except Exception:
            self.log.exception('device reader final flush failed')
        self.log.info('device reader stopped')

    def start(self):
        if os.name != 'nt':
            self.log.info('device reader: not Windows, nothing to read')
            return False
        try:
            self.readers = self.readers or windows_readers(self.cfg_fn, self.log)
        except Exception:
            self.log.exception('device reader could not start')
            return False
        self.thread = threading.Thread(target=self.run, name='device', daemon=True)
        self.thread.start()
        return True

    def close(self):
        self.stop_ev.set()
        if self.thread:
            self.thread.join(2.0)


def start(cfg_fn):
    s = DeviceReader(cfg_fn)
    s.start()
    return s
