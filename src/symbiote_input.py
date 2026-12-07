"""Input listener (DC2c). Listens to keys, mouse buttons, wheel and cursor movement and writes ONE line per
minute to input.jsonl (beside front.jsonl). Keys: only the kind of key and the time, never which letter (D-41).
Counts and timings only, no raw events are saved. Windows only; elsewhere it logs one line and stops.
A line is written each time the wall-clock minute changes, so one line = one clock minute (the first and last
line may be partial; 'seconds' says how long). Every failure goes to symbiote_data.log. Settings (config.json):
input_enabled, input_keys_enabled, input_mouse_enabled, input_move_poll_seconds.
"""
import os, sys, time, json, math, threading, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import symbiote_front

TYPING = ('char', 'space', 'enter')
STREAM = TYPING + ('backspace', 'delete')
MODS = {0x10: 'shift', 0xA0: 'shift', 0xA1: 'shift', 0x11: 'ctrl', 0xA2: 'ctrl', 0xA3: 'ctrl',
        0x12: 'alt', 0xA4: 'alt', 0xA5: 'alt', 0x5B: 'win', 0x5C: 'win'}
CHAR_VKS = set(range(0x30, 0x3A)) | set(range(0x41, 0x5B)) | set(range(0x60, 0x6A)) | \
    {0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE, 0xE2, 0x6A, 0x6B, 0x6D, 0x6E, 0x6F}
NAMED = {0x08: 'backspace', 0x2E: 'delete', 0x20: 'space', 0x0D: 'enter', 0x09: 'tab', 0x25: 'arrow', 0x26: 'arrow',
         0x27: 'arrow', 0x28: 'arrow', 0x21: 'pageup', 0x22: 'pagedown', 0x23: 'end', 0x24: 'home', 0x1B: 'esc'}
CTRL_COMBOS = {0x46: 'ctrl+f', 0x43: 'ctrl+c', 0x56: 'ctrl+v', 0x58: 'ctrl+x', 0x5A: 'ctrl+z', 0x53: 'ctrl+s',
               0x09: 'ctrl+tab', 0xBB: 'zoom_in', 0x6B: 'zoom_in', 0xBD: 'zoom_out', 0x6D: 'zoom_out',
               0x30: 'zoom_reset', 0x60: 'zoom_reset'}
ALT_COMBOS = {0x09: 'alt+tab', 0x25: 'alt+left', 0x27: 'alt+right'}
DOUBLE_S, DOUBLE_PX = 0.5, 6
RAGE_N, RAGE_S, RAGE_PX = 4, 1.5, 12
DRAG_PX = 8


def category(vk):
    if vk in CHAR_VKS:
        return 'char'
    if vk in NAMED:
        return NAMED[vk]
    return 'fkey' if 0x70 <= vk <= 0x87 else 'other'


class KeyClassifier:
    """Raw key event -> (category, shortcut-or-None, is_auto_repeat). No letter ever leaves this class."""

    def __init__(self):
        self.mod_down, self.down = set(), set()

    def has(self, mod):
        return any(MODS.get(v) == mod for v in self.mod_down)

    def feed(self, vk, down):
        if vk in MODS:
            (self.mod_down.add if down else self.mod_down.discard)(vk)
            return 'modifier', None, False
        repeat = down and vk in self.down
        (self.down.add if down else self.down.discard)(vk)
        cat, combo = category(vk), None
        if down and not repeat:
            if self.has('ctrl') and not self.has('alt'):
                combo = CTRL_COMBOS.get(vk, 'ctrl+other')
            elif self.has('alt') and not self.has('ctrl'):
                combo = ALT_COMBOS.get(vk, 'alt+other')
            elif self.has('win'):
                combo = 'screenshot' if (vk == 0x53 and self.has('shift')) else 'win+key'
            if vk == 0x2C:
                combo = 'screenshot'
            if combo:
                cat = 'shortcut'
        return cat, combo, repeat


class Aggregator:
    """Pure logic, no Windows calls. Feed events; flush(minute_start) returns one record and resets."""

    def __init__(self):
        self.kc = KeyClassifier()
        self.reset()
        self.clicks_hist = collections.deque(maxlen=RAGE_N)
        self.last_left = None
        self.down_pos = None
        self.last_pos = None

    def reset(self):
        self.keys = collections.Counter()
        self.shortcuts = collections.Counter()
        self.auto_repeat = 0
        self.key_times = []
        self.clicks = collections.Counter()
        self.double_clicks = self.rage_clicks = self.drags = 0
        self.mouse_px = 0.0
        self.moves = 0
        self.scroll_events = 0
        self.notches_down = self.notches_up = 0.0
        self.hscroll_events = 0
        self.ctrl_wheel = 0
        self.scroll_times = []

    def key(self, vk, down, t):
        cat, combo, rep = self.kc.feed(vk, down)
        if cat == 'modifier' or not down:
            return
        if rep:
            self.auto_repeat += 1
            return
        self.keys[cat] += 1
        if combo:
            self.shortcuts[combo] += 1
        if cat in STREAM:
            self.key_times.append(t)

    def button(self, name, down, x, y, t):
        if not down:
            if name == 'left' and self.down_pos and math.hypot(x - self.down_pos[0], y - self.down_pos[1]) >= DRAG_PX:
                self.drags += 1
            if name == 'left':
                self.down_pos = None
            return
        self.clicks[name] += 1
        if name != 'left':
            return
        self.down_pos = (x, y)
        ll = self.last_left
        if ll and t - ll[0] <= DOUBLE_S and math.hypot(x - ll[1], y - ll[2]) <= DOUBLE_PX:
            self.double_clicks += 1
            self.last_left = None
        else:
            self.last_left = (t, x, y)
        h = self.clicks_hist
        h.append((t, x, y))
        if len(h) == RAGE_N and h[-1][0] - h[0][0] <= RAGE_S and \
                all(math.hypot(p[1] - h[0][1], p[2] - h[0][2]) <= RAGE_PX for p in h):
            self.rage_clicks += 1
            h.clear()

    def wheel(self, delta, horizontal, ctrl, t):
        if horizontal:
            self.hscroll_events += 1
            return
        self.scroll_events += 1
        self.scroll_times.append(t)
        n = abs(delta) / 120.0
        if delta < 0:
            self.notches_down += n
        else:
            self.notches_up += n
        if ctrl:
            self.ctrl_wheel += 1

    def move(self, x, y):
        if self.last_pos is not None:
            d = math.hypot(x - self.last_pos[0], y - self.last_pos[1])
            if d > 0:
                self.mouse_px += d
                self.moves += 1
        self.last_pos = (x, y)

    def flush(self, t_start, seconds):
        typing = sum(self.keys[k] for k in STREAM)
        rec = {'t': round(t_start, 3), 'type': 'input', 'seconds': round(seconds, 1),
               'keys': dict(self.keys), 'typing_keys': typing, 'backspaces': self.keys['backspace'],
               'shortcuts': dict(self.shortcuts), 'auto_repeat': self.auto_repeat,
               'typing_first': round(min(self.key_times), 3) if self.key_times else None,
               'typing_last': round(max(self.key_times), 3) if self.key_times else None,
               'mouse_px': round(self.mouse_px), 'moves': self.moves, 'clicks': dict(self.clicks),
               'double_clicks': self.double_clicks, 'rage_clicks': self.rage_clicks, 'drags': self.drags,
               'scroll_events': self.scroll_events, 'notches_down': round(self.notches_down, 1),
               'notches_up': round(self.notches_up, 1), 'hscroll_events': self.hscroll_events,
               'ctrl_wheel': self.ctrl_wheel}
        self.reset()
        return rec


def windows_hooks(agg, lock, cfg_fn, log):
    """Starts the low-level hooks on their own thread. Returns (thread, stop_fn) or raises."""
    import ctypes as ct
    from ctypes import wintypes as wt
    u, k = ct.WinDLL('user32', use_last_error=True), ct.WinDLL('kernel32', use_last_error=True)
    state = {'tid': None, 'error': None}
    ready = threading.Event()

    def run():
        try:
            HOOKPROC = ct.WINFUNCTYPE(ct.c_ssize_t, ct.c_int, wt.WPARAM, wt.LPARAM)
            u.SetWindowsHookExW.argtypes = [ct.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
            u.SetWindowsHookExW.restype = wt.HHOOK
            u.CallNextHookEx.argtypes = [wt.HHOOK, ct.c_int, wt.WPARAM, wt.LPARAM]
            u.CallNextHookEx.restype = ct.c_ssize_t
            u.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
            k.GetModuleHandleW.argtypes = [wt.LPCWSTR]
            k.GetModuleHandleW.restype = wt.HMODULE
            u.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]

            class KBD(ct.Structure):
                _fields_ = [('vk', wt.DWORD), ('scan', wt.DWORD), ('flags', wt.DWORD), ('time', wt.DWORD), ('extra', ct.c_size_t)]

            class MSL(ct.Structure):
                _fields_ = [('pt', wt.POINT), ('data', wt.DWORD), ('flags', wt.DWORD), ('time', wt.DWORD), ('extra', ct.c_size_t)]
            names = {0x201: ('left', True), 0x202: ('left', False), 0x204: ('right', True), 0x205: ('right', False),
                     0x207: ('middle', True), 0x208: ('middle', False)}

            def kb_proc(n, w, l):
                try:
                    if n == 0 and w in (0x100, 0x101, 0x104, 0x105) and cfg_fn().get('input_keys_enabled', True):
                        vk = ct.cast(l, ct.POINTER(KBD)).contents.vk
                        with lock:
                            agg.key(vk, w in (0x100, 0x104), time.time())
                except Exception:
                    pass
                return u.CallNextHookEx(None, n, w, l)

            def ms_proc(n, w, l):
                try:
                    if n == 0 and w != 0x200 and cfg_fn().get('input_mouse_enabled', True):
                        m = ct.cast(l, ct.POINTER(MSL)).contents
                        t = time.time()
                        with lock:
                            if w in names:
                                agg.button(names[w][0], names[w][1], m.pt.x, m.pt.y, t)
                            elif w in (0x20B, 0x20C):
                                if w == 0x20B:
                                    agg.clicks['back' if (m.data >> 16) == 1 else 'forward'] += 1
                            elif w in (0x20A, 0x20E):
                                agg.wheel(ct.c_short(m.data >> 16).value, w == 0x20E, agg.kc.has('ctrl'), t)
                except Exception:
                    pass
                return u.CallNextHookEx(None, n, w, l)
            state['kb'], state['ms'] = HOOKPROC(kb_proc), HOOKPROC(ms_proc)   # keep references alive
            hmod = k.GetModuleHandleW(None)
            h1 = u.SetWindowsHookExW(13, state['kb'], hmod, 0)
            h2 = u.SetWindowsHookExW(14, state['ms'], hmod, 0)
            if not h1 or not h2:
                raise OSError('could not install hooks (error %d)' % ct.get_last_error())
            state['tid'] = k.GetCurrentThreadId()
            ready.set()
            msg = wt.MSG()
            while u.GetMessageW(ct.byref(msg), None, 0, 0) > 0:
                u.TranslateMessage(ct.byref(msg))
                u.DispatchMessageW(ct.byref(msg))
            u.UnhookWindowsHookEx(h1)
            u.UnhookWindowsHookEx(h2)
        except Exception as e:
            state['error'] = '%s: %s' % (type(e).__name__, e)
            ready.set()

    th = threading.Thread(target=run, name='input-hooks', daemon=True)
    th.start()
    ready.wait(5.0)
    if state['error'] or not state['tid']:
        raise OSError(state['error'] or 'hooks did not start in 5 s')

    def stop():
        u.PostThreadMessageW(state['tid'], 0x12, 0, 0)

    def cursor():
        pt = wt.POINT()
        u.GetCursorPos(ct.byref(pt))
        return pt.x, pt.y
    return th, stop, cursor


class InputListener:
    def __init__(self, cfg_fn=lambda: {}, now=time.time, out_dir=None):
        self.cfg_fn, self.now = cfg_fn, now
        self.out_dir = out_dir or symbiote_front.LOG_DIR
        self.agg, self.lock = Aggregator(), threading.Lock()
        self.stop_ev = threading.Event()
        self.thread = None
        self.hook_stop = None
        self.cursor = None
        self.errors = 0
        self.t_start = self.now()
        self.log = symbiote_front.get_logger()

    def path(self):
        return os.path.join(self.out_dir, 'input.jsonl')

    def flush(self):
        t = self.now()
        with self.lock:
            rec = self.agg.flush(self.t_start, t - self.t_start)
        self.t_start = t
        with open(self.path(), 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        return rec

    def poll_move(self):
        if self.cursor and self.cfg_fn().get('input_mouse_enabled', True):
            x, y = self.cursor()
            with self.lock:
                self.agg.move(x, y)

    def run(self):
        self.log.info('input listener started')
        while not self.stop_ev.is_set():
            cfg = self.cfg_fn()
            try:
                if cfg.get('input_enabled', True):
                    self.poll_move()
                    if int(self.now() // 60) != int(self.t_start // 60):
                        self.flush()
            except Exception:
                self.errors += 1
                self.log.exception('input listener tick failed (%d so far)', self.errors)
                if self.errors > 50:
                    self.log.error('input listener giving up after 50 errors')
                    return
            self.stop_ev.wait(float(cfg.get('input_move_poll_seconds', 0.1)))
        try:
            self.flush()
        except Exception:
            self.log.exception('input listener final flush failed')
        self.log.info('input listener stopped')

    def start(self):
        if os.name != 'nt':
            self.log.info('input listener: not Windows, nothing to read')
            return False
        try:
            _, self.hook_stop, self.cursor = windows_hooks(self.agg, self.lock, self.cfg_fn, self.log)
        except Exception:
            self.log.exception('input listener could not start')
            return False
        self.thread = threading.Thread(target=self.run, name='input', daemon=True)
        self.thread.start()
        return True

    def close(self):
        self.stop_ev.set()
        if self.hook_stop:
            try:
                self.hook_stop()
            except Exception:
                pass
        if self.thread:
            self.thread.join(2.0)


def start(cfg_fn):
    s = InputListener(cfg_fn)
    s.start()
    return s
