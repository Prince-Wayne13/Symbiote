"""window_probe: a TEST for one idea. Can Symbiote tell which file you are looking at in VS Code,
and for how long, from the title of the window that is in front?

Run it on your Windows laptop, in a normal terminal (not inside VS Code).

EASIEST TEST (no folder needed): see what window is in front of you, live, for 60 seconds.

    python tools/window_probe.py

Switch between apps and VS Code files and watch the lines it prints. Add --hide-titles to show program names only.

FULL TEST (matches VS Code files to a project folder, needs the folder so it can find the file):

    python tools/window_probe.py --root C:\\path\\to\\your\\project --seconds 120

While it runs (2 minutes), do these four things, about 20 seconds each:
  1. click between two or three files in VS Code
  2. type a few characters in a file and DO NOT save (the title gets a dot)
  3. save it (Ctrl+S)
  4. take your hands off the keyboard for 30 seconds, then switch to another app and back

At the end it prints a table and a checklist. Send me the checklist (and the table if you like).

Privacy: it only looks at windows of the editors in --apps. For every other window it throws the title
away at once and counts only "seconds elsewhere". Nothing is written to disk unless you pass --save.
Add --show-titles only to debug; it prints the raw VS Code title.

    python tools/window_probe.py --simulate        # demo with a fake window, works on any computer
"""
import os, re, sys, time, json, argparse

SUFFIXES = [' - Visual Studio Code - Insiders', ' - Visual Studio Code', ' - Cursor', ' - VSCodium', ' - Windsurf']
DEFAULT_APPS = ['code.exe', 'code - insiders.exe', 'cursor.exe', 'vscodium.exe', 'windsurf.exe']
DIRTY = ('\u25cf ', '\u2022 ', '* ')            # VS Code puts a dot before the name while a file is unsaved
SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', '.pytest_cache', '.pytest_tmp'}


def parse_title(title):
    """VS Code title = [dot]<file> - <folder> - Visual Studio Code. Returns dict or None if not an editor title.
    file is None when no file is open (title is just the folder)."""
    t = title or ''
    for suf in SUFFIXES:
        if t.endswith(suf):
            t = t[:-len(suf)]
            break
    else:
        return None
    dirty = False
    for d in DIRTY:
        if t.startswith(d):
            dirty, t = True, t[len(d):]
            break
    t = re.sub(r'\s*\[(Extension Development Host|Administrator)\]\s*$', '', t)
    if ' - ' in t:
        f, root = t.rsplit(' - ', 1)
    elif re.search(r'\.\w{1,8}$', t) and not t.endswith(' (Workspace)'):
        f, root = t, None            # a file with no folder open
    else:
        f, root = None, t            # folder only, no file open
    if root:
        root = re.sub(r' \(Workspace\)$', '', root)
    if f and re.match(r'^(Welcome|Settings|Extension|Untitled-\d+|Release Notes|Keyboard Shortcuts)', f):
        f = None
    return {'file': f, 'root': root, 'dirty': dirty}


class Resolver:
    """Title gives only a file NAME. Find which file inside the watched folders it is. If two files share the
    name and the workspace name does not settle it, it is 'ambiguous' and no path is guessed."""

    def __init__(self, roots):
        self.roots = [os.path.abspath(r) for r in roots]
        self.idx, self.built = {}, 0.0

    def build(self, now):
        idx = {}
        for r in self.roots:
            for dp, dn, fn in os.walk(r):
                dn[:] = [d for d in dn if d not in SKIP_DIRS and not d.startswith('.')]
                for f in fn:
                    idx.setdefault(f.lower(), []).append(os.path.relpath(os.path.join(dp, f), r).replace('\\', '/') if len(self.roots) == 1
                                                         else os.path.join(dp, f))
        self.idx, self.built = idx, now

    def resolve(self, name, root_name, now):
        if not self.built or (name.lower() not in self.idx and now - self.built > 10):
            self.build(now)
        c = self.idx.get(name.lower(), [])
        if root_name and len(c) > 1 and len(self.roots) == 1 and os.path.basename(self.roots[0]).lower() != root_name.lower():
            return None, 'outside'      # editor is showing a different project than the watched one
        if len(c) == 1:
            return c[0], 'ok'
        return None, 'ambiguous' if c else 'unmatched'


class Probe:
    def __init__(self, roots, apps=None, idle_limit=120.0, max_step=5.0):
        self.res = Resolver(roots)
        self.apps = set(a.lower() for a in (apps or DEFAULT_APPS))
        self.idle_limit, self.max_step = idle_limit, max_step
        self.last_t = None
        self.active, self.dirty, self.idle, self.elsewhere, self.editor_no_file = {}, {}, 0.0, 0.0, 0.0
        self.switches, self.dirty_starts, self.unmatched = 0, 0, {}
        self.cur, self.cur_dirty = None, False
        self.parsed_any = self.saw_editor = self.saw_idle = False
        self.events = []

    def tick(self, now, sample, show_titles=False):
        dt = 0.0 if self.last_t is None else min(self.max_step, max(0.0, now - self.last_t))
        self.last_t = now
        exe, title, idle = (sample or ('', '', 0.0))
        if exe.lower() not in self.apps:
            self.elsewhere += dt
            self.cur = None
            return
        self.saw_editor = True
        if show_titles:
            print('   title:', title)
        p = parse_title(title)
        if p is None:
            self.elsewhere += dt
            return
        self.parsed_any = True
        if idle >= self.idle_limit:
            self.idle += dt
            self.saw_idle = True
            return
        if not p['file']:
            self.editor_no_file += dt
            self.cur = None
            return
        path, why = self.res.resolve(p['file'], p['root'], now)
        if path is None:
            self.unmatched[why] = self.unmatched.get(why, 0) + dt
            return
        if path != self.cur:
            self.switches += 1
            self.events.append({'type': 'focus', 't': now, 'path': path})
            self.cur, self.cur_dirty = path, False
            print(f'  now looking at: {path}')
        if p['dirty'] and not self.cur_dirty:
            self.dirty_starts += 1
            self.events.append({'type': 'typing', 't': now, 'path': path})
            print(f'  unsaved typing started in: {path}')
        if self.cur_dirty and not p['dirty']:
            self.events.append({'type': 'saved', 't': now, 'path': path})
            print(f'  saved: {path}')
        self.cur_dirty = p['dirty']
        self.active[path] = self.active.get(path, 0.0) + dt
        if p['dirty']:
            self.dirty[path] = self.dirty.get(path, 0.0) + dt

    def report(self):
        L = ['', 'TIME PER FILE (seconds you were actually looking at it, not idle):']
        for p, s in sorted(self.active.items(), key=lambda x: -x[1]):
            L.append(f'  {s:6.0f}s  {p}   (unsaved for {self.dirty.get(p, 0):.0f}s)')
        if not self.active:
            L.append('  (none)')
        L += ['', f'  in VS Code but no file open : {self.editor_no_file:.0f}s',
              f'  idle (no keys or mouse)     : {self.idle:.0f}s',
              f'  in other apps (not recorded): {self.elsewhere:.0f}s',
              f'  file switches               : {self.switches}',
              f'  unsaved-typing starts       : {self.dirty_starts}',
              f'  could not match to a file   : { {k: round(v) for k, v in self.unmatched.items()} or 0 }']
        ok = lambda b: 'PASS' if b else 'FAIL'
        L += ['', 'CHECKLIST (send me this):',
              f'  [{ok(self.saw_editor)}] saw VS Code as the front window',
              f'  [{ok(self.parsed_any)}] understood the window title',
              f'  [{ok(self.switches >= 2)}] followed you between at least 2 files',
              f'  [{ok(self.dirty_starts >= 1)}] noticed unsaved typing (the dot in the title)',
              f'  [{ok(self.saw_idle)}] noticed you were idle',
              f'  [{ok(not self.unmatched)}] every file matched to a file in --root']
        return '\n'.join(L)


# ───────────────────────── real Windows source ─────────────────────────
def windows_source():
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
        h = k32.OpenProcess(0x1000, False, pid.value)      # PROCESS_QUERY_LIMITED_INFORMATION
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


def simulated(root_name):
    """A fake 90 s session for demos/tests: look at two files, type without saving, save, go idle, leave, return."""
    S = lambda title, idle=0.0, exe='code.exe': (exe, title, idle)
    V = ' - Visual Studio Code'
    script = ([S(f'a.py - {root_name}{V}')] * 10 + [S(f'b.py - {root_name}{V}')] * 10 +
              [S(f'\u25cf b.py - {root_name}{V}')] * 10 + [S(f'b.py - {root_name}{V}')] * 10 +
              [S(f'b.py - {root_name}{V}', idle=200)] * 10 + [S('Inbox - Mail', exe='outlook.exe')] * 10 +
              [S(f'a.py - {root_name}{V}')] * 10)
    return script


class FrontWatch:
    """The simplest test: just report which program and window is in front, and for how long.
    No project folder needed. Prints on your screen only; nothing is stored."""

    def __init__(self, idle_limit=120.0, max_step=5.0, hide_titles=False, out=print):
        self.idle_limit, self.max_step, self.hide, self.out = idle_limit, max_step, hide_titles, out
        self.last_t, self.last_key = None, None
        self.secs, self.changes, self.away = {}, 0, 0.0
        self.editor_titles = 0

    def tick(self, now, sample, clock=''):
        dt = 0.0 if self.last_t is None else min(self.max_step, max(0.0, now - self.last_t))
        self.last_t = now
        exe, title, idle = sample or ('(nothing in front)', '', 0.0)
        away = idle >= self.idle_limit
        if away:
            self.away += dt
        else:
            self.secs[exe] = self.secs.get(exe, 0.0) + dt
        key = (exe, title, away)
        if key != self.last_key:
            self.last_key, self.changes = key, self.changes + 1
            shown = '' if self.hide else (' | ' + title if title else '')
            self.out(f"  {clock} {exe}{shown}{'   (you were away: no keys or mouse)' if away else ''}")
        if exe in DEFAULT_APPS and parse_title(title):
            self.editor_titles += 1

    def report(self):
        L = ['', 'TIME IN FRONT, per program:']
        for e, sec in sorted(self.secs.items(), key=lambda x: -x[1]):
            L.append(f'  {sec:6.0f}s  {e}')
        L += [f'  {self.away:6.0f}s  (away from keyboard)', '', f'  window changes seen: {self.changes}',
              f'  VS Code titles understood: {self.editor_titles}']
        return '\n'.join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Test whether the front window tells Symbiote what you are coding.')
    ap.add_argument('--root', action='append', help='a watched folder (repeat for more)')
    ap.add_argument('--seconds', type=int, default=120)
    ap.add_argument('--apps', default=','.join(DEFAULT_APPS), help='editor programs to look at, comma separated')
    ap.add_argument('--idle-limit', type=float, default=120.0, help='seconds without keys/mouse that count as away')
    ap.add_argument('--show-titles', action='store_true')
    ap.add_argument('--save', help='write focus/typing/saved events here (jsonl)')
    ap.add_argument('--simulate', action='store_true')
    ap.add_argument('--front', action='store_true', help='just show what is in front of you (default when no --root)')
    ap.add_argument('--hide-titles', action='store_true', help='in --front mode, show program names only')
    a = ap.parse_args(argv)
    if a.seconds == 120 and not a.root and not a.simulate and not any(x.startswith('--seconds') for x in (argv or sys.argv[1:])):
        a.seconds = 60

    if a.simulate:
        import tempfile
        d = tempfile.mkdtemp()
        root = os.path.join(d, 'demo')
        os.makedirs(root)
        for n in ('a.py', 'b.py'):
            open(os.path.join(root, n), 'w').close()
        a.root = [root]
        script, t = simulated('demo'), 0.0
        probe = Probe(a.root, a.apps.split(','), idle_limit=60)
        for s in script:
            probe.tick(t, s)
            t += 1.0
    else:
        if os.name != 'nt':
            print('This probe reads Windows windows. Run it on your Windows laptop, or use --simulate to see the demo.')
            return 2
        src = windows_source()
        if a.front or not a.root:
            fw = FrontWatch(a.idle_limit, hide_titles=a.hide_titles)
            print(f'Showing what is in front of you for {a.seconds}s. Switch between your apps and VS Code files. (Ctrl+C to stop)')
            end = time.time() + a.seconds
            try:
                while time.time() < end:
                    now = time.time()
                    fw.tick(now, src(), time.strftime('%H:%M:%S', time.localtime(now)))
                    time.sleep(1.0)
            except KeyboardInterrupt:
                print('\nstopped early')
            print(fw.report())
            return 0
        probe = Probe(a.root, a.apps.split(','), a.idle_limit)
        print(f'Watching the front window for {a.seconds}s. Use VS Code normally (see the steps at the top of this file).')
        end = time.time() + a.seconds
        try:
            while time.time() < end:
                probe.tick(time.time(), src(), a.show_titles)
                time.sleep(1.0)
        except KeyboardInterrupt:
            print('\nstopped early')
    print(probe.report())
    if a.save:
        with open(a.save, 'w', encoding='utf-8') as f:
            for e in probe.events:
                f.write(json.dumps(e) + '\n')
        print(f'\nsaved {len(probe.events)} events to {a.save}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
