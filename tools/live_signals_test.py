#!/usr/bin/env python3
"""live_signals_test: watch what you actually do on your Windows laptop and report which Symbiote signals were SEEN.

    python tools/live_signals_test.py                  watch for 10 minutes (default), live feed + final report
    python tools/live_signals_test.py --minutes 30     longer
    python tools/live_signals_test.py --out my.json    where to write the JSON (default: live_signals_results.json)
    python tools/live_signals_test.py --quiet          no live feed, only the final report
    python tools/live_signals_test.py --simulate       fake session (any computer): shows the report format
    python tools/live_signals_test.py --selftest       check the analysis logic on fake data (any computer)

Just use your laptop normally. Press Ctrl+C in this window (or wait) to stop. The JSON is also saved every 30 s.

Every answer in the report comes from what happened during the run: each item says YES (seen, with the numbers)
or NOT SEEN (with what to do to trigger it). NOT SEEN means "you did not do it in this run", not "impossible".

PRIVACY (by design, so the results are safe to send):
  * Keys: only a category is kept (char / backspace / space / arrow / pagedown / ...) plus a few named shortcuts
    (Ctrl+F, Ctrl+C, Ctrl+V, Alt+Tab, Ctrl+Tab, zoom, Alt+Left/Right). Which letters you typed is never stored.
  * Window titles are never stored. Only program names (e.g. code.exe), and a yes/no for "title contains a page number".
  * Nothing leaves the computer. Only the JSON file you choose is written.
Standard library only. Windows only for the live mode (it uses low-level mouse/keyboard hooks that only LISTEN).
"""
import os, sys, re, json, math, time, socket, argparse, platform, threading, collections, statistics

Counter = collections.Counter

# ═════════════════════════ key classification (no letters ever leave this function) ═════════════════════════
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
TYPING = ('char', 'space', 'enter')          # keys that make text
STREAM = TYPING + ('backspace', 'delete')    # keys that count as "typing activity"


def category(vk):
    if vk in CHAR_VKS:
        return 'char'
    if vk in NAMED:
        return NAMED[vk]
    return 'fkey' if 0x70 <= vk <= 0x87 else 'other'


class KeyClassifier:
    """Turns raw key events into (category, shortcut-or-None, is_auto_repeat, hold_seconds). Keeps modifier state."""

    def __init__(self):
        self.mod_down, self.down_t = set(), {}

    def has(self, mod):
        return any(MODS.get(v) == mod for v in self.mod_down)

    def feed(self, vk, down, t):
        if vk in MODS:
            (self.mod_down.add if down else self.mod_down.discard)(vk)
            return 'modifier', None, False, None
        repeat = down and vk in self.down_t
        hold = None
        if down and not repeat:
            self.down_t[vk] = t
        elif not down:
            t0 = self.down_t.pop(vk, None)
            hold = (t - t0) if t0 is not None else None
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
        return cat, combo, repeat, hold


# ═════════════════════════ the analysis (pure logic, no Windows calls) ═════════════════════════
PAGE_RE = re.compile(r'(?i)\b(page|slide)\s*\d+(\s*(of|/)\s*\d+)?|\(\s*\d+\s*(of|/)\s*\d+\s*\)|\[\s*\d+\s*/\s*\d+\s*\]|\b\d+\s+of\s+\d+\b')


def r1(x):
    return round(x, 1)


class Analyzer:
    def __init__(self, t0, live=None, idle_limit=120.0, study=(), distract=(), session_gap=300.0):
        self.t0, self.live, self.idle_limit = t0, live or (lambda t, m: None), idle_limit
        self.study, self.distract, self.session_gap = set(study), set(distract), session_gap
        self.last_t = None
        # apps / windows
        self.exe = self.hwnd = self.rect = self.mon_rect = self.taskbar = None
        self.prog_s, self.pairs, self.title_changes, self.page_title = Counter(), Counter(), Counter(), Counter()
        self.away_s, self.switches, self.last_title = 0.0, 0, None
        self.nwin = []
        self.monitors_seen = set()
        self.width_pct = {}
        self.resizes = self.moves = self.fs_enters = 0
        self.fs_s = self.half_s = 0.0
        self.changing = self.was_full = False
        # idle / sleep
        self.bands, self.gaps, self.wake_at, self.wake_to_input = Counter(), [], None, []
        # mouse
        self.last_pos, self.path, self.speeds = None, 0.0, []
        self.w = None
        self.moving_w, self.wander, self.shake_w, self.text_follow_w = 0, [], 0, 0
        self.still_since, self.hover_counted, self.hover_eps, self.hover_s = None, False, 0, 0.0
        self.zone_s, self.zone, self.zone_enters = Counter(), None, Counter()
        self.clicks, self.doubles, self.rage, self.drags, self.sb_drags, self.nav = Counter(), 0, 0, 0, 0, Counter()
        self.left_hist, self.last_left_t, self.ldown, self.last_rage_t = [], None, None, -99.0
        # scroll
        self.scroll_events, self.scroll_kind, self.scroll_dir = 0, Counter(), Counter()
        self.sb, self.bursts, self.scrollbacks, self.sb_notches = None, [], 0, []
        self.hscroll, self.zoom_actions, self.zoom_last = 0, 0, -99.0
        self.scroll_keys = Counter()
        # keyboard
        self.keys, self.repeats, self.combos = Counter(), Counter(), Counter()
        self.holds, self.gaps_k, self.kbursts, self.kpauses = [], [], [], []
        self.kb = None
        self.last_type_t = None
        self.copy_exe, self.copies, self.pastes, self.paste_pairs = None, 0, 0, Counter()
        # device / context
        self.devices = []
        self.minutes = collections.defaultdict(Counter)
        self._hb = Counter()
        self.last_input_t = None
        # attention / behaviour (derived signals)
        self.sec = collections.defaultdict(Counter)
        self.under = None
        self.typed_by_exe, self.wheel_by_exe, self.wheel_unfocused = Counter(), Counter(), 0
        self.read_exe, self.read_t = None, -99.0
        self.ref_cycles, self.ref_gaps, self.ref_pairs = 0, [], Counter()
        self.pending_resume, self.resume = None, []
        self.stretch, self.stretches, self.longest_stretch = 0.0, [], 0.0
        self.cat_s, self.first_study_t, self.first_dist_t = Counter(), None, None
        self.dist_cur, self.dist_eps = None, []
        self.sess, self.sessions = None, []
        # optional Windows readers (None = not available on this computer)
        self.locked, self.lock_t, self.lock_idle, self.locks, self.lock_known = False, 0.0, 0.0, [], False
        self.audio_s, self.audio_noinput_s, self.audio_known = Counter(), 0.0, False
        self.notif_s, self.notif_known = Counter(), False
        self.layouts, self.layout, self.layout_hwnd, self.layout_changes = set(), None, None, 0
        self.vd_max, self.vd_id, self.vd_switches = 0, None, 0
        self.net = []

    # ───── helpers
    def _min(self, t):
        return self.minutes[int((t - self.t0) // 60)]

    def _sec(self, t):
        return self.sec[int(t - self.t0)]

    def _active(self, t):
        """A real action (typing, scrolling, clicking) happened: closes the 'how long to resume after a switch' timer."""
        if self.pending_resume is not None:
            c = t - self.pending_resume
            if 0 <= c <= 60:
                self.resume.append(c)
            self.pending_resume = None

    def on_net(self, t, up):
        self.net.append((t, bool(up)))

    def _end_session(self):
        z = self.sess
        self.sess = None
        if z:
            self.sessions.append(dict(z))

    def _input(self, t):
        self.last_input_t = t
        if self.wake_at is not None:
            self.wake_to_input.append(t - self.wake_at)
            self.live(t, f'first input {t - self.wake_at:.1f}s after waking up')
            self.wake_at = None

    # ───── events from the hooks
    def on_event(self, ev):
        t, kind = ev[0], ev[1]
        if kind == 'net':                      # background internet check, not user input
            self.on_net(t, ev[2])
            return
        self._input(t)
        if kind == 'key':
            self.on_key(t, *ev[2:])
        elif kind == 'btn':
            self.on_button(t, *ev[2:])
        elif kind == 'wheel':
            self.on_wheel(t, *ev[2:])

    def _close_kburst(self):
        if self.kb:
            self.kbursts.append(tuple(self.kb))
            self.kb = None

    def on_key(self, t, cat, combo, down, repeat, hold):
        if cat == 'modifier':
            return
        if not down:
            if hold is not None and cat in TYPING:
                self.holds.append(hold)
            return
        if repeat:
            self.repeats[cat] += 1
            return
        self.keys[cat] += 1
        m = self._min(t)
        sc = self._sec(t)
        if cat in TYPING:
            m['typed'] += 1
            sc['typed'] += 1
            self.typed_by_exe[self.exe or '?'] += 1
            self._active(t)
            if self.sess and self.sess['first_type'] is None:
                self.sess['first_type'] = t - self.sess['start']
        if cat == 'backspace':
            m['backspace'] += 1
            sc['bs'] += 1
        if cat in ('pageup', 'pagedown', 'home', 'end', 'arrow', 'space'):
            self.scroll_keys[cat] += 1
            if cat in ('pageup', 'pagedown', 'home', 'end'):
                sc['kscroll'] += 1
                self.read_exe, self.read_t = self.exe, t
                self._active(t)
        if cat in STREAM:
            if self.last_type_t is not None and t - self.last_type_t <= 2.0:
                self.gaps_k.append(t - self.last_type_t)
                self.kb[1], self.kb[2] = t, self.kb[2] + 1
            else:
                self._close_kburst()
                if self.last_type_t is not None:
                    self.kpauses.append(t - self.last_type_t)
                self.kb = [t, t, 1, 0]
                if cat in TYPING and self.read_exe and self.exe and self.read_exe != self.exe and t - self.read_t <= 30:
                    self.ref_cycles += 1
                    self.ref_gaps.append(t - self.read_t)
                    self.ref_pairs[f'{self.read_exe} -> {self.exe}'] += 1
                    self.live(t, f'read in {self.read_exe}, now typing in {self.exe}')
            if cat in TYPING:
                self.kb[3] += 1
            self.last_type_t = t
        if combo:
            self.combos[combo] += 1
            self.live(t, f'shortcut: {combo}' + (f' in {self.exe}' if self.exe else ''))
            if combo == 'ctrl+c':
                self.copies += 1
                self.copy_exe = self.exe
            elif combo == 'ctrl+v':
                self.pastes += 1
                self.paste_pairs[f'{self.copy_exe or "?"} -> {self.exe or "?"}'] += 1
            elif combo in ('zoom_in', 'zoom_out', 'zoom_reset'):
                self.zoom_actions += 1
            elif combo in ('alt+left', 'alt+right'):
                self.nav['back' if combo == 'alt+left' else 'forward'] += 1

    def on_button(self, t, name, down, x, y):
        if not down:
            if name == 'left' and self.ldown:
                t0, x0, y0 = self.ldown
                self.ldown = None
                if t - t0 > 0.25 and math.hypot(x - x0, y - y0) > 10:
                    self.drags += 1
                    if self.rect and abs(x0 - self.rect[2]) <= 24 and abs(y - y0) > 30:
                        self.sb_drags += 1
                        self.live(t, 'scrollbar drag')
            return
        self._min(t)['clicks'] += 1
        self._sec(t)['clicks'] += 1
        self._active(t)
        if name in ('back', 'forward'):
            self.nav[name] += 1
            self.live(t, f'mouse {name} button')
            return
        self.clicks[name] += 1
        if name != 'left':
            return
        self.ldown = (t, x, y)
        flag = False                      # did this click pair up with the previous one as a double-click?
        if self.last_left_t is not None and t - self.last_left_t <= 0.5 and t - self.last_rage_t > 2.0:
            self.doubles += 1
            flag = True
        self.last_left_t = t
        self.left_hist = [h for h in self.left_hist if t - h[0] <= 1.5] + [(t, x, y, flag)]
        near = [h for h in self.left_hist if math.hypot(h[1] - x, h[2] - y) <= 40]
        if len(near) >= 4 and t - self.last_rage_t > 2.0:
            self.rage += 1
            self.last_rage_t = t
            self.doubles -= sum(1 for h in near if h[3])      # fast repeated clicking is rage, not a pile of double-clicks
            self.live(t, 'rage click (4+ clicks in 1.5 s)')

    def _close_sburst(self):
        b = self.sb
        if not b:
            return
        self.sb = None
        b['dur'] = max(b['end'] - b['start'], 0.2)
        if self.bursts and b['dir'] == 'up' and self.bursts[-1]['dir'] == 'down' and b['start'] - self.bursts[-1]['end'] <= 10:
            self.scrollbacks += 1
            self.sb_notches.append(b['notches'])
            self._min(b['start'])['scrollbacks'] += 1
        self.bursts.append(b)

    def on_wheel(self, t, delta, horiz, ctrl):
        if horiz:
            self.hscroll += 1
            return
        if ctrl:
            if t - self.zoom_last > 0.6:
                self.zoom_actions += 1
                self.live(t, 'zoom (Ctrl + wheel)')
            self.zoom_last = t
            return
        self.scroll_events += 1
        self._min(t)['wheel'] += 1
        self._sec(t)['wheel'] += 1
        who = self.under or self.exe or '?'          # Windows scrolls the window UNDER the cursor, focused or not
        self.wheel_by_exe[who] += 1
        if self.exe and who != self.exe:
            self.wheel_unfocused += 1
        self.read_exe, self.read_t = who, t
        self._active(t)
        self.scroll_kind['wheel' if delta % 120 == 0 else 'touchpad'] += 1
        d, n = ('up' if delta > 0 else 'down'), abs(delta) / 120.0
        self.scroll_dir[d] += n
        b = self.sb
        if b and b['dir'] == d and t - b['end'] <= 1.0:
            b['end'] = t
            b['notches'] += n
            b['events'] += 1
        else:
            self._close_sburst()
            self.sb = {'start': t, 'end': t, 'dir': d, 'notches': n, 'events': 1}

    # ───── samples from the sampler (about 20 per second)
    def on_sample(self, t, s):
        raw_dt = 0.0 if self.last_t is None else t - self.last_t
        self.last_t = t
        if raw_dt > 10:
            self.gaps.append(raw_dt)
            self.wake_at = t
            self.last_pos = self.w = self.still_since = None
            self.live(t, f'sampling paused {raw_dt:.0f}s (sleep / lid closed / hibernate?)')
            raw_dt = 0.0
        dt = min(raw_dt, 1.0)
        idle, exe, x, y = s['idle'], s['exe'], s['x'], s['y']
        band = 'under_10s' if idle < 10 else '10_to_60s' if idle < 60 else '1_to_5min' if idle < 300 else 'over_5min'
        self.bands[band] += dt
        mm = self._min(t)
        if idle < 10:
            mm['active_s'] += dt
        away = idle >= self.idle_limit
        # programs
        if away:
            self.away_s += dt
        elif exe:
            self.prog_s[exe] += dt
        if exe and self.exe and exe != self.exe:
            self.switches += 1
            mm['switches'] += 1
            self.pairs[f'{self.exe} -> {exe}'] += 1
            self.stretches.append(self.stretch)
            self.stretch, self.pending_resume = 0.0, t
            self.live(t, f'switched app: {self.exe} -> {exe}')
        if exe:
            self.exe = exe
        title = s.get('title') or ''
        if title != self.last_title:
            if self.last_title is not None and exe:
                self.title_changes[exe] += 1
            if title and PAGE_RE.search(title):
                self.page_title[exe] += 1
            self.last_title = title
        # ── attention signals built on top of the raw ones
        self.under = s.get('under') or exe
        sc = self._sec(t)
        sc['present'] = max(sc['present'], 1 if idle < 10 else 0)
        if away:
            sc['away'] = 1
        pc = 'distraction' if exe in self.distract else 'study' if exe in self.study else 'neutral'
        if exe and not away:
            self.cat_s[pc] += dt
            self.stretch += dt
            self.longest_stretch = max(self.longest_stretch, self.stretch)
            if pc == 'study' and self.first_study_t is None:
                self.first_study_t = t - self.t0
            if pc == 'distraction':
                if self.dist_cur is None:
                    self.dist_cur = 0.0
                    if self.first_dist_t is None:
                        self.first_dist_t = t - self.t0
                    self.live(t, f'distraction app in front: {exe}')
                self.dist_cur += dt
            elif self.dist_cur is not None:
                self.dist_eps.append(self.dist_cur)
                self.dist_cur = None
        act_t = t - idle
        if idle < self.session_gap:
            if self.sess is None:
                self.sess = {'start': max(act_t, self.t0), 'last': max(act_t, self.t0), 'first_type': None, 'end_exe': exe}
                self.live(t, 'new session started')
            self.sess['last'] = max(self.sess['last'], act_t)
            if exe:
                self.sess['end_exe'] = exe
        elif self.sess is not None:
            self._end_session()
            self.live(t, f'session ended (no input for {self.session_gap / 60:.0f} min)')
        lk = s.get('locked')
        if lk is not None:
            self.lock_known = True
            if lk and not self.locked:
                self.locked, self.lock_t, self.lock_idle = True, t, idle
                self.live(t, 'screen locked')
            elif not lk and self.locked:
                self.locked = False
                self.locks.append({'seconds': r1(t - self.lock_t), 'idle_before_lock_s': r1(self.lock_idle),
                                   'kind': 'timeout / walked away' if self.lock_idle >= 60 else 'manual (Win+L or user-chosen)'})
                self.live(t, f'unlocked after {t - self.lock_t:.0f}s')
        if s.get('audio') is not None:
            self.audio_known = True
            for a in s['audio']:
                self.audio_s[a] += dt
            if s['audio'] and idle >= 10:
                self.audio_noinput_s += dt
        if s.get('notif') is not None:
            self.notif_known = True
            self.notif_s[s['notif']] += dt
        lay = s.get('layout')
        if lay:
            self.layouts.add(lay)
            if self.layout and lay != self.layout and s.get('hwnd') == self.layout_hwnd:
                self.layout_changes += 1
                self.live(t, 'keyboard layout switched')
            self.layout, self.layout_hwnd = lay, s.get('hwnd')
        if s.get('vd_count'):
            self.vd_max = max(self.vd_max, s['vd_count'])
            vid = s.get('vd_id')
            if vid and self.vd_id and vid != self.vd_id:
                self.vd_switches += 1
                self.live(t, 'switched virtual desktop')
            if vid:
                self.vd_id = vid
        # window geometry
        rect, mon = s.get('rect'), s.get('mon_rect')
        if s.get('mon_idx') is not None:
            self.monitors_seen.add(s['mon_idx'])
        if rect and mon:
            w, h = rect[2] - rect[0], rect[3] - rect[1]
            mw, mh = mon[2] - mon[0], mon[3] - mon[1]
            changing = s.get('hwnd') == self.hwnd and self.rect is not None and rect != self.rect
            if changing and not self.changing:
                if (rect[2] - rect[0], rect[3] - rect[1]) != (self.rect[2] - self.rect[0], self.rect[3] - self.rect[1]):
                    self.resizes += 1
                    self.live(t, f'window resized/maximised ({exe})')
                else:
                    self.moves += 1
            self.changing = changing
            desktop = s.get('cls') in ('Progman', 'WorkerW', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd')   # the desktop covers the screen but is not fullscreen
            full = (not desktop) and rect[0] <= mon[0] and rect[1] <= mon[1] and rect[2] >= mon[2] and rect[3] >= mon[3]
            if exe and not desktop:
                lst = self.width_pct.setdefault(exe, [])
                if len(lst) < 3000:
                    lst.append(100.0 * w / mw)
            if full and not self.was_full:
                self.fs_enters += 1
                self.live(t, f'fullscreen ({exe})')
            self.was_full = full
            if full:
                self.fs_s += dt
            if 0.42 <= w / mw <= 0.58 and h / mh >= 0.85 and (rect[0] <= mon[0] + 8 or rect[2] >= mon[2] - 8):
                self.half_s += dt
            self.hwnd, self.rect, self.mon_rect = s.get('hwnd'), rect, mon
        self.taskbar = s.get('taskbar')
        # mouse
        inside = bool(self.rect and self.rect[0] <= x <= self.rect[2] and self.rect[1] <= y <= self.rect[3])
        zone = 'other'
        tb = self.taskbar
        if tb and tb[0] <= x <= tb[2] and tb[1] <= y <= tb[3]:
            zone = 'taskbar'
        elif inside:
            r = self.rect
            if x >= r[2] - 60 and y <= r[1] + 40:
                zone = 'close_corner'
            elif y <= r[1] + 40:
                zone = 'tab_or_title_bar'
            elif min(x - r[0], r[2] - x, r[3] - y) <= 40:
                zone = 'window_edge'
            else:
                zone = 'on_document'
        self.zone_s[zone] += dt
        if zone != self.zone:
            if zone in ('taskbar', 'close_corner', 'tab_or_title_bar'):
                self.zone_enters[zone] += 1
            self.zone = zone
        if self.last_pos is not None and dt > 0:
            dx, dy = x - self.last_pos[0], y - self.last_pos[1]
            d = math.hypot(dx, dy)
            self.path += d
            mm['mouse_px'] += d
            sc['px'] += d
            if d > 0:
                self.speeds.append(d / dt)
                self.speeds = self.speeds[-60000:]
            if self.w is None:
                self.w = {'t': t, 'p0': (x, y), 'path': 0.0, 'rev': 0, 'dir': [0, 0]}
            w = self.w
            w['path'] += d
            sx, sy = (dx > 1) - (dx < -1), (dy > 1) - (dy < -1)
            if (sx and w['dir'][0] and sx != w['dir'][0]) or (sy and w['dir'][1] and sy != w['dir'][1]):
                w['rev'] += 1
            if sx:
                w['dir'][0] = sx
            if sy:
                w['dir'][1] = sy
            if t - w['t'] >= 1.0:
                ndx, ndy = x - w['p0'][0], y - w['p0'][1]
                if w['path'] >= 20:
                    self.moving_w += 1
                    self.wander.append(min(20.0, w['path'] / (math.hypot(ndx, ndy) + 5)))
                    if w['rev'] >= 6 and w['path'] < 80:
                        self.shake_w += 1
                    if inside and 20 <= abs(ndx) <= 300 and abs(ndy) < 0.15 * abs(ndx):
                        self.text_follow_w += 1
                self.w = None
            if d <= 1.0 and inside and not away:
                if self.still_since is None:
                    self.still_since = t
                elif t - self.still_since >= 3.0:
                    if not self.hover_counted:
                        self.hover_counted = True
                        self.hover_eps += 1
                        self.hover_s += 3.0          # the 3 s already waited before it counted
                    self.hover_s += dt
                    mm['hover_s'] += dt
            else:
                self.still_since, self.hover_counted = None, False
        self.last_pos = (x, y)
        if s.get('nwin') is not None:
            self.nwin.append(s['nwin'])

    def on_device(self, t, d):
        self.devices.append((t, d))

    def heartbeat(self, t):
        cur = Counter(typed=sum(self.keys[k] for k in TYPING), bs=self.keys['backspace'], wheel=self.scroll_events,
                      clicks=sum(self.clicks.values()), px=int(self.path), sw=self.switches)
        d = {k: cur[k] - self._hb[k] for k in cur}
        self._hb = cur
        if not any(d.values()):
            return None
        parts = []
        if d['typed'] or d['bs']:
            parts.append(f"typed {d['typed']} keys ({d['bs']} backspace)")
        if d['wheel']:
            parts.append(f"scroll {d['wheel']} wheel events")
        if d['clicks']:
            parts.append(f"{d['clicks']} clicks")
        if d['px']:
            parts.append(f"mouse {d['px']}px")
        if d['sw']:
            parts.append(f"{d['sw']} app switches")
        return 'last 5s: ' + ' | '.join(parts) + (f'   [in {self.exe}]' if self.exe else '')

    # ───── the report
    # ───── derived measures: what the raw signals add up to
    def derive(self, now, elapsed):
        D = {}
        modes = Counter()
        for i in range(int(elapsed) + 1):
            c = self.sec.get(i)
            if c is None:
                continue                      # no samples this second (computer asleep)
            if c['away']:
                modes['away'] += 1
            elif c['typed'] >= 2 or c['bs'] >= 2:
                modes['writing'] += 1
            elif c['wheel'] or c['kscroll']:
                modes['reading_or_scrolling'] += 1
            elif c['clicks'] or c['px'] >= 50:
                modes['pointing'] += 1
            elif c['present']:
                modes['still_but_present'] += 1
            else:
                modes['idle'] += 1
        present = sum(modes[k] for k in ('writing', 'reading_or_scrolling', 'pointing', 'still_but_present'))
        D['modes_seconds'] = dict(modes)
        D['modes_pct_of_present'] = {k: r1(100.0 * modes[k] / present) for k in ('writing', 'reading_or_scrolling', 'pointing', 'still_but_present')} if present else None
        sp = [b['notches'] / b['dur'] for b in self.bursts if b['events'] >= 3]
        if len(sp) >= 3:
            fast = sum(1 for v in sp if v >= 20) / len(sp)
            D['skim'] = {'label': 'skimming' if fast >= 0.4 else 'careful' if fast <= 0.1 else 'mixed', 'bursts_used': len(sp),
                         'fast_bursts_pct': r1(100 * fast), 'median_notches_per_s': r1(statistics.median(sp)),
                         'note': 'starting thresholds (fast = 20+ notches/s); to be calibrated with your own self-reports'}
        else:
            D['skim'] = {'label': None, 'note': 'needs 3+ scroll bursts'}
        stuck = []
        for k, v in sorted(self.minutes.items()):
            tb, why = v['typed'] + v['backspace'], []
            if v['backspace'] >= 8 and tb and v['backspace'] / tb >= 0.25:
                why.append('heavy backspacing')
            if v['scrollbacks'] >= 2:
                why.append('repeated scroll-backs')
            if v['hover_s'] >= 20 and v['typed'] == 0 and v['clicks'] == 0:
                why.append('long still cursor with no typing')
            if why:
                stuck.append({'minute': k, 'why': why})
        D['stuck_minutes'] = stuck
        tm = [(k, v) for k, v in sorted(self.minutes.items()) if v['typed'] >= 10]
        if len(tm) >= 6 and sum(v['typed'] for _, v in tm) >= 120:
            h = len(tm) // 2
            a, b = tm[:h], tm[h:]
            spd = lambda xs: sum(v['typed'] for _, v in xs) / len(xs)
            bsp = lambda xs: 100.0 * sum(v['backspace'] for _, v in xs) / max(1, sum(v['typed'] + v['backspace'] for _, v in xs))
            drop = 100.0 * (spd(a) - spd(b)) / spd(a) if spd(a) else 0.0
            D['fatigue'] = {'status': 'likely' if drop >= 20 and bsp(b) - bsp(a) >= 5 else 'no sign',
                            'typing_speed_drop_pct': r1(drop), 'backspace_share_first_half_pct': r1(bsp(a)), 'backspace_share_second_half_pct': r1(bsp(b))}
        else:
            D['fatigue'] = {'status': 'not enough typing (needs 6+ minutes with 10+ keys each)'}
        act_min = sum(v['active_s'] for v in self.minutes.values()) / 60.0
        cat_total = sum(self.cat_s.values())
        D['focus'] = {
            'longest_stretch_without_switch_s': r1(self.longest_stretch),
            'stretches_5min_plus': sum(1 for x in self.stretches + [self.stretch] if x >= 300),
            'active_minutes': r1(act_min), 'switches_per_active_min': r1(self.switches / act_min) if act_min >= 0.5 else None,
            'study_s': r1(self.cat_s['study']), 'distraction_s': r1(self.cat_s['distraction']), 'neutral_s': r1(self.cat_s['neutral']),
            'distraction_pct': r1(100.0 * self.cat_s['distraction'] / cat_total) if cat_total else 0.0,
            'first_study_at_s': None if self.first_study_t is None else r1(self.first_study_t),
            'first_distraction_at_s': None if self.first_dist_t is None else r1(self.first_dist_t),
            'distraction_episodes_s': [r1(x) for x in self.dist_eps + ([self.dist_cur] if self.dist_cur else [])],
            'study_programs': sorted(self.study), 'distraction_programs': sorted(self.distract),
            'note': 'programs in neither list (for example chrome.exe) count as neutral, because a browser can be Claude or YouTube. A browser extension fixes that.'}
        D['resume_cost_s'] = {'count': len(self.resume), 'median': r1(statistics.median(self.resume)) if self.resume else None,
                              'max': r1(max(self.resume)) if self.resume else None}
        D['reference_to_write'] = {'cycles': self.ref_cycles, 'median_read_to_type_gap_s': r1(statistics.median(self.ref_gaps)) if self.ref_gaps else None,
                                   'pairs': dict(self.ref_pairs)}
        D['attribution'] = {'typed_keys_by_focused_program': dict(self.typed_by_exe),
                            'scroll_events_by_program_under_cursor': dict(self.wheel_by_exe),
                            'wheel_events_on_unfocused_window': self.wheel_unfocused}
        fmt = lambda z: {'start_at_s': r1(z['start'] - self.t0), 'minutes': r1(max(z['last'] - z['start'], 0) / 60.0),
                         'warmup_s': None if z['first_type'] is None else r1(z['first_type']), 'ended_in': z['end_exe']}
        sl = list(self.sessions) + ([self.sess] if self.sess else [])
        D['sessions'] = {'gap_minutes_that_ends_a_session': self.session_gap / 60.0, 'count': len(sl), 'list': [fmt(z) for z in sl],
                         'breaks_between_s': [r1(sl[i + 1]['start'] - sl[i]['last']) for i in range(len(sl) - 1)]}
        locks = list(self.locks)
        if self.locked:
            locks.append({'seconds': r1(now - self.lock_t), 'idle_before_lock_s': r1(self.lock_idle), 'ongoing_at_end': True,
                          'kind': 'timeout / walked away' if self.lock_idle >= 60 else 'manual (Win+L or user-chosen)'})
        D['locks'] = locks
        D['audio'] = {'available': self.audio_known, 'seconds_by_program': {k: r1(v) for k, v in self.audio_s.most_common(8)},
                      'audio_with_no_input_s': r1(self.audio_noinput_s)}
        names = {1: 'not_present', 2: 'busy_or_fullscreen', 3: 'direct3d_fullscreen', 4: 'presentation_mode', 5: 'accepts_notifications', 6: 'quiet_time_focus_assist', 7: 'app_in_front'}
        D['notification_state'] = {'available': self.notif_known, 'seconds_by_state': {names.get(k, str(k)): r1(v) for k, v in self.notif_s.items()}}
        D['fullscreen_confirmed_by_windows_s'] = r1(sum(self.notif_s[k] for k in (2, 3, 4)))
        D['keyboard_layouts'] = {'seen': sorted(self.layouts), 'switches_inside_one_window': self.layout_changes}
        D['virtual_desktops'] = {'available': bool(self.vd_max), 'count': self.vd_max, 'switches': self.vd_switches}
        devs, plug = self.devices, 0
        for (_, a), (_, b) in zip(devs, devs[1:]):
            if a.get('plugged_in') is not None and b.get('plugged_in') is not None and a['plugged_in'] != b['plugged_in']:
                plug += 1
        drain = None
        if len(devs) >= 2:
            (ta, da), (tb, db) = devs[0], devs[-1]
            if tb - ta >= 300 and da.get('battery_percent') is not None and db.get('battery_percent') is not None \
                    and da.get('plugged_in') is False and db.get('plugged_in') is False:
                drain = r1((da['battery_percent'] - db['battery_percent']) / ((tb - ta) / 3600.0))
        last = devs[-1][1] if devs else {}
        D['battery'] = {'plug_changes': plug, 'drain_pct_per_hour': drain, 'percent_end': last.get('battery_percent'), 'plugged_end': last.get('plugged_in')}
        n = len(self.net)
        if n:
            outs, st = [], None
            for t_, up in self.net:
                if not up and st is None:
                    st = t_
                elif up and st is not None:
                    outs.append(t_ - st)
                    st = None
            ongoing = st is not None
            if ongoing:
                outs.append(now - st)
            D['internet'] = {'available': True, 'checks': n, 'up_pct': r1(100.0 * sum(1 for _, u in self.net if u) / n), 'outages': len(outs),
                             'longest_s': r1(max(outs)) if outs else 0.0, 'total_down_s': r1(sum(outs)), 'ongoing_at_end': ongoing}
        else:
            D['internet'] = {'available': False}
        return D

    def meanings(self, M, D, now):
        avail = {'keys', 'mouse', 'apps', 'idle'}
        if self.audio_known:
            avail.add('audio')
        if self.notif_known:
            avail.add('notif')
        if self.lock_known:
            avail.add('lock')
        if self.layouts:
            avail.add('layout')
        if self.vd_max:
            avail.add('vd')
        if self.net:
            avail.add('net')
        if self.devices:
            avail.add('battery')
        ctx = {'hour': time.localtime(now).tm_hour}
        fired, quiet, blocked = [], [], []
        for r in RULES:
            missing = [u for u in r['uses'] if u not in avail]
            if missing:
                blocked.append({'id': r['id'], 'needs': missing})
                continue
            try:
                evd = r['test'](M, D, ctx)
            except Exception:
                evd = None
            if evd:
                fired.append({'id': r['id'], 'pattern': r['when'], 'evidence': evd, 'meaning': r['means'], 'action': r['does'],
                              'confidence': r['conf'], 'validated_with_self_reports': False})
            else:
                quiet.append(r['id'])
        return {'fired': fired, 'evaluated_but_not_triggered': quiet, 'cannot_evaluate_yet': blocked,
                'note': 'Every rule is a starting hypothesis. None is validated until you answer the quick self-report taps (focused / tired / stuck) so we can compare.'}

    def report(self, now):
        self._close_sburst()
        self._close_kburst()
        elapsed = max(now - self.t0, 0.001)
        typed = sum(self.keys[k] for k in TYPING)
        stream = typed + self.keys['backspace'] + self.keys['delete']
        bdur = sum(max(b[1] - b[0], 0.5) for b in self.kbursts)
        cpm = typed / (bdur / 60.0) if bdur and typed else 0.0
        sp = sorted(self.speeds)
        smooth = (statistics.pstdev(sp) / statistics.mean(sp)) if len(sp) > 5 and statistics.mean(sp) else 0.0
        wheel_n = self.scroll_kind['wheel']
        tp_n = self.scroll_kind['touchpad']
        sb = self.bursts
        top = lambda c, n=8: dict(c.most_common(n))
        pages_exes = sorted(self.page_title)
        dev_first = self.devices[0][1] if self.devices else {}
        dev_last = self.devices[-1][1] if self.devices else {}
        M = {
            'run': {'seconds': r1(elapsed)},
            'keyboard': {
                'key_counts': dict(self.keys), 'typing_keys': typed, 'backspace_share_pct': r1(100.0 * self.keys['backspace'] / stream) if stream else None,
                'typing_speed_chars_per_min': r1(cpm), 'typing_speed_words_per_min': r1(cpm / 5.0),
                'typing_bursts': len(self.kbursts), 'longest_burst_keys': max([b[2] for b in self.kbursts], default=0),
                'pauses_between_bursts': {'count': len(self.kpauses), 'median_s': r1(statistics.median(self.kpauses)) if self.kpauses else None,
                                          'longest_s': r1(max(self.kpauses)) if self.kpauses else None},
                'gap_between_keys_ms_median': round(1000 * statistics.median(self.gaps_k)) if self.gaps_k else None,
                'key_hold_ms_median': round(1000 * statistics.median(self.holds)) if self.holds else None,
                'shortcuts': dict(self.combos), 'auto_repeat_counts': dict(self.repeats),
            },
            'scroll': {
                'vertical_events': self.scroll_events, 'notches_down': r1(self.scroll_dir['down']), 'notches_up': r1(self.scroll_dir['up']),
                'input_type_events': dict(self.scroll_kind),
                'looks_like': 'touchpad' if tp_n > wheel_n else 'mouse wheel' if wheel_n > tp_n else None,
                'bursts': len(sb), 'burst_speed_notches_per_s_median': r1(statistics.median([b['notches'] / b['dur'] for b in sb])) if sb else None,
                'burst_speed_notches_per_s_max': r1(max([b['notches'] / b['dur'] for b in sb])) if sb else None,
                'scroll_backs': self.scrollbacks, 'scroll_back_notches_median': r1(statistics.median(self.sb_notches)) if self.sb_notches else None,
                'horizontal_events': self.hscroll, 'scrollbar_drags': self.sb_drags,
                'scroll_keys': dict(self.scroll_keys), 'mouse_back_forward': dict(self.nav), 'zoom_actions': self.zoom_actions,
            },
            'mouse': {
                'path_px': int(self.path), 'speed_px_per_s_median': r1(statistics.median(sp)) if sp else None,
                'speed_px_per_s_p95': r1(sp[int(0.95 * (len(sp) - 1))]) if sp else None, 'speed_px_per_s_max': r1(sp[-1]) if sp else None,
                'jerkiness_(stdev/mean_speed)': r1(smooth) if sp else None,
                'path_wandering_ratio_mean': r1(statistics.mean(self.wander)) if self.wander else None,
                'tiny_shaking_seconds': self.shake_w, 'following_text_like_seconds': self.text_follow_w,
                'hover_still_episodes_3s_plus': self.hover_eps, 'hover_still_seconds': r1(self.hover_s),
                'seconds_by_zone': {k: r1(v) for k, v in self.zone_s.items()}, 'zone_entries': dict(self.zone_enters),
                'clicks': dict(self.clicks), 'double_clicks': self.doubles, 'rage_clicks': self.rage, 'drag_or_select': self.drags,
            },
            'screen': {
                'resize_or_maximise_events': self.resizes, 'window_move_events': self.moves, 'fullscreen_entries': self.fs_enters,
                'fullscreen_seconds': r1(self.fs_s), 'half_screen_width_seconds': r1(self.half_s), 'monitors_seen': sorted(self.monitors_seen),
                'window_width_pct_of_monitor_median_per_program': {k: r1(statistics.median(v)) for k, v in self.width_pct.items() if v},
                'dark_mode': dev_first.get('dark_mode'),
            },
            'content': {
                'page_number_in_title_for_programs': pages_exes, 'ctrl_f': self.combos['ctrl+f'],
                'copies': self.copies, 'pastes': self.pastes, 'copy_to_paste_programs': dict(self.paste_pairs),
            },
            'apps': {
                'seconds_per_program': {k: r1(v) for k, v in self.prog_s.most_common(15)}, 'away_seconds': r1(self.away_s),
                'switches': self.switches, 'switch_pairs': top(self.pairs, 10), 'title_changes_per_program': top(self.title_changes),
                'windows_open_min_max_last': [min(self.nwin), max(self.nwin), self.nwin[-1]] if self.nwin else None,
            },
            'idle_and_sleep': {
                'seconds_by_idle_band': {k: r1(v) for k, v in self.bands.items()}, 'sleep_or_pause_gaps_s': [r1(g) for g in self.gaps],
                'seconds_from_waking_to_first_input': [r1(g) for g in self.wake_to_input],
            },
            'time_context': {'started': time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(self.t0)),
                             'weekday': time.strftime('%A', time.localtime(self.t0)),
                             'hour_of_day': time.localtime(self.t0).tm_hour},
            'device': {'first': dev_first, 'last': dev_last},
        }
        timeline = [{'minute': k, 'typed': v['typed'], 'backspace': v['backspace'], 'wheel_events': v['wheel'], 'clicks': v['clicks'],
                     'mouse_px': int(v['mouse_px']), 'app_switches': v['switches'], 'active_seconds': r1(v['active_s'])}
                    for k, v in sorted(self.minutes.items())]
        yes = lambda ok: ok
        C = []
        D = self.derive(now, elapsed)

        def add(sec, key, what, ok, evidence, hint):
            C.append({'section': sec, 'id': key, 'signal': what, 'seen': bool(ok), 'verdict': 'YES - seen' if ok else 'NOT SEEN - ' + hint,
                      'evidence': evidence if ok else ''})
        K, S, Mo, Sc, A, I = M['keyboard'], M['scroll'], M['mouse'], M['screen'], M['apps'], M['idle_and_sleep']
        add('5 Keyboard', 'typing_speed', 'Typing speed, bursts, pauses', typed >= 20,
            f"{typed} keys in {K['typing_bursts']} bursts, ~{K['typing_speed_chars_per_min']} chars/min, median gap between keys {K['gap_between_keys_ms_median']} ms, hold {K['key_hold_ms_median']} ms",
            'type at least a few sentences')
        add('5 Keyboard', 'backspace_share', 'Backspace share', self.keys['backspace'] >= 1 and stream > 0,
            f"{self.keys['backspace']} backspaces = {K['backspace_share_pct']}% of typing keys", 'make a typo and fix it')
        add('5 Keyboard', 'tab_switch_shortcuts', 'Alt+Tab / Ctrl+Tab', self.combos['alt+tab'] + self.combos['ctrl+tab'] >= 1,
            f"alt+tab {self.combos['alt+tab']}, ctrl+tab {self.combos['ctrl+tab']}", 'press Alt+Tab or Ctrl+Tab')
        add('2 Scrolling', 'scroll_wheel', 'Scroll speed, direction, bursts', self.scroll_events >= 5,
            f"{self.scroll_events} events, down {S['notches_down']} / up {S['notches_up']} notches, {S['bursts']} bursts, median {S['burst_speed_notches_per_s_median']} notches/s, looks like {S['looks_like']}",
            'scroll a page with the wheel or touchpad')
        add('2 Scrolling', 'scroll_back', 'Scroll-backs (down then up)', self.scrollbacks >= 1,
            f"{self.scrollbacks} scroll-backs, median {S['scroll_back_notches_median']} notches", 'scroll down a page, then scroll back up within 10 s')
        add('2 Scrolling', 'wheel_vs_touchpad', 'Wheel versus touchpad', (wheel_n + tp_n) >= 5,
            f"wheel-style events {wheel_n}, touchpad-style events {tp_n}", 'scroll a page')
        add('2 Scrolling', 'horizontal_scroll', 'Side-to-side scrolling', self.hscroll >= 1, f"{self.hscroll} sideways events",
            'scroll sideways (Shift+wheel does NOT count; use a tilt wheel or two-finger sideways swipe)')
        add('2 Scrolling', 'scrollbar_drag', 'Dragging the scrollbar', self.sb_drags >= 1, f"{self.sb_drags} drags", 'drag the scrollbar at the right edge of a window')
        add('2 Scrolling', 'scroll_keys', 'Arrow / PageUp / PageDown / Space / Home / End', sum(v for k, v in self.scroll_keys.items() if k != 'space') >= 1,
            str(dict(self.scroll_keys)) + ' (arrows and space are also used while editing, so treat as rough)', 'press PageDown, an arrow key, Home or End')
        add('2 Scrolling', 'back_forward', 'Back and forward (mouse side buttons, Alt+arrows)', sum(self.nav.values()) >= 1, str(dict(self.nav)),
            'press a mouse side button or Alt+Left / Alt+Right')
        add('1 Mouse', 'mouse_motion', 'Cursor speed, smoothness, path wandering', len(sp) >= 20 and self.path >= 500,
            f"{Mo['path_px']}px moved, median speed {Mo['speed_px_per_s_median']} px/s, p95 {Mo['speed_px_per_s_p95']}, wandering ratio {Mo['path_wandering_ratio_mean']}", 'move the mouse around')
        add('1 Mouse', 'tiny_shaking', 'Tiny shaking of the cursor', self.shake_w >= 1, f"{self.shake_w} shaking seconds", 'hold the mouse and let your hand tremble slightly (may not happen naturally)')
        add('1 Mouse', 'cursor_zones', 'Cursor parked on the document or at the edge', self.zone_s['on_document'] + self.zone_s['window_edge'] >= 5,
            f"on document {r1(self.zone_s['on_document'])}s, window edge {r1(self.zone_s['window_edge'])}s", 'use the mouse over a window')
        add('1 Mouse', 'drift_to_taskbar_tabs_close', 'Cursor drifting toward taskbar, tabs or close button', sum(self.zone_enters.values()) >= 1,
            str(dict(self.zone_enters)), 'move the cursor to the taskbar, the title/tab bar, or the top-right corner')
        add('1 Mouse', 'hover_still', 'Hovering still over the page', self.hover_eps >= 1, f"{self.hover_eps} episodes, {r1(self.hover_s)}s total",
            'leave the cursor still on a page for 3+ seconds while still using the keyboard or reading')
        add('1 Mouse', 'following_text', 'Following text with the cursor (rough)', self.text_follow_w >= 1, f"{self.text_follow_w} seconds that looked like it",
            'slowly drag the cursor sideways along a line of text')
        add('1 Mouse', 'clicks', 'Clicks', sum(self.clicks.values()) >= 1, str(dict(self.clicks)), 'click something')
        add('1 Mouse', 'right_click', 'Right-clicks', self.clicks['right'] >= 1, f"{self.clicks['right']}", 'right-click something')
        add('1 Mouse', 'double_click', 'Double-clicks', self.doubles >= 1, f"{self.doubles}", 'double-click something')
        add('1 Mouse', 'rage_click', 'Rage clicks', self.rage >= 1, f"{self.rage}", 'click the same spot 4+ times within 1.5 s')
        add('1 Mouse', 'selecting', 'Selecting text (drag)', self.drags >= 1, f"{self.drags} drag/select moves (cannot tell if text was really selected)", 'click-and-drag across some text')
        add('3 Screen', 'resize', 'Window resize / move', self.resizes + self.moves >= 1, f"{self.resizes} resizes/maximises, {self.moves} moves", 'resize, maximise or move a window')
        add('3 Screen', 'fullscreen', 'Fullscreen', self.fs_enters >= 1, f"{self.fs_enters} entries, {Sc['fullscreen_seconds']}s", 'press F11 in a browser or play a video fullscreen')
        add('3 Screen', 'split_screen', 'Split screen (window about half the monitor width)', self.half_s >= 3, f"{Sc['half_screen_width_seconds']}s", 'snap a window to half the screen (Win+Left / Win+Right)')
        add('3 Screen', 'monitor', 'Which monitor', bool(self.monitors_seen), f"monitors seen: {Sc['monitors_seen']}", 'have a window in front')
        add('3 Screen', 'zoom', 'Zoom changes (Ctrl+wheel, Ctrl+plus/minus)', self.zoom_actions >= 1, f"{self.zoom_actions} zoom actions", 'zoom a page with Ctrl+wheel or Ctrl+plus')
        add('3 Screen', 'dark_mode', 'Dark mode setting', Sc['dark_mode'] is not None, f"dark mode: {Sc['dark_mode']}", 'could not read the Windows setting')
        add('4 Content', 'page_in_title', 'Page number visible in a window title', bool(pages_exes),
            f"page-like title seen in: {', '.join(pages_exes)}", 'open a PDF or slides whose title shows "Page 3 of 10" / "Slide 4" and move between pages')
        add('4 Content', 'ctrl_f', 'Ctrl+F used', self.combos['ctrl+f'] >= 1, f"{self.combos['ctrl+f']}", 'press Ctrl+F')
        add('4 Content', 'copy_paste', 'Copy and where you paste', self.copies >= 1 and self.pastes >= 1, f"{self.copies} copies, {self.pastes} pastes: {dict(self.paste_pairs)}",
            'copy something (Ctrl+C) in one app and paste (Ctrl+V) in another')
        add('6 Apps', 'time_per_program', 'Time in each program', len(self.prog_s) >= 2, str({k: r1(v) for k, v in self.prog_s.most_common(5)}), 'use at least two programs')
        add('6 Apps', 'switches', 'Switches and which program to which', self.switches >= 2, f"{self.switches} switches, e.g. {dict(self.pairs.most_common(3))}", 'switch between apps a few times')
        add('6 Apps', 'windows_open', 'Number of windows open', bool(self.nwin), f"min/max/last {A['windows_open_min_max_last']}", 'could not count windows')
        add('7 Idle', 'idle_bands', 'Idle time in bands', (self.bands['10_to_60s'] + self.bands['1_to_5min'] + self.bands['over_5min']) >= 3,
            str({k: r1(v) for k, v in self.bands.items()}), 'stop touching mouse and keyboard for a minute')
        add('7 Idle', 'sleep_wake', 'Sleep / lid / lock shows as a pause, and time to first action after waking', bool(self.gaps) and bool(self.wake_to_input),
            f"pauses {I['sleep_or_pause_gaps_s']}s, first input after waking {I['seconds_from_waking_to_first_input']}s", 'close the lid or sleep the laptop for 20+ s, then wake it and start using it (the script keeps running)')
        add('8 Time', 'clock', 'Time of day / weekday', True, f"{M['time_context']['weekday']} hour {M['time_context']['hour_of_day']}", '')
        d0 = dev_first
        add('12 Device', 'battery', 'Battery / charging / laptop-or-desktop', d0.get('battery_percent') is not None or d0.get('has_battery') is False,
            f"has_battery {d0.get('has_battery')}, {d0.get('battery_percent')}%, plugged in {d0.get('plugged_in')}", 'could not read power status')
        add('12 Device', 'monitors', 'Number of monitors', d0.get('monitors') is not None, f"{d0.get('monitors')} monitors", 'could not read')
        add('12 Device', 'load', 'Computer load (memory, CPU)', d0.get('memory_load_pct') is not None, f"memory {dev_last.get('memory_load_pct')}%, cpu {dev_last.get('cpu_pct')}%", 'could not read')
        I2 = D['internet']
        add('8 Time', 'internet', 'Internet up/down (checked every 15 s)', I2['available'] and I2['checks'] >= 2,
            f"up {I2.get('up_pct')}% of {I2.get('checks')} checks, outages {I2.get('outages')}, longest {I2.get('longest_s')}s", 'let the run last at least 30 s; unplug Wi-Fi once to see an outage')
        add('5 Keyboard', 'arrow_keys', 'Arrow keys', self.keys['arrow'] >= 1, f"{self.keys['arrow']} presses", 'press an arrow key')
        add('5 Keyboard', 'home_end', 'Home / End', self.keys['home'] + self.keys['end'] >= 1, f"home {self.keys['home']}, end {self.keys['end']}", 'press Home or End')
        add('5 Keyboard', 'ctrl_tab', 'Ctrl+Tab', self.combos['ctrl+tab'] >= 1, f"{self.combos['ctrl+tab']}", 'press Ctrl+Tab in a browser or VS Code')
        add('5 Keyboard', 'screenshot', 'Screenshot shortcut (Win+Shift+S or PrintScreen)', self.combos['screenshot'] >= 1, f"{self.combos['screenshot']}", 'press Win+Shift+S (Esc to cancel)')
        cross = {k: v for k, v in self.paste_pairs.items() if k.split(' -> ')[0] != k.split(' -> ')[1]}
        add('4 Content', 'copy_paste_cross_app', 'Copy in one program, paste in a DIFFERENT one', bool(cross), str(cross), 'copy in VS Code (Ctrl+C), paste in Chrome (Ctrl+V), and the reverse')
        add('3 Screen', 'fullscreen_windows', 'Fullscreen confirmed by Windows itself', D['fullscreen_confirmed_by_windows_s'] >= 1,
            f"{D['fullscreen_confirmed_by_windows_s']}s per Windows; my own detection saw {self.fs_enters} entries", 'press F11 in a browser (and again to leave), or play a video fullscreen')
        add('2 Scrolling', 'scroll_unfocused', 'Scrolling a window that is not focused (split screen)', self.wheel_unfocused >= 1,
            f"{self.wheel_unfocused} events; scroll by program under cursor {dict(self.wheel_by_exe)}", 'keep VS Code focused and scroll the other half WITHOUT clicking it')
        add('7 Idle', 'lock_unlock', 'Lock and unlock (Win+L or timeout), manual versus timeout', bool(D['locks']), str(D['locks']), 'press Win+L, wait 10 s, sign back in')
        add('9 Session', 'sessions', 'Session structure: start, length, warm-up, breaks', bool(D['sessions']['list']),
            f"{D['sessions']['count']} sessions: {D['sessions']['list'][:3]}, breaks {D['sessions']['breaks_between_s'][:3]}", 'use the computer')
        mp = D['modes_seconds']
        add('9 Session', 'reading_vs_writing', 'Reading versus writing time', mp.get('writing', 0) >= 5 and mp.get('reading_or_scrolling', 0) >= 5,
            f"{D['modes_pct_of_present']} (seconds: {mp})", 'both scroll a page and type for at least 5 s each')
        add('9 Session', 'reference_to_write', 'Read in one program, then type in another', D['reference_to_write']['cycles'] >= 1,
            f"{D['reference_to_write']}", 'scroll the Claude half, then type in VS Code within 30 s')
        add('9 Session', 'resume_cost', 'Time to act again after switching programs', D['resume_cost_s']['count'] >= 1, f"{D['resume_cost_s']}", 'switch program, then type, scroll or click')
        add('9 Session', 'study_vs_distraction', 'Study versus distraction programs', D['focus']['first_study_at_s'] is not None and D['focus']['first_distraction_at_s'] is not None,
            f"study {D['focus']['study_s']}s, distraction {D['focus']['distraction_s']}s, first distraction at {D['focus']['first_distraction_at_s']}s",
            'pass --distract discord.exe (or your own) and bring one of those programs to the front')
        add('13 Extras', 'audio_programs', 'Which program is making sound', bool(self.audio_s), str(D['audio']['seconds_by_program']),
            'play a video or music for 10 s. Needs: pip install pycaw (otherwise this stays unavailable)')
        add('13 Extras', 'keyboard_layout', 'Keyboard language switch', self.layout_changes >= 1, f"layouts {sorted(self.layouts)}, switches {self.layout_changes}", 'switch layout with Win+Space (only if you have 2 installed)')
        add('13 Extras', 'focus_assist', 'Notification state readable (Focus Assist, fullscreen, presenting)', self.notif_known, str(D['notification_state']['seconds_by_state']), 'could not read the state')
        add('13 Extras', 'virtual_desktops', 'Virtual desktops: count and switching', D['virtual_desktops']['available'], str(D['virtual_desktops']), 'could not read; switch with Win+Ctrl+Left/Right if you use them')
        add('12 Device', 'battery_events', 'Battery plug/unplug events and drain rate', D['battery']['plug_changes'] >= 1 or D['battery']['drain_pct_per_hour'] is not None,
            str(D['battery']), 'plug or unplug the charger during the run, or run 5+ minutes on battery')
        C.sort(key=lambda c: int(c['section'].split()[0]))      # group by section number (stable)
        seen = sum(c['seen'] for c in C)
        MN = self.meanings(M, D, now)
        return {'summary': {'signals_checked': len(C), 'seen': seen, 'not_seen': len(C) - seen,
                            'not_seen_ids': [c['id'] for c in C if not c['seen']], 'rules_fired': len(MN['fired'])},
                'checklist': C, 'meanings': MN, 'derived': D, 'metrics': M, 'timeline_per_minute': timeline}


# ═════════════════════════ the meaning rules: pattern -> what it means -> what Symbiote does ═════════════════════════
# Everything here runs on the computer (no internet). The `uses` list says which signals a rule needs; a rule whose
# signals are not available is reported as "cannot evaluate yet" instead of being guessed.
def _share(D, k):
    return (D.get('modes_pct_of_present') or {}).get(k, 0.0)


def _rule(id, when, means, does, conf, uses, test):
    return dict(id=id, when=when, means=means, does=does, conf=conf, uses=uses, test=test)


def _pairs_differ(M):
    return {k: v for k, v in M['content']['copy_to_paste_programs'].items() if k.split(' -> ')[0] != k.split(' -> ')[1]}


def _med(xs):
    return statistics.median(xs) if xs else None


RULES = [
    # ---- what kind of work is happening
    _rule('writing_mode', 'Typing in at least a third of the time you were present', 'You are producing (writing or coding)',
          'Stay silent. No popups. Queue anything that is not urgent until you stop typing for 30 s.', 'medium', ['keys'],
          lambda M, D, c: f"{_share(D, 'writing')}% of present time was typing" if _share(D, 'writing') >= 35 else None),
    _rule('reading_mode', 'Scrolling or page keys in at least a third of the time, little typing', 'You are absorbing material (reading or watching)',
          'Wait for a 30 s pause, then offer a one-question recap. Never interrupt mid-scroll.', 'medium', ['mouse'],
          lambda M, D, c: f"{_share(D, 'reading_or_scrolling')}% of present time was scrolling/page keys" if _share(D, 'reading_or_scrolling') >= 35 else None),
    _rule('ref_write', 'Read or scrolled in program A, then started typing in program B within 30 s, twice or more',
          'Working from a source: reading one thing while writing another (for example Claude and VS Code side by side)',
          'Count it as productive, not as distraction. Do not nudge about switching. Remember which section was being read.', 'medium', ['keys', 'mouse'],
          lambda M, D, c: f"{D['reference_to_write']['cycles']} read-then-type cycles {D['reference_to_write']['pairs']}" if D['reference_to_write']['cycles'] >= 2 else None),
    _rule('copy_loop', 'Copy in one program, paste in a different one', 'Moving material between programs (a working loop)',
          'Same as above: productive. Log the pair of programs so you can see your usual workflow.', 'medium', ['keys'],
          lambda M, D, c: str(_pairs_differ(M)) if _pairs_differ(M) else None),
    _rule('split_work', 'A half-width window in front for a minute or more, with 2+ programs used', 'Side-by-side working (editor plus reference)',
          'Treat switches between the two halves as one task, not as distraction.', 'high', ['apps'],
          lambda M, D, c: f"{M['screen']['half_screen_width_seconds']}s half-width, programs {list(M['apps']['seconds_per_program'])[:3]}"
          if M['screen']['half_screen_width_seconds'] >= 60 and len(M['apps']['seconds_per_program']) >= 2 else None),
    _rule('unfocused_scrolling', 'Scrolling a window that is not the focused one', 'Reading the other half of a split screen while typing in this one',
          'Credit the reading to the window under the cursor, not the focused one.', 'high', ['mouse'],
          lambda M, D, c: f"{D['attribution']['wheel_events_on_unfocused_window']} scroll events on an unfocused window" if D['attribution']['wheel_events_on_unfocused_window'] >= 1 else None),
    # ---- attention
    _rule('deep_focus', '10+ minutes on one program with no switch', 'Deep focus', 'Hold every nudge and notification until the stretch ends. Log it as a focus block.', 'high', ['apps'],
          lambda M, D, c: f"{D['focus']['longest_stretch_without_switch_s']}s without switching" if D['focus']['longest_stretch_without_switch_s'] >= 600 else None),
    _rule('fragmented', '4+ program switches per active minute (and 6+ in total)', 'Fragmented attention (or constant lookups)',
          'If the programs are a study pair, ignore it. Otherwise suggest closing side programs once, gently.', 'low', ['apps'],
          lambda M, D, c: f"{D['focus']['switches_per_active_min']} switches/min, {M['apps']['switches']} total"
          if (D['focus']['switches_per_active_min'] or 0) >= 4 and M['apps']['switches'] >= 6 else None),
    _rule('distraction', '60+ s (or 20%+) of time in a program on your distraction list', 'Off-task time',
          'Soft nudge after 2 minutes. Log it. Never shame. Skip the nudge in Focus Assist or fullscreen media.', 'medium', ['apps'],
          lambda M, D, c: f"{D['focus']['distraction_s']}s ({D['focus']['distraction_pct']}%) in {D['focus']['distraction_programs']}"
          if D['focus']['distraction_s'] >= 60 or D['focus']['distraction_pct'] >= 20 else None),
    _rule('slow_resume', 'Median 15+ s from switching programs to the next real action', 'Slow to get back into the task after switching',
          'Offer a "where was I?" line (last file, last page). Switch less often.', 'low', ['apps', 'keys'],
          lambda M, D, c: f"median {D['resume_cost_s']['median']}s over {D['resume_cost_s']['count']} switches" if (D['resume_cost_s']['median'] or 0) >= 15 else None),
    _rule('slow_start', 'First typing came 2+ minutes after the session started', 'Slow warm-up',
          'Offer one tiny first task ("open the file, write one line").', 'low', ['keys'],
          lambda M, D, c: str([z['warmup_s'] for z in D['sessions']['list'] if (z['warmup_s'] or 0) >= 120]) if any((z['warmup_s'] or 0) >= 120 for z in D['sessions']['list']) else None),
    # ---- struggle and strain
    _rule('stuck', 'A minute with heavy backspacing, repeated scroll-backs, or a long still cursor with no typing', 'Possibly stuck',
          'Show the quick tap "got it / still lost?". If "still lost": offer a hint (AI when online, your saved notes when offline).', 'low', ['keys', 'mouse'],
          lambda M, D, c: f"{len(D['stuck_minutes'])} minute(s): {D['stuck_minutes'][:3]}" if D['stuck_minutes'] else None),
    _rule('rereading', '3+ scroll-backs (down then up)', 'Re-reading a hard part',
          'Remember the position. Offer an explanation or a flashcard for it when you finish.', 'low', ['mouse'],
          lambda M, D, c: f"{M['scroll']['scroll_backs']} scroll-backs" if M['scroll']['scroll_backs'] >= 3 else None),
    _rule('skimming', '40%+ of scroll bursts are very fast', 'Skimming rather than reading closely',
          'If this is study material, suggest slowing down, or ask one question about what you just passed.', 'low', ['mouse'],
          lambda M, D, c: str(D['skim']) if D['skim'].get('label') == 'skimming' else None),
    _rule('rage', '4+ clicks on one spot within 1.5 s', 'Frustration: something is not responding or not working',
          'Ask "stuck?". Do not count that minute as study.', 'medium', ['mouse'],
          lambda M, D, c: f"{M['mouse']['rage_clicks']} rage click(s)" if M['mouse']['rage_clicks'] >= 1 else None),
    _rule('fatigue', 'Typing speed down 20%+ and backspace share up 5+ points between first and second half', 'Getting tired',
          'Suggest a 5-minute break (only if the session is over 30 minutes).', 'medium', ['keys'],
          lambda M, D, c: str(D['fatigue']) if D['fatigue'].get('status') == 'likely' else None),
    _rule('long_session', 'A session of 50+ minutes', 'Long unbroken session', 'Suggest a break and a drink of water.', 'medium', ['apps'],
          lambda M, D, c: str([z['minutes'] for z in D['sessions']['list'] if z['minutes'] >= 50]) if any(z['minutes'] >= 50 for z in D['sessions']['list']) else None),
    _rule('zoom_in', 'Zoomed in twice or more', 'Text may be hard to read, or the content is dense', 'Offer a reading mode / bigger text. Low importance.', 'low', ['keys'],
          lambda M, D, c: f"{M['scroll']['zoom_actions']} zoom actions" if M['scroll']['zoom_actions'] >= 2 else None),
    _rule('hover_thinking', '30+ s of the cursor resting on the page while typing very little', 'Reading closely or thinking (or half-away)',
          'Count as reading only if there was scrolling or sound nearby. Otherwise leave it neutral.', 'low', ['mouse', 'keys'],
          lambda M, D, c: f"{M['mouse']['hover_still_seconds']}s still, {M['keyboard']['typing_keys']} keys" if M['mouse']['hover_still_seconds'] >= 30 and M['keyboard']['typing_keys'] < 20 else None),
    # ---- presence, breaks, sleep
    _rule('break_taken', 'A gap of 5+ minutes between sessions', 'You took a break', 'Welcome-back line. Start a new session. Do not count the gap as study.', 'high', ['idle'],
          lambda M, D, c: f"breaks {D['sessions']['breaks_between_s']}" if any(b >= 300 for b in D['sessions']['breaks_between_s']) else None),
    _rule('manual_lock', 'Locked within seconds of last input (Win+L)', 'A deliberate break', 'Pause the session. Resume when you unlock.', 'high', ['lock'],
          lambda M, D, c: str([x for x in D['locks'] if x['kind'].startswith('manual')]) if any(x['kind'].startswith('manual') for x in D['locks']) else None),
    _rule('timeout_lock', 'Locked after a long idle time', 'You walked away (or were reading without touching anything)', 'Treat as a break. Recap on return only if gone 10+ minutes.', 'medium', ['lock'],
          lambda M, D, c: str([x for x in D['locks'] if x['kind'].startswith('timeout')]) if any(x['kind'].startswith('timeout') for x in D['locks']) else None),
    _rule('wake_cost', 'Median 30+ s from waking the laptop to the first input', 'Slow restart after sleep', 'Offer "where were you?" (last file, last page).', 'low', ['idle'],
          lambda M, D, c: str(M['idle_and_sleep']['seconds_from_waking_to_first_input']) if (_med(M['idle_and_sleep']['seconds_from_waking_to_first_input']) or 0) >= 30 else None),
    _rule('passive_watch', '30+ s of sound from a program with no keyboard or mouse input', 'Watching or listening without touching the computer',
          'Do not call it idle. Label passive study if the program is on the study list, otherwise leisure.', 'medium', ['audio'],
          lambda M, D, c: f"{D['audio']['audio_with_no_input_s']}s of sound with no input, programs {D['audio']['seconds_by_program']}" if D['audio']['audio_with_no_input_s'] >= 30 else None),
    _rule('fullscreen_media', '30+ s fullscreen as confirmed by Windows', 'Fullscreen video, game or presentation', 'No nudges. Do not read it as idle.', 'high', ['notif'],
          lambda M, D, c: f"{D['fullscreen_confirmed_by_windows_s']}s" if D['fullscreen_confirmed_by_windows_s'] >= 30 else None),
    _rule('focus_assist', '30+ s with Focus Assist (quiet time) on', 'You silenced notifications on purpose', 'Respect it: queue every nudge until it is off.', 'high', ['notif'],
          lambda M, D, c: f"{D['notification_state']['seconds_by_state'].get('quiet_time_focus_assist')}s" if (D['notification_state']['seconds_by_state'].get('quiet_time_focus_assist') or 0) >= 30 else None),
    # ---- context
    _rule('late_night', 'Active work after 23:00 or before 05:00', 'Late-night work', 'Mention sleep once. Suggest a shorter next session.', 'medium', ['apps'],
          lambda M, D, c: f"hour {c['hour']}, {sum(D['modes_seconds'].get(k, 0) for k in ('writing', 'reading_or_scrolling', 'pointing'))}s active"
          if (c['hour'] >= 23 or c['hour'] < 5) and sum(D['modes_seconds'].get(k, 0) for k in ('writing', 'reading_or_scrolling', 'pointing')) >= 600 else None),
    _rule('low_battery', 'Battery 20% or less and not charging', 'The session may end suddenly', 'Save the session log now. Suggest plugging in.', 'high', ['battery'],
          lambda M, D, c: f"{D['battery']['percent_end']}% unplugged" if (D['battery']['percent_end'] is not None and D['battery']['percent_end'] <= 20 and D['battery']['plugged_end'] is False) else None),
    _rule('internet_outage', 'The internet check failed one or more times', 'Internet dropped',
          'Switch to offline mode: keep recording locally, use local rules only, queue anything that needs the internet.', 'high', ['net'],
          lambda M, D, c: str(D['internet']) if D['internet'].get('outages', 0) >= 1 else None),
    _rule('screenshots', '3+ screenshots', 'Capturing diagrams or notes', 'Offer to file the screenshots under today\'s topic.', 'low', ['keys'],
          lambda M, D, c: f"{M['keyboard']['shortcuts'].get('screenshot', 0)} screenshots" if M['keyboard']['shortcuts'].get('screenshot', 0) >= 3 else None),
    _rule('layout_switch', 'More than one keyboard language used', 'Studying or working in two languages', 'Tag the session with both. Do not compare typing speed across layouts.', 'medium', ['layout'],
          lambda M, D, c: str(D['keyboard_layouts']['seen']) if len(D['keyboard_layouts']['seen']) >= 2 else None),
    _rule('virtual_desktops', 'Switched virtual desktops', 'Keeping work contexts apart', 'Treat each desktop as its own context. Low importance.', 'low', ['vd'],
          lambda M, D, c: str(D['virtual_desktops']) if D['virtual_desktops']['switches'] >= 1 else None),
    _rule('page_titles', 'A page number shows in a window title', 'Time per page is measurable for that program', 'Start recording page numbers: time per page, skipped pages, repeat visits.', 'high', ['apps'],
          lambda M, D, c: str(M['content']['page_number_in_title_for_programs']) if M['content']['page_number_in_title_for_programs'] else None),
    # ---- rules that need data this script does not collect yet (listed so nothing is forgotten)
    _rule('site_category', 'Browser tab is a video, social or shopping site', 'Off-task browsing (Windows cannot tell Claude from YouTube; the tab title is all it sees)',
          'Nudge after 2 minutes on a distraction site; stay quiet on study sites.', 'high', ['browser_extension'], None),
    _rule('error_loop', 'The same error or failing tests again and again in VS Code', 'Stuck on a bug', 'Offer a hint, or ask what you already tried.', 'high', ['vscode_extension'], None),
    _rule('self_report_calibration', 'Your "focused / tired / stuck" taps disagree with the rules above', 'The thresholds need tuning', 'Adjust thresholds per person.', 'high', ['self_report'], None),
    _rule('quiz_trend', 'Quiz or flashcard scores falling while study time rises', 'Studying hard but not retaining', 'Suggest a different method (active recall, spacing).', 'high', ['quiz_site'], None),
]


def print_rules(out=print):
    out('WHAT SYMBIOTE SHOULD MAKE OF WHAT YOU DO  (every rule is a hypothesis until your self-reports confirm it)\n')
    for r in RULES:
        out(f"[{r['id']}]  confidence: {r['conf']}" + (f"   NEEDS: {', '.join(x for x in r['uses'] if x in ('browser_extension', 'vscode_extension', 'self_report', 'quiz_site'))}" if r['test'] is None else ''))
        out(f"   IF    {r['when']}")
        out(f"   MEANS {r['means']}")
        out(f"   DOES  {r['does']}\n")


# ═════════════════════════ Windows layer ═════════════════════════
class WinLayer:
    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)      # real pixels, so cursor and windows line up
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        self.u = u = ctypes.WinDLL('user32', use_last_error=True)
        self.k = k = ctypes.WinDLL('kernel32', use_last_error=True)
        H, DW, LP = wintypes.HWND, wintypes.DWORD, wintypes.LPARAM
        u.GetForegroundWindow.restype = H
        u.GetWindowThreadProcessId.argtypes = [H, ctypes.POINTER(DW)]
        u.GetWindowRect.argtypes = [H, ctypes.POINTER(wintypes.RECT)]
        u.GetWindowTextLengthW.argtypes = [H]
        u.GetClassNameW.argtypes = [H, wintypes.LPWSTR, ctypes.c_int]
        u.WindowFromPoint.argtypes = [wintypes.POINT]
        u.WindowFromPoint.restype = H
        u.GetAncestor.argtypes = [H, wintypes.UINT]
        u.GetAncestor.restype = H
        u.GetKeyboardLayout.argtypes = [DW]
        u.GetKeyboardLayout.restype = ctypes.c_void_p
        u.OpenInputDesktop.argtypes = [DW, wintypes.BOOL, DW]
        u.OpenInputDesktop.restype = ctypes.c_void_p
        u.CloseDesktop.argtypes = [ctypes.c_void_p]
        u.GetWindowTextW.argtypes = [H, wintypes.LPWSTR, ctypes.c_int]
        u.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        u.MonitorFromWindow.argtypes = [H, DW]
        u.MonitorFromWindow.restype = ctypes.c_void_p
        u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        u.IsWindowVisible.argtypes = [H]
        u.GetWindowLongW.argtypes = [H, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
        k.GetTickCount.restype = DW
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [DW, wintypes.BOOL, DW]
        k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, DW, wintypes.LPWSTR, ctypes.POINTER(DW)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]

        class LII(ctypes.Structure):
            _fields_ = [('cbSize', wintypes.UINT), ('dwTime', DW)]

        class MONINFO(ctypes.Structure):
            _fields_ = [('cbSize', DW), ('rcMonitor', wintypes.RECT), ('rcWork', wintypes.RECT), ('dwFlags', DW)]

        self.LII, self.MONINFO = LII, MONINFO
        self.mon_ids = {}
        self._ex, self.audio_reason, self._audio_fail = {}, 'not tried', 0
        self._tb, self._tb_t = None, 0.0
        self._exe_cache = {}

    def exe_of(self, hwnd):
        ct, wt = self.ct, self.wt
        pid = wt.DWORD()
        self.u.GetWindowThreadProcessId(hwnd, ct.byref(pid))
        if pid.value in self._exe_cache:
            return self._exe_cache[pid.value]
        exe = ''
        h = self.k.OpenProcess(0x1000, False, pid.value)
        if h:
            size, buf = wt.DWORD(520), ct.create_unicode_buffer(520)
            if self.k.QueryFullProcessImageNameW(h, 0, buf, ct.byref(size)):
                exe = os.path.basename(buf.value).lower()
            self.k.CloseHandle(h)
        self._exe_cache[pid.value] = exe
        if len(self._exe_cache) > 500:
            self._exe_cache.clear()
        return exe

    def taskbar(self, now):
        if now - self._tb_t < 5.0:
            return self._tb
        ct, wt = self.ct, self.wt
        wa = wt.RECT()
        sw, sh = self.u.GetSystemMetrics(0), self.u.GetSystemMetrics(1)
        tb = None
        if self.u.SystemParametersInfoW(0x30, 0, ct.byref(wa), 0):
            if wa.bottom < sh:
                tb = (0, wa.bottom, sw, sh)
            elif wa.top > 0:
                tb = (0, 0, sw, wa.top)
            elif wa.left > 0:
                tb = (0, 0, wa.left, sh)
            elif wa.right < sw:
                tb = (wa.right, 0, sw, sh)
        self._tb, self._tb_t = tb, now
        return tb

    def sample(self, now):
        ct, wt, u, k = self.ct, self.wt, self.u, self.k
        pt = wt.POINT()
        u.GetCursorPos(ct.byref(pt))
        li = self.LII()
        li.cbSize = ct.sizeof(self.LII)
        u.GetLastInputInfo(ct.byref(li))
        s = {'x': pt.x, 'y': pt.y, 'idle': ((k.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0, 'exe': '', 'title': '',
             'hwnd': 0, 'rect': None, 'mon_rect': None, 'mon_idx': None, 'taskbar': self.taskbar(now)}
        hwnd = u.GetForegroundWindow()
        if hwnd:
            s['hwnd'] = int(hwnd)
            s['exe'] = self.exe_of(hwnd)
            n = u.GetWindowTextLengthW(hwnd)
            tb = ct.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, tb, n + 1)
            s['title'] = tb.value
            cb = ct.create_unicode_buffer(256)
            u.GetClassNameW(hwnd, cb, 256)
            s['cls'] = cb.value
            r = wt.RECT()
            if u.GetWindowRect(hwnd, ct.byref(r)):
                s['rect'] = (r.left, r.top, r.right, r.bottom)
            hm = u.MonitorFromWindow(hwnd, 2)
            if hm:
                mi = self.MONINFO()
                mi.cbSize = ct.sizeof(self.MONINFO)
                if u.GetMonitorInfoW(hm, ct.byref(mi)):
                    rc = mi.rcMonitor
                    s['mon_rect'] = (rc.left, rc.top, rc.right, rc.bottom)
                    s['mon_idx'] = self.mon_ids.setdefault(hm, len(self.mon_ids))
        try:
            hw = u.WindowFromPoint(pt)                      # the window under the cursor (that is what the wheel scrolls)
            if hw:
                s['under'] = self.exe_of(u.GetAncestor(hw, 2) or hw)
        except Exception:
            pass
        if hwnd:
            try:
                tid = u.GetWindowThreadProcessId(hwnd, ct.byref(wt.DWORD()))
                s['layout'] = hex(int(u.GetKeyboardLayout(tid) or 0) & 0xFFFF)     # which keyboard language is active
            except Exception:
                pass
        try:
            s.update(self.extras(now))
        except Exception:
            pass
        return s

    def count_windows(self):
        ct, wt, u = self.ct, self.wt, self.u
        cnt = [0]
        PROC = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        dwm = ct.WinDLL('dwmapi')

        def cb(h, _l):
            try:
                if u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) > 0 and not (u.GetWindowLongW(h, -20) & 0x80):
                    cloaked = wt.DWORD(0)
                    dwm.DwmGetWindowAttribute(wt.HWND(h), 14, ct.byref(cloaked), 4)
                    if not cloaked.value:
                        cnt[0] += 1
            except Exception:
                pass
            return True
        u.EnumWindows(PROC(cb), 0)
        return cnt[0]

    def extras(self, now):
        """Lock state, notification state, sound, virtual desktops. Each is cached and re-read every 1 to 5 s."""
        e, u, ct = self._ex, self.u, self.ct
        if now - e.get('t_lock', -9.0) >= 1.0:
            e['t_lock'] = now
            try:
                h = u.OpenInputDesktop(0, False, 0x100)     # fails while the lock screen has the input desktop
                e['locked'] = not h
                if h:
                    u.CloseDesktop(h)
            except Exception:
                e['locked'] = None
        if now - e.get('t_slow', -99.0) >= 5.0:
            e['t_slow'] = now
            try:
                v = ct.c_int(0)
                hr = ct.windll.shell32.SHQueryUserNotificationState(ct.byref(v))
                e['notif'] = v.value if hr == 0 else None
            except Exception:
                e['notif'] = None
            e['audio'] = self._audio()
            e['vd_count'] = e['vd_id'] = None
            try:
                import winreg
                for path in (r'Software\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops',
                             r'Software\Microsoft\Windows\CurrentVersion\Explorer\SessionInfo\1\VirtualDesktops'):
                    try:
                        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                            ids = winreg.QueryValueEx(key, 'VirtualDesktopIDs')[0]
                            e['vd_count'] = max(1, len(ids) // 16)
                            try:
                                e['vd_id'] = bytes(winreg.QueryValueEx(key, 'CurrentVirtualDesktop')[0]).hex()[:16]
                            except OSError:
                                pass
                            break
                    except OSError:
                        continue
            except Exception:
                pass
        return {k: e.get(k) for k in ('locked', 'notif', 'audio', 'vd_count', 'vd_id')}

    def _audio(self):
        """Programs currently making sound. Needs the optional package pycaw; otherwise reported as unavailable."""
        if self._audio_fail >= 3:
            return None
        try:
            from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
        except Exception:
            self.audio_reason, self._audio_fail = 'unavailable: pip install pycaw', 99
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
            self.audio_reason = 'ok'
            return sorted(out)
        except Exception as ex:
            self._audio_fail += 1
            self.audio_reason = f'unavailable: {type(ex).__name__}: {ex}'
            return None

    def device(self):
        ct, wt, k = self.ct, self.wt, self.k
        d = {}

        class SPS(ct.Structure):
            _fields_ = [('ac', ct.c_ubyte), ('flag', ct.c_ubyte), ('pct', ct.c_ubyte), ('sys', ct.c_ubyte), ('life', wt.DWORD), ('full', wt.DWORD)]

        class MEM(ct.Structure):
            _fields_ = [('len', wt.DWORD), ('load', wt.DWORD)] + [(n, ct.c_ulonglong) for n in
                                                                    ('tp', 'ap', 'tpf', 'apf', 'tv', 'av', 'axv')]
        try:
            p = SPS()
            if k.GetSystemPowerStatus(ct.byref(p)):
                d['has_battery'] = p.flag != 128
                d['battery_percent'] = None if p.pct == 255 else int(p.pct)
                d['plugged_in'] = {0: False, 1: True}.get(p.ac)
        except Exception:
            pass
        try:
            m = MEM()
            m.len = ct.sizeof(MEM)
            if k.GlobalMemoryStatusEx(ct.byref(m)):
                d['memory_load_pct'] = int(m.load)
        except Exception:
            pass
        try:
            idle, kern, usr = wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
            if k.GetSystemTimes(ct.byref(idle), ct.byref(kern), ct.byref(usr)):
                f = lambda x: (x.dwHighDateTime << 32) | x.dwLowDateTime
                now = (f(idle), f(kern) + f(usr))
                prev = getattr(self, '_cpu', None)
                self._cpu = now
                if prev and now[1] - prev[1] > 0:
                    d['cpu_pct'] = int(round(100 * (1 - (now[0] - prev[0]) / (now[1] - prev[1]))))
        except Exception:
            pass
        try:
            d['monitors'] = int(self.u.GetSystemMetrics(80))
        except Exception:
            pass
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
                d['dark_mode'] = winreg.QueryValueEx(key, 'AppsUseLightTheme')[0] == 0
        except Exception:
            pass
        return d


class NetThread(threading.Thread):
    """Checks the internet every 15 s in the background (so a slow check never freezes the sampler)."""

    def __init__(self, q, every=15.0):
        super().__init__(daemon=True)
        self.q, self.every, self.stop_ev = q, every, threading.Event()

    def run(self):
        while not self.stop_ev.is_set():
            up = False
            for host in ('1.1.1.1', '8.8.8.8'):
                try:
                    socket.create_connection((host, 53), timeout=2.0).close()
                    up = True
                    break
                except Exception:
                    pass
            self.q.append((time.time(), 'net', up))
            self.stop_ev.wait(self.every)


class Hooks(threading.Thread):
    """Low-level mouse + keyboard hooks. They only LISTEN (every event is passed straight on). One thread, one message loop."""

    def __init__(self, W, q):
        super().__init__(daemon=True)
        self.W, self.q, self.kc = W, q, KeyClassifier()
        self.ready, self.error, self.tid = threading.Event(), None, None

    def run(self):
        ct, wt, u, k = self.W.ct, self.W.wt, self.W.u, self.W.k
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
            q, kc = self.q, self.kc

            def kb_proc(n, w, l):
                try:
                    if n == 0 and w in (0x100, 0x101, 0x104, 0x105):
                        vk = ct.cast(l, ct.POINTER(KBD)).contents.vk
                        t = time.time()
                        down = w in (0x100, 0x104)
                        cat, combo, rep, hold = kc.feed(vk, down, t)     # only the category leaves this line
                        q.append((t, 'key', cat, combo, down, rep, hold))
                except Exception:
                    pass
                return u.CallNextHookEx(None, n, w, l)

            def ms_proc(n, w, l):
                try:
                    if n == 0 and w != 0x200:
                        m = ct.cast(l, ct.POINTER(MSL)).contents
                        t = time.time()
                        names = {0x201: ('left', True), 0x202: ('left', False), 0x204: ('right', True), 0x205: ('right', False),
                                 0x207: ('middle', True), 0x208: ('middle', False)}
                        if w in names:
                            q.append((t, 'btn', names[w][0], names[w][1], m.pt.x, m.pt.y))
                        elif w in (0x20B, 0x20C):
                            q.append((t, 'btn', 'back' if (m.data >> 16) == 1 else 'forward', w == 0x20B, m.pt.x, m.pt.y))
                        elif w in (0x20A, 0x20E):
                            q.append((t, 'wheel', ct.c_short(m.data >> 16).value, w == 0x20E, kc.has('ctrl')))
                except Exception:
                    pass
                return u.CallNextHookEx(None, n, w, l)
            self._kb, self._ms = HOOKPROC(kb_proc), HOOKPROC(ms_proc)       # keep references alive
            hmod = k.GetModuleHandleW(None)
            h1 = u.SetWindowsHookExW(13, self._kb, hmod, 0)
            h2 = u.SetWindowsHookExW(14, self._ms, hmod, 0)
            if not h1 or not h2:
                raise OSError(f'could not install hooks (error {ct.get_last_error()})')
            self.tid = k.GetCurrentThreadId()
            self.ready.set()
            msg = wt.MSG()
            while u.GetMessageW(ct.byref(msg), None, 0, 0) > 0:
                u.TranslateMessage(ct.byref(msg))
                u.DispatchMessageW(ct.byref(msg))
            u.UnhookWindowsHookEx(h1)
            u.UnhookWindowsHookEx(h2)
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'
            self.ready.set()

    def stop(self):
        if self.tid:
            self.W.u.PostThreadMessageW(self.tid, 0x12, 0, 0)


# ═════════════════════════ fake session (for --simulate / --selftest, runs anywhere) ═════════════════════════
def fake_session(an, t0=1000.0):
    kc = KeyClassifier()
    ev = []

    def key(t, vk, hold=0.08):
        for down, tt in ((True, t), (False, t + hold)):
            cat, combo, rep, h = kc.feed(vk, down, tt)
            ev.append((tt, 'key', cat, combo, down, rep, h))

    def chord(t, mod, vk):
        for vkk, down, tt in ((mod, True, t), (vk, True, t + .03), (vk, False, t + .08), (mod, False, t + .12)):
            cat, combo, rep, h = kc.feed(vkk, down, tt)
            ev.append((tt, 'key', cat, combo, down, rep, h))

    def btn(t, name, x, y, hold=0.06):
        ev.append((t, 'btn', name, True, x, y))
        ev.append((t + hold, 'btn', name, False, x, y))

    def seq(steps):
        for vkk, down, tt in steps:
            cat, combo, rep_, h = kc.feed(vkk, down, tt)
            ev.append((tt, 'key', cat, combo, down, rep_, h))
    T = lambda s: t0 + s
    for i in range(30):
        key(T(2 + i * 0.15), 0x41 + i % 26)                     # 30 letters
    key(T(6.8), 0x20)
    for i in range(3):
        key(T(7.2 + i * 0.15), 0x08)                            # 3 backspaces
    chord(T(8.0), 0x11, 0x53)                                   # Ctrl+S
    chord(T(9.0), 0x11, 0x46)                                   # Ctrl+F
    chord(T(15.0), 0x11, 0x43)                                  # Ctrl+C (in code.exe)
    chord(T(21.0), 0x11, 0x56)                                  # Ctrl+V (in chrome.exe)
    chord(T(22.0), 0x12, 0x09)                                  # Alt+Tab
    chord(T(22.5), 0x11, 0x09)                                  # Ctrl+Tab
    chord(T(23.0), 0x12, 0x25)                                  # Alt+Left = back
    chord(T(23.5), 0x11, 0xBB)                                  # Ctrl+plus = zoom
    key(T(24.0), 0x22)                                          # PageDown
    key(T(26.0), 0x25)                                          # arrow
    key(T(26.3), 0x24)                                          # Home
    key(T(26.6), 0x23)                                          # End
    seq([(0x5B, True, T(27.0)), (0x10, True, T(27.02)), (0x53, True, T(27.05)), (0x53, False, T(27.1)),
         (0x10, False, T(27.12)), (0x5B, False, T(27.15))])     # Win+Shift+S screenshot
    chord(T(27.5), 0x11, 0x43)                                  # Ctrl+C in chrome
    chord(T(44.0), 0x11, 0x56)                                  # Ctrl+V in code.exe  (chrome -> code)
    for i in range(10):
        key(T(19.5 + i * 0.15), 0x41 + i)                       # typing in VS Code right after scrolling the other half
    for x, up in ((0, True), (15, True), (30, True), (45, False), (60, False), (75, True), (90, True)):
        ev.append((T(x), 'net', up))                            # internet checks: one 30 s outage
    for i in range(10):
        ev.append((T(10 + i * 0.1), 'wheel', -120, False, False))   # wheel down
    for i in range(4):
        ev.append((T(13 + i * 0.1), 'wheel', 120, False, False))    # wheel back up
    for i in range(20):
        ev.append((T(16 + i * 0.03), 'wheel', -15, False, False))   # touchpad-style steps
    ev.append((T(17.5), 'wheel', 120, True, False))                 # sideways
    for i in range(3):
        ev.append((T(18 + i * 0.1), 'wheel', 120, False, True))     # Ctrl+wheel zoom
    btn(T(11.0), 'right', 500, 400)
    btn(T(9.5), 'left', 500, 400)
    btn(T(9.8), 'left', 500, 400)                               # one real double click
    for i in range(5):
        btn(T(12.0 + i * 0.2), 'left', 520, 420, 0.05)          # rage clicks
    ev.append((T(13.5), 'btn', 'left', True, 1090, 300))         # scrollbar drag, right edge of window
    ev.append((T(14.2), 'btn', 'left', False, 1090, 520))
    ev.append((T(14.5), 'btn', 'left', True, 300, 300))          # drag-select
    ev.append((T(15.0), 'btn', 'left', False, 450, 300))
    ev.append((T(25.0), 'btn', 'back', True, 400, 400))
    ev.sort(key=lambda e: e[0])

    def sample(s):
        exe, title = 'code.exe', 'a.py - proj - Visual Studio Code'
        rect, idle = (100, 100, 1100, 900), 0.0
        x, y = 500 + 200 * math.sin(s), 400 + 150 * math.cos(s * 1.3)
        if 20 <= s < 30:
            exe, title = 'chrome.exe', 'Docs - Google Chrome'
        elif 30 <= s < 40:
            exe, title = 'acrord32.exe', 'report.pdf - Page 3 of 10'
        cls, rect_override = 'Chrome_WidgetWin_1', None
        if 40.2 <= s < 41.5:
            exe, title, cls, rect_override = 'explorer.exe', 'Program Manager', 'Progman', (0, 0, 1920, 1080)
        if 5 <= s < 9.5:
            x, y = 600, 500                                      # cursor parked: hover
        if 24 <= s < 26:
            x, y = 800, 1060                                     # on the taskbar
        if 27 <= s < 28:
            y = 110                                              # tab/title bar
        if 28 <= s < 29:
            x, y = 1090, 105                                     # close corner
        if 31 <= s < 34.5:
            x, y = 500 + (1.2 if round(s * 20) % 2 else -1.2), 500   # tiny shaking
        if 35 <= s < 38:
            x, y = 300 + (s - 35) * 100, 500                     # following a line of text
        if 45 <= s < 46:
            rect = (100, 100, 1500, 950)                         # resize
        elif 46 <= s < 48:
            rect = (0, 0, 1920, 1080)                            # fullscreen
        elif 48 <= s < 52:
            rect = (0, 0, 960, 1040)                             # snapped to half
        if 55 <= s < 62:
            idle = 200.0
        if rect_override:
            rect = rect_override
        hwnd = 2 if cls == 'Progman' else 1
        if 52.5 <= s < 55:
            exe, title, hwnd = 'discord.exe', 'Discord', 3
        d = {'x': x, 'y': y, 'idle': idle, 'exe': exe, 'title': title, 'cls': cls, 'hwnd': hwnd, 'rect': rect,
             'mon_rect': (0, 0, 1920, 1080), 'mon_idx': 0, 'taskbar': (0, 1040, 1920, 1080), 'nwin': 7 if s > 10 else 5,
             'under': 'chrome.exe' if 15.5 <= s < 18.5 else exe,
             'locked': 42.0 <= s < 43.5,
             'audio': ['chrome.exe'] if (20 <= s < 28 or 56 <= s < 60) else ['spotify.exe'] if 44 <= s < 47 else [],
             'notif': 3 if 46 <= s < 48 else 6 if 52 <= s < 54 else 5,
             'layout': '0x40c' if 30 <= s < 38 else '0x409',
             'vd_count': 2, 'vd_id': 'aaaa1111' if s < 25 else 'bbbb2222'}
        if d['locked']:
            d.update(exe='', title='', rect=None, mon_rect=None, hwnd=0, cls='LockApp', idle=0.5, under='')
        return d
    an.on_device(t0, {'has_battery': True, 'battery_percent': 80, 'plugged_in': False, 'memory_load_pct': 55, 'cpu_pct': 12,
                      'monitors': 1, 'dark_mode': True, 'internet': True})
    i, t = 0, 0.0
    wake_events = [(T(95.5), 'key', 'char', None, True, False, None), (T(95.6), 'key', 'char', None, False, False, 0.1)]
    ev += wake_events
    ev.sort(key=lambda e: e[0])
    mid = False
    while t <= 100.0:
        if not mid and t >= 50.0:
            mid = True
            an.on_device(T(50), {'has_battery': True, 'battery_percent': 79, 'plugged_in': True, 'memory_load_pct': 55, 'cpu_pct': 13, 'monitors': 1, 'dark_mode': True})
        while i < len(ev) and ev[i][0] <= T(t):
            an.on_event(ev[i])
            i += 1
        if not (62.0 <= t < 95.0):                              # laptop asleep: no samples
            an.on_sample(T(t), sample(t))
        t += 0.05
    an.on_device(T(100), {'has_battery': True, 'battery_percent': 79, 'plugged_in': False, 'memory_load_pct': 56, 'cpu_pct': 14, 'monitors': 1, 'dark_mode': True, 'internet': True})
    return T(100)


def print_report(rep, out=print):
    out('')
    out('=' * 78)
    out('RESULTS: which signals were SEEN in this run')
    out('=' * 78)
    sec = None
    for c in rep['checklist']:
        if c['section'] != sec:
            sec = c['section']
            out(f'\n{sec}')
        out(f"  [{'YES' if c['seen'] else ' - '}] {c['signal']}")
        out(f"        {c['evidence'] if c['seen'] else c['verdict']}")
    s = rep['summary']
    out(f"\nSeen {s['seen']} of {s['signals_checked']}. Not seen: {', '.join(s['not_seen_ids']) or 'none'}")
    mn = rep['meanings']
    out('')
    out('=' * 78)
    out('WHAT IT MEANS (from what you did in this run; each is a hypothesis, not a fact)')
    out('=' * 78)
    if not mn['fired']:
        out('  Nothing in this run was strong enough to trigger a rule. Run longer or use --guide.')
    for f in mn['fired']:
        out(f"\n  * {f['meaning']}   [confidence: {f['confidence']}]")
        out(f"      because: {f['pattern']}")
        out(f"      evidence: {f['evidence']}")
        out(f"      Symbiote would: {f['action']}")
    if mn['cannot_evaluate_yet']:
        out('\n  Cannot be judged yet (needs data not collected here): ' + ', '.join(b['id'] for b in mn['cannot_evaluate_yet']))


def _session_unit_test():
    """Realistic idle: 60 s of work, 340 s with no input, back at work: expect 2 sessions and a break of about 340 s."""
    an = Analyzer(0.0, session_gap=300.0)
    t = 0.0
    while t <= 460.0:
        idle = 0.0 if t < 60 else (t - 60) if t < 400 else 0.0
        an.on_sample(t, {'x': 10, 'y': 10, 'idle': idle, 'exe': 'code.exe'})
        t += 0.05
    D = an.derive(460.0, 460.0)['sessions']
    return D['count'] == 2 and 330 < D['breaks_between_s'][0] < 350 and 0.9 < D['list'][0]['minutes'] < 1.1, str(D)


def selftest():
    an = Analyzer(1000.0, study=['code.exe', 'acrord32.exe'], distract=['discord.exe'])
    end = fake_session(an)
    rep = an.report(end)
    bad = [c for c in rep['checklist'] if not c['seen']]
    for c in rep['checklist']:
        print(f"  [{'PASS' if c['seen'] else 'FAIL'}] {c['id']}: {c['evidence'] or c['verdict']}", file=sys.stderr)
    # exact-value checks on things the fake session pins down
    K, S, M = rep['metrics']['keyboard'], rep['metrics']['scroll'], rep['metrics']['mouse']
    checks = [('letters counted as typing, not shortcuts', K['key_counts'].get('char') == 31 or K['key_counts'].get('char', 0) >= 30),
              ('backspaces = 3', K['key_counts'].get('backspace') == 3),
              ('Ctrl+F once', K['shortcuts'].get('ctrl+f') == 1),
              ('no letter identity stored', all(k in ('char', 'space', 'backspace', 'enter', 'pagedown', 'arrow', 'shortcut', 'tab', 'delete', 'home', 'end', 'pageup', 'esc', 'fkey', 'other') for k in K['key_counts'])),
              ('wheel vs touchpad split', S['input_type_events'].get('wheel') == 14 and S['input_type_events'].get('touchpad') == 20),
              ('one scroll-back', S['scroll_backs'] >= 1),
              ('one rage click', M['rage_clicks'] == 1),
              ('copy/paste between programs both ways', rep['metrics']['content']['copy_to_paste_programs'] == {'code.exe -> chrome.exe': 1, 'chrome.exe -> code.exe': 1}),
              ('sleep gap found (33 s)', len(rep['metrics']['idle_and_sleep']['sleep_or_pause_gaps_s']) == 1),
              ('zoom: ctrl+wheel and ctrl+plus', S['zoom_actions'] == 2),
              ('rage clicks are not counted as double-clicks (1 real double)', M['double_clicks'] == 1),
              ('desktop in front is not fullscreen', rep['metrics']['screen']['fullscreen_entries'] == 1),
              ('hover includes first 3 s', rep['metrics']['mouse']['hover_still_seconds'] >= 3.0)]
    D, MN = rep['derived'], rep['meanings']
    fired = {f['id'] for f in MN['fired']}
    rid = [r['id'] for r in RULES]
    checks += [
        ('arrow, Home, End seen once each', K['key_counts'].get('arrow') == 1 and K['key_counts'].get('home') == 1 and K['key_counts'].get('end') == 1),
        ('Win+Shift+S counted as screenshot, not letters', K['shortcuts'].get('screenshot') == 1),
        ('reading and writing both measured', D['modes_seconds'].get('writing', 0) >= 5 and D['modes_seconds'].get('reading_or_scrolling', 0) >= 5),
        ('read in chrome, typed in code: 1 cycle', D['reference_to_write']['cycles'] >= 1 and 'chrome.exe -> code.exe' in D['reference_to_write']['pairs']),
        ('scroll credited to window under cursor (20 unfocused)', D['attribution']['wheel_events_on_unfocused_window'] >= 20),
        ('resume time measured after a switch', D['resume_cost_s']['count'] >= 1),
        ('one manual lock found', len(D['locks']) == 1 and D['locks'][0]['kind'].startswith('manual')),
        ('sound by program and sound with no input', D['audio']['seconds_by_program'].get('chrome.exe', 0) >= 5 and D['audio']['audio_with_no_input_s'] >= 3),
        ('Windows fullscreen state seen (about 2 s)', 1.5 <= D['fullscreen_confirmed_by_windows_s'] <= 3),
        ('two keyboard layouts, two switches', len(D['keyboard_layouts']['seen']) == 2 and D['keyboard_layouts']['switches_inside_one_window'] == 2),
        ('one virtual desktop switch', D['virtual_desktops']['switches'] == 1),
        ('one 30 s internet outage', D['internet']['outages'] == 1 and 25 <= D['internet']['longest_s'] <= 35),
        ('plug in then unplug = 2 charger changes', D['battery']['plug_changes'] == 2),
        ('distraction program timed (about 2.5 s) and first-distraction time set', 2 <= D['focus']['distraction_s'] <= 3 and D['focus']['first_distraction_at_s'] is not None),
        ('rules fired: rage, copy_loop, unfocused_scrolling, internet_outage, manual_lock, page_titles',
         {'rage', 'copy_loop', 'unfocused_scrolling', 'internet_outage', 'manual_lock', 'page_titles'} <= fired),
        ('rules that need other data are listed, not guessed', {'site_category', 'error_loop', 'self_report_calibration', 'quiz_trend'} <= {b['id'] for b in MN['cannot_evaluate_yet']}),
        ('rule ids are unique', len(rid) == len(set(rid))),
        ('two sessions and a 340 s break (realistic idle)',) + _session_unit_test()[:1],
    ]
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {n}", file=sys.stderr)
    print('  fired:', sorted(fired), file=sys.stderr)
    print(json.dumps({'selftest': 'pass' if not bad and not fails else 'fail', 'checklist_not_seen': [c['id'] for c in bad], 'exact_checks_failed': fails}))
    return 0 if not bad and not fails else 1


STUDY_DEFAULT = 'code.exe,cursor.exe,obsidian.exe,notepad.exe,winword.exe,powerpnt.exe,excel.exe,acrord32.exe,sumatrapdf.exe,windowsterminal.exe,pycharm64.exe,idea64.exe,devenv.exe,onenote.exe'
DISTRACT_DEFAULT = 'discord.exe,steam.exe,whatsapp.exe,telegram.exe,epicgameslauncher.exe,netflix.exe'

# --guide: a checklist to perform while the test runs, covering everything not yet confirmed (seconds, instruction)
GUIDE = [
    (25, 'TYPE two sentences in VS Code. Make a typo and fix it with Backspace.'),
    (15, 'Press Home, End, an arrow key, PageDown and PageUp. In the browser press Ctrl+Tab.'),
    (15, 'Swipe SIDEWAYS with two fingers on a page that is wider than the window.'),
    (15, 'Drag a window SCROLLBAR (the bar at the right edge).'),
    (15, 'Alt+Tab to another program and back. Then press Alt+Left (or a mouse side button) to go back.'),
    (10, 'Click ONE spot 5 times fast (rage click).'),
    (20, 'Select some text by click-and-drag. Press Ctrl+F. Zoom with Ctrl + mouse wheel.'),
    (25, 'Copy in VS Code (Ctrl+C) and paste in Chrome (Ctrl+V). Then copy in Chrome and paste in VS Code.'),
    (20, 'With VS Code focused, SCROLL the other half (Claude) WITHOUT clicking it. Then type a few words in VS Code.'),
    (20, 'Resize a window by dragging its edge. Then maximise it and restore it.'),
    (20, 'Press F11 in the browser, wait 8 seconds, press F11 again.'),
    (10, 'Press Win+Shift+S (screenshot), then Esc to cancel.'),
    (25, 'Open a PDF or slides whose title shows a page number, and turn two pages.'),
    (10, 'Move the cursor to the taskbar, then the tab bar, then the top-right corner.'),
    (15, 'Play a video or music for a few seconds (for the sound check).'),
    (10, 'If you have 2 keyboard languages: press Win+Space. Virtual desktops: Win+Ctrl+Right then Left.'),
    (65, 'STOP. Do nothing for 60 seconds (idle bands).'),
    (25, 'Press Win+L to lock. Wait 10 seconds. Sign back in (the test keeps running).'),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description='Watch real laptop use and report which Symbiote signals were seen, and what they mean.')
    ap.add_argument('--minutes', type=float, default=None, help='how long to watch (default 10, or the length of --guide)')
    ap.add_argument('--out', default='live_signals_results.json')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--guide', action='store_true', help='print step-by-step things to do so every untested signal gets triggered')
    ap.add_argument('--rules', action='store_true', help='print the full table: pattern -> what it means -> what Symbiote does')
    ap.add_argument('--study', default=STUDY_DEFAULT, help='comma list of study programs')
    ap.add_argument('--distract', default=DISTRACT_DEFAULT, help='comma list of distraction programs')
    ap.add_argument('--session-gap', type=float, default=300.0, help='seconds without input that end a session (default 300)')
    ap.add_argument('--simulate', action='store_true')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args(argv)
    if a.rules:
        print_rules()
        return 0
    if a.selftest:
        return selftest()
    study = [x.strip().lower() for x in a.study.split(',') if x.strip()]
    distract = [x.strip().lower() for x in a.distract.split(',') if x.strip()]
    meta = {'tool': 'symbiote live_signals_test', 'os': platform.platform(), 'python': platform.python_version(),
            'config': {'study_programs': study, 'distraction_programs': distract, 'session_gap_s': a.session_gap}}
    clock = lambda t: time.strftime('%H:%M:%S', time.localtime(t))
    live = (lambda t, m: None) if a.quiet else (lambda t, m: print(f'  {clock(t)}  {m}', flush=True))
    if a.simulate:
        an = Analyzer(1000.0, live=lambda t, m: print(f'  sim +{t - 1000:5.1f}s  {m}') if not a.quiet else None,
                      study=['code.exe', 'acrord32.exe'], distract=['discord.exe'], session_gap=a.session_gap)
        end = fake_session(an)
        rep = an.report(end)
        meta['mode'] = 'simulated'
    else:
        if os.name != 'nt':
            print('Live mode reads Windows input. Run it on your Windows laptop, or use --simulate / --selftest here.', file=sys.stderr)
            return 2
        if a.minutes is None:
            a.minutes = (sum(x for x, _ in GUIDE) / 60.0 + 0.2) if a.guide else 10.0
        W = WinLayer()
        q = collections.deque()
        hooks = Hooks(W, q)
        hooks.start()
        hooks.ready.wait(5)
        if hooks.error or not hooks.tid:
            print(f'Could not start the input listener: {hooks.error}', file=sys.stderr)
            return 3
        net = NetThread(q)
        net.start()
        t0 = time.time()
        an = Analyzer(t0, live=live, study=study, distract=distract, session_gap=a.session_gap)
        an.on_device(t0, W.device())
        end_at = t0 + a.minutes * 60
        next_hb, next_win, next_dev, next_save = t0 + 5, t0, t0 + 15, t0 + 30
        starts, acc = [], 0
        for sec, _ in GUIDE:
            starts.append(acc)
            acc += sec
        gi = 0
        print(f'Watching for {a.minutes:.1f} minutes. ' + ('Follow the STEP lines below.' if a.guide else 'Use your laptop normally: type, scroll, click, switch apps, take a break.'))
        try:
            import pycaw  # noqa: F401
        except Exception:
            print('(Sound detection is off. To turn it on: pip install pycaw)')
        print('Press Ctrl+C here to stop early. Live feed below (no letters or window titles are shown or saved):\n')
        try:
            while time.time() < end_at:
                now = time.time()
                if a.guide and gi < len(GUIDE) and now - t0 >= starts[gi]:
                    print(f'\n  >>> STEP {gi + 1}/{len(GUIDE)} ({GUIDE[gi][0]} s): {GUIDE[gi][1]}\n', flush=True)
                    gi += 1
                while q:
                    an.on_event(q.popleft())
                s = W.sample(now)
                if now >= next_win:
                    s['nwin'] = W.count_windows()
                    next_win = now + 5
                an.on_sample(now, s)
                if now >= next_hb and not a.quiet:
                    hb = an.heartbeat(now)
                    if hb:
                        print(f'  {clock(now)}  {hb}', flush=True)
                    next_hb = now + 5
                if now >= next_dev:
                    an.on_device(now, W.device())
                    next_dev = now + 15
                if now >= next_save:
                    with open(a.out, 'w', encoding='utf-8') as f:
                        json.dump({'meta': meta, 'partial': True, **an.report(now)}, f, indent=2, ensure_ascii=False)
                    next_save = now + 30
                time.sleep(0.05)
        except KeyboardInterrupt:
            print('\nstopped early')
        finally:
            hooks.stop()
            net.stop_ev.set()
        while q:
            an.on_event(q.popleft())
        an.on_device(time.time(), W.device())
        end = time.time()
        rep = an.report(end)
        meta['mode'] = 'live'
        meta['sound_reader'] = W.audio_reason
    doc = {'meta': meta, **rep}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
    print_report(rep)
    print(f'\nFull JSON written to: {os.path.abspath(a.out)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
