#!/usr/bin/env python3
"""windows_tests: one script that runs every Windows-window test for Symbiote and prints ONE JSON document.

    python tools/windows_tests.py                       all offline checks (+ real Windows API checks when on Windows)
    python tools/windows_tests.py --out results.json    also write the JSON to a file
    python tools/windows_tests.py --live 60             on Windows: also watch your real front window for 60 s
    python tools/windows_tests.py --live 120 --root C:\\path\\to\\project
                                                  live test that matches VS Code files to a project folder
    python tools/windows_tests.py --pytest              also run the repo's pytest suite (needs pytest installed)
    python tools/windows_tests.py --pretty              indent the JSON

Only the JSON goes to stdout. Progress lines go to stderr. Exit code: 0 all passed (skips are fine), 1 any failure.
Privacy: live mode never records window titles of other apps; for editor windows it records file paths only
when you pass --root (that is the point of that test). Standard library only.
"""
import os, sys, io, json, time, shutil, argparse, platform, tempfile, traceback, subprocess, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import window_probe as wp

V = ' - Visual Studio Code'
RESULTS = []


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def check(group, name, fn):
    """Run one check. fn returns True, or (True/False, detail), or the string 'skip: reason'."""
    t0 = time.time()
    status, detail = 'pass', ''
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = fn()
        if isinstance(r, str) and r.startswith('skip'):
            status, detail = 'skip', r[4:].lstrip(': ')
        else:
            ok, detail = r if isinstance(r, tuple) else (bool(r), '')
            status = 'pass' if ok else 'fail'
    except Exception as e:
        status, detail = 'fail', f'{type(e).__name__}: {e}'
        traceback.print_exc(file=sys.stderr)
    RESULTS.append({'group': group, 'name': name, 'status': status, 'detail': str(detail),
                    'seconds': round(time.time() - t0, 3)})
    log(f'  [{status.upper():4}] {group} :: {name}' + (f'  ({detail})' if detail and status != 'pass' else ''))


def eq(got, want):
    return (got == want, '' if got == want else f'got {got!r}, wanted {want!r}')


# ───────────────────────── 1. title parsing ─────────────────────────
def t_parse():
    cases = [
        ('plain file',            f'a.py - proj{V}',                         {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('unsaved dot',           f'\u25cf a.py - proj{V}',                  {'file': 'a.py', 'root': 'proj', 'dirty': True}),
        ('unsaved bullet',        f'\u2022 a.py - proj{V}',                  {'file': 'a.py', 'root': 'proj', 'dirty': True}),
        ('unsaved star',          f'* a.py - proj{V}',                       {'file': 'a.py', 'root': 'proj', 'dirty': True}),
        ('insiders',              'a.py - proj - Visual Studio Code - Insiders', {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('cursor',                'a.py - proj - Cursor',                    {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('vscodium',              'a.py - proj - VSCodium',                  {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('windsurf',              'a.py - proj - Windsurf',                  {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('folder only',           f'proj{V}',                                {'file': None, 'root': 'proj', 'dirty': False}),
        ('file, no folder',       f'notes.txt{V}',                           {'file': 'notes.txt', 'root': None, 'dirty': False}),
        ('workspace suffix',      f'a.py - proj (Workspace){V}',             {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('workspace only',        f'proj (Workspace){V}',                    {'file': None, 'root': 'proj', 'dirty': False}),
        ('dev host tag',          f'a.py - proj [Extension Development Host]{V}', {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('admin tag',             f'a.py - proj [Administrator]{V}',         {'file': 'a.py', 'root': 'proj', 'dirty': False}),
        ('welcome tab',           f'Welcome - proj{V}',                      {'file': None, 'root': 'proj', 'dirty': False}),
        ('settings tab',          f'Settings - proj{V}',                     {'file': None, 'root': 'proj', 'dirty': False}),
        ('untitled tab',          f'Untitled-1 - proj{V}',                   {'file': None, 'root': 'proj', 'dirty': False}),
        ('dashes in file name',   f'my - file.py - proj{V}',                 {'file': 'my - file.py', 'root': 'proj', 'dirty': False}),
    ]
    for label, title, want in cases:
        check('parse_title', label, lambda title=title, want=want: eq(wp.parse_title(title), want))
    for label, title in [('not an editor', 'Inbox - Mail'), ('empty', ''), ('None', None),
                         ('browser', 'GitHub - Google Chrome')]:
        check('parse_title', f'rejects: {label}', lambda title=title: eq(wp.parse_title(title), None))


# ───────────────────────── 2. file resolver ─────────────────────────
def t_resolver():
    d = tempfile.mkdtemp(prefix='symwin_')
    try:
        root = os.path.join(d, 'proj')
        for rel in ('a.py', 'sub/b.py', 'sub/dup.py', 'other/dup.py', 'node_modules/skip.py', '.git/hidden.py'):
            p = os.path.join(root, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w').close()
        r = wp.Resolver([root])
        now = time.time()
        check('resolver', 'unique name resolves', lambda: eq(r.resolve('a.py', 'proj', now), ('a.py', 'ok')))
        check('resolver', 'nested file gives forward-slash path', lambda: eq(r.resolve('b.py', 'proj', now), ('sub/b.py', 'ok')))
        check('resolver', 'case-insensitive match', lambda: eq(r.resolve('A.PY', 'proj', now), ('a.py', 'ok')))
        check('resolver', 'same name twice = ambiguous, no guess', lambda: eq(r.resolve('dup.py', 'proj', now), (None, 'ambiguous')))
        check('resolver', 'unknown file = unmatched', lambda: eq(r.resolve('nope.py', 'proj', now), (None, 'unmatched')))
        check('resolver', 'different project open = outside', lambda: eq(r.resolve('dup.py', 'elsewhere', now), (None, 'outside')))
        check('resolver', 'node_modules skipped', lambda: eq(r.resolve('skip.py', 'proj', now)[1], 'unmatched'))
        check('resolver', '.git skipped', lambda: eq(r.resolve('hidden.py', 'proj', now)[1], 'unmatched'))
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ───────────────────────── 3. probe on a simulated session ─────────────────────────
def t_probe_sim():
    d = tempfile.mkdtemp(prefix='symwin_')
    try:
        root = os.path.join(d, 'demo')
        os.makedirs(root)
        for n in ('a.py', 'b.py'):
            open(os.path.join(root, n), 'w').close()
        p = wp.Probe([root], idle_limit=60)
        t = 0.0
        for s in wp.simulated('demo'):
            p.tick(t, s)
            t += 1.0
        check('probe_sim', 'saw editor in front', lambda: p.saw_editor)
        check('probe_sim', 'understood titles', lambda: p.parsed_any)
        check('probe_sim', 'followed 3 focus changes (a, b, a)', lambda: eq(p.switches, 3))
        check('probe_sim', 'noticed one unsaved-typing start', lambda: eq(p.dirty_starts, 1))
        check('probe_sim', 'noticed idle', lambda: p.saw_idle)
        check('probe_sim', 'no unmatched files', lambda: eq(p.unmatched, {}))
        check('probe_sim', 'b.py time = 30s, 10s unsaved',
              lambda: (round(p.active.get('b.py', 0)) == 30 and round(p.dirty.get('b.py', 0)) == 10,
                       f"active={p.active.get('b.py')}, dirty={p.dirty.get('b.py')}"))
        check('probe_sim', 'a.py time = 19s', lambda: eq(round(p.active.get('a.py', 0)), 19))
        check('probe_sim', 'idle time = 10s', lambda: eq(round(p.idle), 10))
        check('probe_sim', 'other-app time = 10s', lambda: eq(round(p.elsewhere), 10))
        check('probe_sim', 'events in order: focus,focus,typing,saved,focus',
              lambda: eq([e['type'] for e in p.events], ['focus', 'focus', 'typing', 'saved', 'focus']))
        check('probe_sim', 'report prints PASS checklist',
              lambda: ('FAIL' not in p.report(), p.report().split('CHECKLIST')[-1].strip()[:300]))

        # a long gap between samples must be capped (computer asleep, probe paused)
        q = wp.Probe([root], max_step=5.0)
        q.tick(0.0, ('code.exe', f'a.py - demo{V}', 0.0))
        q.tick(1000.0, ('code.exe', f'a.py - demo{V}', 0.0))
        check('probe_sim', 'gap between samples capped at max_step', lambda: eq(round(q.active.get('a.py', 0)), 5))

        # titles of non-editor apps must never be stored
        z = wp.Probe([root])
        z.tick(0.0, ('chrome.exe', 'My secret bank page', 0.0))
        z.tick(1.0, ('chrome.exe', 'My secret bank page', 0.0))
        check('probe_sim', 'other apps counted as seconds only',
              lambda: (z.elsewhere == 1.0 and 'secret' not in json.dumps([z.active, z.unmatched, z.events]), ''))
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ───────────────────────── 4. "what is in front" watcher ─────────────────────────
def t_front_sim():
    lines = []
    fw = wp.FrontWatch(idle_limit=60, out=lines.append)
    seq = ([('code.exe', f'a.py - demo{V}', 0.0)] * 5 + [('chrome.exe', 'Some page', 0.0)] * 5 +
           [('code.exe', f'b.py - demo{V}', 0.0)] * 5 + [('code.exe', f'b.py - demo{V}', 200.0)] * 5)
    for i, s in enumerate(seq):
        fw.tick(float(i), s, f'00:00:{i:02d}')
    check('front_watch', 'counts 4 window changes', lambda: eq(fw.changes, 4))
    check('front_watch', 'time per program (code 9s, chrome 5s)',
          lambda: (round(fw.secs.get('code.exe', 0)) == 9 and round(fw.secs.get('chrome.exe', 0)) == 5, str(fw.secs)))
    check('front_watch', 'away time = 5s', lambda: eq(round(fw.away), 5))
    check('front_watch', 'understood 15 VS Code titles', lambda: eq(fw.editor_titles, 15))
    check('front_watch', 'prints one line per change', lambda: eq(len(lines), 4))
    check('front_watch', 'away line is labelled', lambda: ('away' in lines[-1], lines[-1]))
    hidden = []
    hw = wp.FrontWatch(hide_titles=True, out=hidden.append)
    hw.tick(0.0, ('chrome.exe', 'PRIVATE TITLE', 0.0), '00:00:00')
    check('front_watch', '--hide-titles shows program only', lambda: ('PRIVATE' not in hidden[0], hidden[0]))
    nf = wp.FrontWatch()
    nf.tick(0.0, None)
    check('front_watch', 'no foreground window handled', lambda: eq(nf.last_key[0], '(nothing in front)'))


# ───────────────────────── 5. CLI ─────────────────────────
def t_cli():
    def run_sim():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = wp.main(['--simulate'])
        return rc, buf.getvalue()
    check('cli', '--simulate exits 0 and prints checklist',
          lambda: (lambda r: (r[0] == 0 and 'CHECKLIST' in r[1] and 'FAIL' not in r[1], f'rc={r[0]}'))(run_sim()))

    def run_save():
        d = tempfile.mkdtemp(prefix='symwin_')
        try:
            out = os.path.join(d, 'ev.jsonl')
            with contextlib.redirect_stdout(io.StringIO()):
                wp.main(['--simulate', '--save', out])
            rows = [json.loads(l) for l in open(out, encoding='utf-8')]
            return len(rows) == 5 and all('type' in r and 'path' in r for r in rows), f'{len(rows)} rows'
        finally:
            shutil.rmtree(d, ignore_errors=True)
    check('cli', '--save writes valid jsonl events', run_save)

    if os.name != 'nt':
        check('cli', 'non-Windows run is refused politely',
              lambda: (lambda r: (r == 2, f'rc={r}'))(wp.main([])))


# ───────────────────────── 6. real Windows API ─────────────────────────
def t_windows_api():
    if os.name != 'nt':
        for n in ('window_probe loads the Windows API', 'foreground sample has the right shape',
                  'idle seconds is a sane number', 'foreground program name is lower-case .exe',
                  'two samples in a row do not crash'):
            check('windows_api', n, lambda: 'skip: not running on Windows')
        return
    box = {}

    def load():
        box['src'] = wp.windows_source()
        return callable(box['src'])
    check('windows_api', 'window_probe loads the Windows API', load)
    if 'src' not in box:
        return

    def shape():
        box['s'] = box['src']()
        s = box['s']
        return (s is None or (len(s) == 3 and isinstance(s[0], str) and isinstance(s[1], str)
                              and isinstance(s[2], float))), f'type={type(s).__name__}'
    check('windows_api', 'foreground sample has the right shape', shape)
    check('windows_api', 'idle seconds is a sane number',
          lambda: (box.get('s') is None or 0 <= box['s'][2] < 60 * 60 * 24 * 49, str(box.get('s') and box['s'][2])))
    check('windows_api', 'foreground program name is lower-case .exe',
          lambda: (box.get('s') is None or box['s'][0] == '' or
                   (box['s'][0] == box['s'][0].lower() and box['s'][0].endswith('.exe')), str(box.get('s') and box['s'][0])))
    check('windows_api', 'two samples in a row do not crash', lambda: (box['src'](), box['src']())[0] is not None or True)


# ───────────────────────── 7. live test (optional) ─────────────────────────
LIVE = {}


def t_live(seconds, roots, show_titles):
    if not seconds:
        return
    if os.name != 'nt':
        check('live', f'{seconds}s live watch', lambda: 'skip: live mode needs Windows')
        return
    src = wp.windows_source()
    log(f'  live: watching the front window for {seconds}s. Switch apps and VS Code files now...')
    end = time.time() + seconds
    if roots:
        probe = wp.Probe(roots)
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                while time.time() < end:
                    probe.tick(time.time(), src(), show_titles)
                    time.sleep(1.0)
            except KeyboardInterrupt:
                pass
        LIVE.update(mode='probe', seconds=seconds, roots=roots,
                    seconds_per_file={k: round(v, 1) for k, v in probe.active.items()},
                    unsaved_seconds={k: round(v, 1) for k, v in probe.dirty.items()},
                    editor_no_file_s=round(probe.editor_no_file, 1), idle_s=round(probe.idle, 1),
                    elsewhere_s=round(probe.elsewhere, 1), file_switches=probe.switches,
                    unsaved_typing_starts=probe.dirty_starts,
                    unmatched={k: round(v, 1) for k, v in probe.unmatched.items()},
                    events=probe.events)
        pairs = [('saw VS Code as the front window', probe.saw_editor), ('understood the window title', probe.parsed_any),
                 ('followed you between at least 2 files', probe.switches >= 2),
                 ('noticed unsaved typing (dot in title)', probe.dirty_starts >= 1),
                 ('noticed you were idle', probe.saw_idle), ('every file matched to a file in --root', not probe.unmatched)]
    else:
        fw = wp.FrontWatch(hide_titles=True, out=lambda *_: None)
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                while time.time() < end:
                    now = time.time()
                    fw.tick(now, src(), '')
                    time.sleep(1.0)
            except KeyboardInterrupt:
                pass
        LIVE.update(mode='front', seconds=seconds, seconds_per_program={k: round(v, 1) for k, v in fw.secs.items()},
                    away_s=round(fw.away, 1), window_changes=fw.changes, vscode_titles_understood=fw.editor_titles)
        pairs = [('saw at least 2 window changes', fw.changes >= 2), ('saw some program in front', bool(fw.secs)),
                 ('understood a VS Code title (open VS Code during the test)', fw.editor_titles > 0)]
    for label, ok in pairs:
        check('live', label, lambda ok=ok: ok)


# ───────────────────────── 8. repo pytest suite (optional) ─────────────────────────
def t_pytest():
    try:
        import pytest  # noqa: F401
    except ImportError:
        check('pytest', 'repo test suite', lambda: 'skip: pytest is not installed (pip install pytest)')
        return
    log('  running repo pytest suite...')
    rep = os.path.join(tempfile.mkdtemp(prefix='symwin_'), 'report.xml')
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '--junitxml', rep, '-p', 'no:cacheprovider'],
                       cwd=os.path.dirname(HERE), capture_output=True, text=True)
    try:
        import xml.etree.ElementTree as ET
        root = ET.parse(rep).getroot()
        for tc in root.iter('testcase'):
            kids = {c.tag for c in tc}
            st = 'fail' if kids & {'failure', 'error'} else 'skip' if 'skipped' in kids else 'pass'
            msg = ''
            for c in tc:
                if c.tag in ('failure', 'error', 'skipped'):
                    msg = (c.get('message') or '')[:300]
            RESULTS.append({'group': 'pytest', 'name': f"{tc.get('classname', '')}::{tc.get('name', '')}",
                            'status': st, 'detail': msg, 'seconds': round(float(tc.get('time', 0)), 3)})
        log(f'  pytest finished (exit code {p.returncode})')
    except Exception as e:
        check('pytest', 'repo test suite', lambda: (False, f'could not read pytest report: {e}; {p.stdout[-300:]}'))
    finally:
        shutil.rmtree(os.path.dirname(rep), ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Run all Symbiote Windows-window tests and print one JSON document.')
    ap.add_argument('--out', help='also write the JSON to this file')
    ap.add_argument('--live', type=int, default=0, metavar='SECONDS', help='(Windows) also watch your real front window')
    ap.add_argument('--root', action='append', help='(with --live) project folder to match VS Code files against')
    ap.add_argument('--show-titles', action='store_true', help='(with --live --root) print raw editor titles to stderr')
    ap.add_argument('--pytest', action='store_true', help='also run the repo pytest suite and include its results')
    ap.add_argument('--pretty', action='store_true', help='indent the JSON')
    a = ap.parse_args(argv)

    started = time.time()
    log('Symbiote Windows tests')
    with contextlib.redirect_stdout(sys.stderr):      # anything the probe prints must not pollute the JSON on stdout
        for fn in (t_parse, t_resolver, t_probe_sim, t_front_sim, t_cli, t_windows_api):
            fn()
        t_live(a.live, a.root, a.show_titles)
        if a.pytest:
            t_pytest()

    counts = {k: sum(1 for r in RESULTS if r['status'] == k) for k in ('pass', 'fail', 'skip')}
    groups = {}
    for r in RESULTS:
        g = groups.setdefault(r['group'], {'pass': 0, 'fail': 0, 'skip': 0})
        g[r['status']] += 1
    doc = {
        'tool': 'symbiote windows_tests',
        'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'duration_seconds': round(time.time() - started, 2),
        'environment': {'os': platform.platform(), 'os_name': os.name, 'is_windows': os.name == 'nt',
                        'python': platform.python_version(), 'machine': platform.machine()},
        'summary': {'total': len(RESULTS), **counts, 'ok': counts['fail'] == 0, 'by_group': groups},
        'failures': [r for r in RESULTS if r['status'] == 'fail'],
        'results': RESULTS,
    }
    if LIVE:
        doc['live'] = LIVE
    text = json.dumps(doc, indent=2 if a.pretty else None, ensure_ascii=False)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(json.dumps(doc, indent=2, ensure_ascii=False))
        log(f'wrote {a.out}')
    print(text)
    log(f"done: {counts['pass']} passed, {counts['fail']} failed, {counts['skip']} skipped")
    return 0 if counts['fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
