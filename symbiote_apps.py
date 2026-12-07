"""SH3 part 2: the list of programs the setup page offers (R-14). Standard library only; nothing is executed.

Two sources, merged into one list of {exe, name, installed, seen_secs}:
  1. INSTALLED (Windows only): the Start Menu shortcuts (all users and this user) and the "App Paths" entries in
     the registry. A shortcut gives a friendly name and the program it starts; App Paths gives program names.
  2. SEEN: the programs the front-window sampler has actually seen in front (front.jsonl), with the seconds each
     had the front, so the programs you really use come first.
Browsers are left out on purpose: they are one group that leans neither way (R-14.4), and the browser extension
supplies the real clue (R-15).

Honest limits: a program that is started through another program (some chat apps, Microsoft Store apps) may show
under a different name than the one running; those show up in the SEEN part once you have used them.
"""
import os, sys, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN_MAX_BYTES = 6 * 1024 * 1024       # only the newest part of front.jsonl is read
SEEN_CAP_SECS = 120.0                  # one line never earns more than this many seconds (the sampler may have been off)
SKIP_WORDS = ('uninstall', 'unins0', 'uninst')       # clearly not something you work in


def browsers():
    d = os.path.join(HERE, 'learning')
    if d not in sys.path:
        sys.path.insert(0, d)
    import symbiote_clues
    return set(symbiote_clues.BROWSERS)


def friendly(exe):
    """A readable name from a program name when nothing better is known: 'photoshop.exe' -> 'Photoshop'."""
    stem = exe[:-4] if exe.lower().endswith('.exe') else exe
    return stem.replace('_', ' ').replace('-', ' ').strip().title() or exe


def start_menu_dirs(env=None):
    env = env if env is not None else os.environ
    out = []
    for key in ('ProgramData', 'APPDATA'):
        base = env.get(key)
        if base:
            out.append(os.path.join(base, 'Microsoft', 'Windows', 'Start Menu', 'Programs'))
    return out


def scan_shortcuts(dirs, parse_target, limit=5000):
    """{exe: name} from .lnk shortcuts under `dirs`. `parse_target(path)` returns the program a shortcut starts."""
    found, seen_files = {}, 0
    for top in dirs:
        for root, _dirs, files in os.walk(top):
            for fn in files:
                if not fn.lower().endswith('.lnk'):
                    continue
                seen_files += 1
                if seen_files > limit:
                    return found
                name = fn[:-4].strip()
                if any(w in name.lower() for w in SKIP_WORDS):
                    continue
                try:
                    tgt = parse_target(os.path.join(root, fn))
                except Exception:
                    tgt = None
                if not tgt or not tgt.lower().endswith('.exe'):
                    continue
                exe = os.path.basename(tgt.replace('\\', '/')).lower()
                if any(w in exe for w in SKIP_WORDS):
                    continue
                found.setdefault(exe, name)
    return found


def scan_app_paths():
    """{exe: name} from the registry's App Paths keys (Windows only; empty elsewhere or on any failure)."""
    try:
        import winreg
    except ImportError:
        return {}
    found = {}
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths') as k:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(k, i)
                    except OSError:
                        break
                    i += 1
                    if sub.lower().endswith('.exe') and not any(w in sub.lower() for w in SKIP_WORDS):
                        found.setdefault(sub.lower(), friendly(sub))
        except OSError:
            continue
    return found


def seen_from_front(path, now=None):
    """{exe: seconds in front} from front.jsonl. Each line's program is credited with the time until the next line
    (at most SEEN_CAP_SECS); lines marked away earn nothing. Only the newest part of the file is read."""
    try:
        size = os.path.getsize(path)
        with open(path, 'rb') as f:
            if size > SEEN_MAX_BYTES:
                f.seek(size - SEEN_MAX_BYTES)
                f.readline()                       # drop the cut first line
            raw = f.read().decode('utf-8', 'replace')
    except OSError:
        return {}
    rows = []
    for line in raw.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get('type') == 'front' and isinstance(r.get('t'), (int, float)):
            rows.append(r)
    rows.sort(key=lambda r: r['t'])
    secs = {}
    for a, b in zip(rows, rows[1:]):
        exe = str(a.get('exe') or '').strip().lower()
        if not exe.endswith('.exe') or a.get('away'):
            continue
        secs[exe] = secs.get(exe, 0.0) + min(max(b['t'] - a['t'], 0.0), SEEN_CAP_SECS)
    return secs


def merge(installed, seen, skip=None):
    """One list: programs you have used first (most seconds first), then the rest A to Z. Names in `skip` are dropped."""
    skip = {s.lower() for s in (skip or ())}
    out = []
    for exe in set(installed) | set(seen):
        if exe in skip:
            continue
        out.append({'exe': exe, 'name': installed.get(exe) or friendly(exe), 'installed': exe in installed,
                    'seen_secs': round(seen.get(exe, 0.0), 1)})
    out.sort(key=lambda a: (-a['seen_secs'], a['name'].lower()))
    return out


def program_list(front_path, parse_target, on_windows=None, env=None):
    """What the setup page shows. Returns {'apps': [...], 'counts': {...}, 'notes': [plain-words notes]}."""
    on_windows = (os.name == 'nt') if on_windows is None else on_windows
    notes, installed = [], {}
    if on_windows:
        installed = scan_shortcuts(start_menu_dirs(env), parse_target)
        for exe, name in scan_app_paths().items():
            installed.setdefault(exe, name)
        if not installed:
            notes.append('Symbiote could not read the list of installed programs on this computer, so only programs it '
                         'has seen running are shown. Tell the developer so it can be fixed.')
    else:
        notes.append('The list of installed programs only works on Windows. Only programs Symbiote has seen running '
                     'are shown here.')
    seen = seen_from_front(front_path)
    if not seen:
        notes.append('Symbiote has not seen any program running yet. Use your computer for a while, then come back; '
                     'the programs you use most will be at the top.')
    apps = merge(installed, seen, skip=browsers())
    notes.append('Web browsers (Chrome, Edge, Firefox and so on) are not listed. They are handled separately.')
    return {'apps': apps, 'counts': {'installed': sum(1 for a in apps if a['installed']),
                                     'seen': sum(1 for a in apps if a['seen_secs'] > 0), 'total': len(apps)},
            'notes': notes}
