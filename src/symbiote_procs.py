"""SH12, the quiet program watcher: which programs open and close. No window, no console, nothing started.

A "use" is one run of a program that you actually had in front: it counts once from when the program starts until it
closes. Switching away and back does not count, and a program that only runs in the background never counts.

Files in the data folder:
  program_uses.json   how many uses each program has, and which open ones are already counted (written only here)
  programs.jsonl      one line when a use is counted and one when that program closes
Windows only; elsewhere it logs one line and does not start. Settings (config.json): programs_enabled,
programs_poll_seconds.
"""
import os, json, time, threading

import symbiote_paths
import symbiote_front

CLOSED_AFTER = 10.0       # gone this long counts as closed, so a program restarting itself is not two uses
SAME_BOOT = 120.0         # boot times closer than this are the same start of the PC
USES_FILE, LOG_FILE = 'program_uses.json', 'programs.jsonl'


def windows_running():
    """Returns (running(), booted_at()). running() is the set of program names now running, lower case."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)

    class ENTRY(ctypes.Structure):
        _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                    ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
                    ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', wintypes.LONG), ('dwFlags', wintypes.DWORD),
                    ('szExeFile', wintypes.WCHAR * 260)]

    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Process32FirstW.argtypes = k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ENTRY)]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.GetTickCount64.restype = ctypes.c_ulonglong

    def running():
        snap = k32.CreateToolhelp32Snapshot(0x00000002, 0)        # processes
        if snap == wintypes.HANDLE(-1).value:
            raise OSError('could not list programs (%d)' % ctypes.get_last_error())
        try:
            e = ENTRY()
            e.dwSize = ctypes.sizeof(ENTRY)
            out, ok = set(), k32.Process32FirstW(snap, ctypes.byref(e))
            while ok:
                out.add(e.szExeFile.lower())
                ok = k32.Process32NextW(snap, ctypes.byref(e))
            return out
        finally:
            k32.CloseHandle(snap)

    return running, lambda: time.time() - k32.GetTickCount64() / 1000.0


def read_uses(data_dir):
    try:
        with open(os.path.join(data_dir, USES_FILE), encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get('uses'), dict):
            return d
    except (OSError, ValueError):
        pass
    return {'uses': {}, 'open': [], 'booted_at': None}


class ProgramWatcher:
    def __init__(self, front_fn, running, booted_at, data_dir=None, cfg_fn=lambda: {}, now=time.time):
        """front_fn() -> the program in front right now, or None (nothing in front, or you are away)."""
        self.front_fn, self.running, self.cfg_fn, self.now = front_fn, running, cfg_fn, now
        self.data_dir = data_dir or symbiote_paths.data_dir()
        self.stop = threading.Event()
        self.log = symbiote_front.get_logger()
        self.state = read_uses(self.data_dir)
        boot = booted_at()
        old = self.state.get('booted_at')
        if old is None or abs(boot - old) > SAME_BOOT:
            self.state['open'] = []                      # the PC was restarted: everything that was open has closed
        self.state['booted_at'] = boot
        self.counted = set(self.state.get('open') or [])
        self.gone_since = {}
        self.errors = 0

    def _append(self, kind, exe, t):
        with open(os.path.join(self.data_dir, LOG_FILE), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'t': round(t, 3), 'type': kind, 'exe': exe}) + '\n')

    def _save(self):
        self.state['open'] = sorted(self.counted)
        tmp = os.path.join(self.data_dir, USES_FILE + '.tmp')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(self.state, f)
        os.replace(tmp, os.path.join(self.data_dir, USES_FILE))

    def tick(self):
        t, running, changed = self.now(), self.running(), False
        for exe in list(self.counted):
            if exe in running:
                self.gone_since.pop(exe, None)
            elif t - self.gone_since.setdefault(exe, t) >= CLOSED_AFTER:
                self.counted.discard(exe)
                self.gone_since.pop(exe, None)
                self._append('close', exe, t)
                changed = True
        front = (self.front_fn() or '').lower()
        if front.endswith('.exe') and front in running and front not in self.counted:
            self.counted.add(front)
            self.state['uses'][front] = self.state['uses'].get(front, 0) + 1
            self._append('use', front, t)
            changed = True
        if changed:
            self._save()
        return changed

    def run(self):
        self.log.info('program watcher started')
        while not self.stop.is_set():
            cfg = self.cfg_fn()
            try:
                if cfg.get('programs_enabled', True):
                    self.tick()
            except Exception:
                self.errors += 1
                self.log.exception('program watcher failed (%d so far)', self.errors)
                if self.errors > 50:
                    self.log.error('program watcher giving up after 50 errors')
                    return
            self.stop.wait(float(cfg.get('programs_poll_seconds', 3.0)))

    def close(self):
        self.stop.set()


def front_of(sampler):
    """The program the front sampler saw last, or None when you are away."""
    key = getattr(sampler, 'last_key', None)
    return key[0] if key and not key[2] else None


def start(cfg_fn, sampler):
    log = symbiote_front.get_logger()
    if os.name != 'nt':
        log.info('program watcher: not Windows, nothing to read')
        return None
    running, booted_at = windows_running()
    w = ProgramWatcher(lambda: front_of(sampler), running, booted_at, symbiote_front.LOG_DIR, cfg_fn)
    threading.Thread(target=w.run, name='programs', daemon=True).start()
    return w
