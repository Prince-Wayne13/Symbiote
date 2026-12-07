"""Front-window sampler (DC2). Reads which program and window is in front, and how long you have been idle,
every second, and writes a line to front.jsonl (beside browser_tabs.jsonl) when something changes and at
least every `front_heartbeat_seconds`. Windows only; on other systems it logs one line and stops.
Every failure goes to symbiote_data.log (same folder) so a crash can be read there.
Settings (config.json): front_enabled, front_poll_seconds, front_heartbeat_seconds.
"""
import os, sys, time, json, threading, logging

import symbiote_paths

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = symbiote_paths.data_dir()      # SH8: the user's folder, not beside the program


def get_logger():
    lg = logging.getLogger('symbiote_data')
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        try:
            h = logging.FileHandler(os.path.join(LOG_DIR, 'symbiote_data.log'), encoding='utf-8')
            h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
            lg.addHandler(h)
        except OSError:
            lg.addHandler(logging.StreamHandler())
    return lg


def log_uncaught(part):
    """Any error nothing else caught (main thread or a background thread) goes to symbiote_data.log with its traceback."""
    lg = get_logger()
    old_sys, old_thread = sys.excepthook, threading.excepthook

    def on_main(kind, value, tb):
        if not issubclass(kind, KeyboardInterrupt):
            lg.error('%s: unexpected error', part, exc_info=(kind, value, tb))
        old_sys(kind, value, tb)

    def on_thread(args):
        lg.error('%s: unexpected error in thread %s', part, getattr(args.thread, 'name', '?'),
                 exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        old_thread(args)
    sys.excepthook, threading.excepthook = on_main, on_thread


def windows_sample():
    """Returns a function () -> (exe, title, idle_seconds) or None when no window is in front."""
    import ctypes
    from ctypes import wintypes
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    u32.GetForegroundWindow.restype = wintypes.HWND
    k32.GetTickCount.restype = wintypes.DWORD
    k32.OpenProcess.restype = wintypes.HANDLE

    class LII(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.UINT), ('dwTime', wintypes.DWORD)]

    def sample():
        hwnd = u32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe = ''
        h = k32.OpenProcess(0x1000, False, pid.value)
        if h:
            size, buf = wintypes.DWORD(520), ctypes.create_unicode_buffer(520)
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                exe = os.path.basename(buf.value).lower()
            k32.CloseHandle(h)
        n = u32.GetWindowTextLengthW(hwnd)
        tb = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(hwnd, tb, n + 1)
        li = LII()
        li.cbSize = ctypes.sizeof(LII)
        u32.GetLastInputInfo(ctypes.byref(li))
        idle = ((k32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0
        return exe, tb.value, idle
    return sample


class FrontSampler:
    def __init__(self, cfg_fn=lambda: {}, sample=None, now=time.time):
        self.cfg_fn, self.sample, self.now = cfg_fn, sample, now
        self.stop = threading.Event()
        self.thread = None
        self.last_key, self.last_write, self.errors = None, 0.0, 0
        self.log = get_logger()

    def path(self):
        return os.path.join(LOG_DIR, 'front.jsonl')

    def tick(self):
        """One reading. Writes a line if the program/title changed, idle flipped, or the heartbeat is due."""
        cfg = self.cfg_fn()
        s = self.sample()
        t = self.now()
        exe, title, idle = s if s else ('', '', 0.0)
        away = idle >= float(cfg.get('front_idle_seconds', 120))
        key = (exe, title, away)
        beat = float(cfg.get('front_heartbeat_seconds', 30))
        if key == self.last_key and t - self.last_write < beat:
            return False
        rec = {'t': round(t, 3), 'type': 'front', 'exe': exe, 'title': title[:300], 'idle': round(idle, 1), 'away': away}
        with open(self.path(), 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        self.last_key, self.last_write = key, t
        return True

    def run(self):
        self.log.info('front sampler started')
        while not self.stop.is_set():
            cfg = self.cfg_fn()
            try:
                if cfg.get('front_enabled', True):
                    self.tick()
            except Exception:
                self.errors += 1
                self.log.exception('front sampler tick failed (%d so far)', self.errors)
                if self.errors > 50:
                    self.log.error('front sampler giving up after 50 errors')
                    return
            self.stop.wait(float(cfg.get('front_poll_seconds', 1.0)))
        self.log.info('front sampler stopped')

    def start(self):
        if self.sample is None:
            if os.name != 'nt':
                self.log.info('front sampler: not Windows, nothing to read')
                return False
            try:
                self.sample = windows_sample()
            except Exception:
                self.log.exception('front sampler could not start')
                return False
        self.thread = threading.Thread(target=self.run, name='front', daemon=True)
        self.thread.start()
        return True


def start(cfg_fn):
    s = FrontSampler(cfg_fn)
    s.start()
    return s
