#!/usr/bin/env python3
"""Symbiote daemon (milestone 1: S1 + W1 + P0 + D0 + L1). Standard library only.

    python symbiote_watch.py            start in the background, open the viewer
    python symbiote_watch.py serve      run in the foreground (what the background start runs)
    python symbiote_watch.py today      print today's open loops
    python symbiote_watch.py status | stop | places | discover
    python symbiote_watch.py <folder>   add a folder as a place and open the viewer

Everything it learns is kept in ~/.symbiote (or $SYMBIOTE_HOME). It never writes inside a
watched folder, never moves or deletes anything.
"""
import os, sys, re, json, time, math, hashlib, threading, secrets, subprocess, fnmatch
import http.server, socketserver, urllib.parse, datetime, traceback, webbrowser, urllib.request
import symbiote_paths
import symbiote_procs
import symbiote_window
import symbiote_export
import symbiote_supervisor
import symbiote_browser
import symbiote_front
import symbiote_apps
import symbiote_icons
import symbiote_input
import symbiote_device

VERSION = '0.3.0-milestone1'
HERE = os.path.dirname(os.path.abspath(__file__))
VIEWER = os.path.join(HERE, 'web', 'symbiote-brain.html')
SETUP_PAGE = os.path.join(HERE, 'web', 'symbiote-setup.html')
AGREEMENT_PAGE = os.path.join(HERE, 'web', 'symbiote-agreement.html')
HABITS_PAGE = os.path.join(HERE, 'web', 'symbiote-habits.html')
SETUP_FILE = os.path.join(symbiote_paths.data_dir(), 'setup.json')       # same place the mascot reads it (SH8)
THREE = os.path.join(HERE, 'web', 'vendor', 'three.min.js')


def checkin_code():
    """The check-in code lives in learning/. Loaded when first needed, so the watcher still starts without it."""
    d = os.path.join(HERE, 'learning')
    if d not in sys.path:
        sys.path.insert(0, d)
    import symbiote_checkin
    return symbiote_checkin


def home_dir():
    return os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')


# ───────────────────────────── clock ─────────────────────────────
class Clock:
    """One source of "now". Tests move `offset` forward; nothing else calls time.time() for memory."""
    offset = 0.0

    @staticmethod
    def now():
        return time.time() + Clock.offset


# ───────────────────────────── settings ─────────────────────────────
DEFAULTS = {
    # heat (design 8.2)
    'heat_decay_tau_days': 14, 'heat_open': 0.6, 'heat_search_top': [0.5, 0.3, 0.2], 'heat_search_other': 0.05,
    'heat_create_factor': 0.5, 'batch_cap': 1.2, 'batch_exponent': 0.9, 'batch_numerator': 2,
    'score_k': 3, 'scored_score': 0.12, 'hot_score': 0.5,
    # links (8.3)
    'strengthen_rate': 0.1, 'link_decay_tau_days': 30, 'written_link_start': 0.6, 'folder_link_weight': 0.5,
    'archive_below': 0.12, 'revive_above': 0.2, 'co_change_min': 2, 'co_change_max': 12, 'co_change_weight': 0.25,
    'seen_weight': 0.2, 'open_sequence_weight': 0.3,
    # watcher (5.4)
    'debounce_seconds': 2, 'poll_seconds': 1.0, 'stable_checks': 2, 'batch_max_wait_seconds': 15,
    'sync_burst_files': 50, 'max_nodes_per_place': 60000,
    'ignore_patterns': ['.*', '_symbiote', 'node_modules', '__pycache__', '$RECYCLE.BIN', 'desktop.ini',
                        'Thumbs.db', 'System Volume Information'],
    'partial_patterns': ['*.crdownload', '*.part', '*.partial', '*.download', '*.tmp', '~$*'],
    # readers (profile decides who may read)
    'readable_extensions': ['.md', '.markdown', '.txt'], 'max_read_kb': 2048,
    # search (names + inside notes). Extra formats are read for search only, never for links or loops.
    'search_extra_extensions': ['.docx'], 'search_cache_max_mb': 24, 'search_recent_days': 7, 'search_results': 8,
    # loops (8.7)
    'use_notifications': True, 'reconcile_seconds': 600, 'notify_selftest_seconds': 6,
    'watch_opens': True, 'opens_poll_seconds': 2, 'opens_min_gap_seconds': 20,
    'loop_markers': ['TODO', 'FIXME', 'XXX', 'ask', 'to check', 'check', '???'], 'loops_shown': 20,
    # downloads (8.11)
    'stale_days': 90, 'big_file_mb': 500, 'partial_old_hours': 24, 'installer_old_days': 30,
    'installer_extensions': ['.exe', '.msi', '.pkg', '.dmg', '.apk'], 'archive_twin_extensions': ['.zip'],
    'hash_max_gb': 4, 'report_refresh_seconds': 30,
    'kind_map': {
        'images': ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg', '.heic', '.tif', '.tiff', '.raw'],
        'video': ['.mp4', '.mkv', '.mov', '.avi', '.wmv', '.webm', '.m4v'],
        'audio': ['.mp3', '.wav', '.flac', '.m4a', '.ogg', '.aac'],
        'documents': ['.pdf', '.doc', '.docx', '.odt', '.rtf', '.txt', '.epub'],
        'spreadsheets': ['.xls', '.xlsx', '.csv', '.ods'],
        'slides': ['.ppt', '.pptx', '.odp', '.key'],
        'archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.tgz', '.bz2', '.iso'],
        'installers': ['.exe', '.msi', '.pkg', '.dmg', '.apk'],
        'code': ['.py', '.js', '.ts', '.html', '.css', '.json', '.java', '.c', '.cpp', '.h', '.cs', '.ino', '.sh'],
        'notes': ['.md', '.markdown'],
    },
    # viewer (everything the page needs to draw comes from here, never from the page)
    'new_file_red_minutes': 10, 'new_blend_seconds': 3, 'delay_base_ms': 120, 'delay_cold_ms': 1100,
    'max_dots_drawn': 3000, 'max_links_drawn': 7000, 'max_bolts': 600, 'force_layout_max_nodes': 700, 'star_layout_max_nodes': 6000, 'hub_split_children': 120,
    'idle_sparks': False, 'feed_max_lines': 60,
    'palette': {'void': '#02040c', 'ice': '#7fd8ff', 'text': '#e3eeff', 'text2': '#8fa8cf', 'heat': '#a65cff',
                'new': '#ff4d5e', 'written': '#3373ff', 'together': '#1ae6cc', 'seen': '#ffb833',
                'needs': '#ffc85a', 'unscored': '#2f4278'},
    # discovery
    'discovery_depth': 3, 'discovery_seconds': 5, 'port': 8765,
    # mascot (design 5.13). The mascot is its own process and reads these from this same file.
    # data flow (DC2): front window sampler, one off switch per group
    'front_enabled': True, 'front_poll_seconds': 1.0, 'front_heartbeat_seconds': 30, 'front_idle_seconds': 120,
    'input_enabled': True, 'input_keys_enabled': True, 'input_mouse_enabled': True,
    'input_move_poll_seconds': 0.1,
    # the daily loop: measure, learn, guess (learning/symbiote_cycle.py)
    'cycle_enabled': True,
    'device_enabled': True, 'device_poll_seconds': 5.0, 'device_sound_enabled': True,
    'programs_enabled': True, 'programs_poll_seconds': 3.0,     # which programs open and close (SH12)
    'mascot_enabled': True, 'mascot_fps': 5, 'mascot_poll_seconds': 30,
    'mascot_always_on_top': True, 'mascot_hello_on_start': True,
}

_cfg_cache = {'mt': None, 'cfg': None, 'path': None}
_cfg_lock = threading.Lock()


def config_path():
    return os.path.join(home_dir(), 'config.json')


def CFG():
    """Settings, re-read when config.json changes, so editing a number needs no restart."""
    p = config_path()
    with _cfg_lock:
        try:
            mt = os.stat(p).st_mtime_ns
        except OSError:
            mt = None
        if _cfg_cache['cfg'] is not None and _cfg_cache['mt'] == mt and _cfg_cache['path'] == p:
            return _cfg_cache['cfg']
        cfg = json.loads(json.dumps(DEFAULTS))
        if mt is not None:
            try:
                with open(p, encoding='utf-8') as f:
                    user = json.load(f)
                for k, v in user.items():
                    if k in cfg and isinstance(cfg[k], dict) and isinstance(v, dict):
                        cfg[k].update(v)
                    elif k in cfg:
                        cfg[k] = v
            except (OSError, ValueError):
                pass
        else:
            try:
                os.makedirs(home_dir(), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f:
                    json.dump(DEFAULTS, f, indent=2)
                mt = os.stat(p).st_mtime_ns
            except OSError:
                pass
        _cfg_cache.update(mt=mt, cfg=cfg, path=p)
        return cfg


# ───────────────────────────── small helpers ─────────────────────────────
def nid(rel):
    return 'root' if rel == '' else hashlib.sha1(rel.encode('utf-8', 'surrogatepass')).hexdigest()[:12]


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def human(n):
    n = float(n)
    for u in ('B', 'KB', 'MB', 'GB', 'TB'):
        if n < 1024 or u == 'TB':
            return ('%d %s' % (n, u)) if u == 'B' else ('%.1f %s' % (n, u))
        n /= 1024


def ext_of(name):
    return os.path.splitext(name)[1].lower()


def match_any(name, patterns):
    low = name.lower()
    return any(fnmatch.fnmatch(low, p.lower()) for p in patterns)


def kind_of(ext, cfg):
    for k, exts in cfg['kind_map'].items():
        if ext in exts:
            return k
    return 'other'


# ───────────────────────────── guarded file access ─────────────────────────────
AUDIT = []  # (purpose, relpath) for every time the program opens a file in a watched place


def docx_text(full):
    """Plain text of a .docx (a zip of XML), standard library only. Raises OSError-like errors as OSError."""
    import zipfile
    try:
        with zipfile.ZipFile(full) as z:
            info = z.getinfo('word/document.xml')
            if info.file_size > 40 * 1024 * 1024:
                return None
            xml = z.read(info).decode('utf-8', errors='ignore')
    except (zipfile.BadZipFile, KeyError, RuntimeError, ValueError) as e:
        raise OSError(str(e))
    xml = re.sub(r'</w:p>|<w:br\s*/?>|<w:tab\s*/?>', ' ', xml)
    xml = re.sub(r'<[^>]+>', '', xml)
    return re.sub(r'\s+', ' ', xml.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&apos;', "'")).strip()


def read_text(place_path, rel, profile, cfg=None, search=False):
    """The only function that reads a watched file's text. Returns None when not allowed.
    search=True also allows the extra formats in search_extra_extensions (.docx), for search only."""
    cfg = cfg or CFG()
    name = os.path.basename(rel)
    e = ext_of(name)
    extra = search and e in cfg.get('search_extra_extensions', [])
    if profile == 'downloads' or (e not in cfg['readable_extensions'] and not extra):
        return None
    full = os.path.join(place_path, *rel.split('/'))
    try:
        if os.path.getsize(full) > cfg['max_read_kb'] * 1024 * (8 if extra else 1):
            return None
        AUDIT.append(('read', rel))
        if extra:
            return docx_text(full) if e == '.docx' else None
        with open(full, encoding='utf-8', errors='ignore') as f:
            return f.read()
    except OSError:
        return None


def launch_path(full):
    """Open a file with the computer's default program. Tests replace this."""
    if sys.platform.startswith('win'):
        os.startfile(full)
    elif sys.platform == 'darwin':
        subprocess.Popen(['open', full])
    else:
        subprocess.Popen(['xdg-open', full], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def hash_file(full, rel, limit=None, cfg=None):
    """The only other reader: raw bytes, for finding exact duplicates."""
    AUDIT.append(('hash', rel))
    h = hashlib.sha1()
    with open(full, 'rb') as f:
        if limit:
            h.update(f.read(limit))
        else:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
    return h.hexdigest()


# ───────────────────────────── scanning ─────────────────────────────
def scan_tree(root, cfg, tick=None, cap=None, info=None):
    """Metadata only. Returns (files, dirs, partials): rel -> (size, mtime); no file is opened."""
    files, dirs, partials = {}, set(), {}
    stack = [('', root)]
    count = 0
    ign = cfg['ignore_patterns']
    part = cfg['partial_patterns']
    while stack:
        rel, d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            if rel == '':
                raise
            continue
        with it:
            for e in it:
                name = e.name
                is_partial = match_any(name, part)
                if match_any(name, ign) and not is_partial:
                    continue
                r = name if rel == '' else rel + '/' + name
                try:
                    if e.is_dir(follow_symlinks=False):
                        dirs.add(r)
                        stack.append((r, e.path))
                    elif e.is_file(follow_symlinks=False):
                        st = e.stat(follow_symlinks=False)
                        (partials if is_partial else files)[r] = (st.st_size, st.st_mtime)
                except OSError:
                    continue
                count += 1
                if tick and count % 250 == 0:
                    tick(count)
                if cap and count > cap:
                    if info is not None:
                        info['truncated'] = True
                    return files, dirs, partials
    return files, dirs, partials


def git_head(root):
    try:
        g = os.path.join(root, '.git')
        if not os.path.isdir(g):
            return None
        AUDIT.append(('git', '.git/HEAD'))
        with open(os.path.join(g, 'HEAD'), encoding='utf-8') as f:
            h = f.read().strip()
        if h.startswith('ref:'):
            ref = os.path.join(g, *h[4:].strip().split('/'))
            with open(ref, encoding='utf-8') as f:
                return f.read().strip()
        return h
    except OSError:
        return None


# ───────────────────────────── loops (8.7, plain rules, no model) ─────────────────────────────
CHK = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+\[( |x|X)\]\s+(.*)$')
DUE = re.compile(r'(?:📅|🗓️?)\s*(\d{4}-\d{2}-\d{2})|[\[(]due::\s*(\d{4}-\d{2}-\d{2})[\])]')
CLEAN = re.compile(r'(?:[🛫⏳➕✅📅🗓]️?\s*\d{4}-\d{2}-\d{2})|(?:[⏫🔼🔽]️?)|(?:[\[(]\w+::[^\])]*[\])])')
WIKI = re.compile(r'\[\[([^\]]+)\]\]')


def parse_links(txt):
    return sorted({re.split(r'[|#]', m)[0].split('/')[-1].strip() for m in WIKI.findall(txt)} - {''})


def parse_loops(txt, cfg=None):
    cfg = cfg or CFG()
    markers = cfg['loop_markers']
    out, fence, in_fm = [], False, False
    for n, raw in enumerate(txt.splitlines(), 1):
        line = raw.rstrip()
        if n == 1 and line.strip() == '---':
            in_fm = True
            continue
        if in_fm:
            if line.strip() in ('---', '...'):
                in_fm = False
            continue
        if line.strip().startswith('```') or line.strip().startswith('~~~'):
            fence = not fence
            continue
        if fence or not line.strip():
            continue
        m = CHK.match(line)
        if m:
            if m.group(1) != ' ':
                continue  # done: counted as closed, not a loop
            body = m.group(2)
            d = DUE.search(body)
            due = (d.group(1) or d.group(2)) if d else None
            pri = 'high' if '⏫' in body else 'medium' if '🔼' in body else 'low' if '🔽' in body else None
            text = re.sub(r'\s+', ' ', CLEAN.sub('', body)).strip()
            if text:
                out.append({'line': n, 'text': text, 'kind': 'task', 'due': due, 'pri': pri})
            continue
        s = re.sub(r'^[\s>*+\-]+', '', line).strip()
        if not s:
            continue
        kind = None
        if '???' in markers and '???' in s:
            kind = 'question'
        elif re.match(r'^(TODO|FIXME|XXX)\b', s) and any(k in markers for k in ('TODO', 'FIXME', 'XXX')):
            kind, s = 'todo', re.sub(r'^(TODO|FIXME|XXX)\b[:\s-]*', '', s)
        elif 'ask' in markers and re.match(r'(?i)^ask\s+\w+', s):
            kind = 'question'
        elif 'to check' in markers and re.match(r'(?i)^to check\b', s):
            kind = 'todo'
        elif 'check' in markers and re.match(r'(?i)^check\s+\S', s):
            kind = 'todo'
        if kind and s:
            out.append({'line': n, 'text': re.sub(r'\s+', ' ', s)[:200], 'kind': kind, 'due': None, 'pri': None})
    return out


def loop_key(text, due):
    norm = re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()
    return hashlib.sha1((norm + '|' + (due or '')).encode()).hexdigest()[:12]


# ───────────────────────────── memory: state folded from the event log ─────────────────────────────
def batch_weight(n, cfg):
    return min(cfg['batch_cap'], cfg['batch_numerator'] / (max(1, n) ** cfg['batch_exponent']))


def heat_now(n, t, cfg):
    return n['h'] * math.exp(-max(0.0, t - n['ht']) / (cfg['heat_decay_tau_days'] * 86400))


def score_of(h, cfg):
    return 1 - math.exp(-h / cfg['score_k'])


def bump(n, x, t, cfg, act=False):
    d = math.exp(-max(0.0, t - n['ht']) / (cfg['heat_decay_tau_days'] * 86400))
    n['h'] = n['h'] * d + x
    n['ha'] = n['ha'] * d + (x if act else 0.0)
    n['ht'] = max(t, n['ht'])


def edge_key(a, b, kind):
    a, b = (a, b) if a <= b else (b, a)
    return a + '\t' + b + '\t' + kind


def edge_w(e, t, cfg):
    return e['w'] * math.exp(-max(0.0, t - e['t']) / (cfg['link_decay_tau_days'] * 86400))


def hebb(e, x, t, cfg):
    w = edge_w(e, t, cfg)
    e['w'] = w + x * (1 - w)
    e['t'] = t
    if e['w'] > cfg['revive_above']:
        e['on'] = True


def new_node(rel, kind, size, mt, cfg):
    name = rel.rsplit('/', 1)[-1] if rel else ''
    e = ext_of(name) if kind == 'f' else ''
    return {'k': kind, 'name': name, 'size': size, 'mt': mt, 'ext': e, 'g': kind_of(e, cfg) if kind == 'f' else 'folder',
            'par': rel.rsplit('/', 1)[0] if '/' in rel else '', 'c': None, 'idx': True,
            'h': 0.0, 'ha': 0.0, 'ht': mt or 0.0, 'ed': 0, 'se': 0, 'op': 0, 'links': [], 'loops': [], 'lu': mt or 0.0}


class Mem:
    def __init__(self):
        self.nodes = {}
        self.edges = {}
        self.prefs = {}
        self.prev_open = None
        self.loop_actions = {}
        self.last_event_id = 0
        self.last_batch = 0
        self.baseline = False

    def to_json(self):
        return {'nodes': self.nodes, 'edges': self.edges, 'prefs': self.prefs, 'prev_open': self.prev_open,
                'loop_actions': self.loop_actions, 'last_event_id': self.last_event_id, 'last_batch': self.last_batch,
                'baseline': self.baseline}

    @staticmethod
    def from_json(d):
        m = Mem()
        for k in ('nodes', 'edges', 'prefs', 'prev_open', 'loop_actions', 'last_event_id', 'last_batch', 'baseline'):
            if k in d:
                setattr(m, k, d[k])
        return m

    def purge_edges(self, rel):
        for k in [k for k in self.edges if rel in k.split('\t')[:2]]:
            del self.edges[k]

    def apply(self, ev, cfg):
        """Deterministic: uses only the event's own time, so replaying the log rebuilds the same memory."""
        ty, t = ev['type'], ev.get('t', 0)
        rel = ev.get('path')
        n = self.nodes.get(rel) if rel is not None else None
        bw = batch_weight(ev.get('bn', 1), cfg)
        if ty in ('create', 'modify'):
            kind = ev.get('k', 'f')
            if n is None:
                n = self.nodes[rel] = new_node(rel, kind, ev.get('size', 0), ev.get('mt', t), cfg)
                if ev.get('base'):
                    n['c'] = None
                elif kind == 'f':
                    n['c'] = t
                    n['idx'] = False
                    bump(n, cfg['heat_create_factor'] * bw, t, cfg)
            else:
                n['size'], n['mt'] = ev.get('size', n['size']), ev.get('mt', n['mt'])
                if kind == 'f' and not ev.get('base'):
                    n['ed'] += 1
                    bump(n, bw, t, cfg)
        elif ty == 'delete':
            if n is not None:
                del self.nodes[rel]
                self.purge_edges(rel)
        elif ty == 'rename':
            old = ev['from']
            if old in self.nodes:
                n = self.nodes.pop(old)
                n.update(name=rel.rsplit('/', 1)[-1], ext=ext_of(rel) if n['k'] == 'f' else '', par=rel.rsplit('/', 1)[0] if '/' in rel else '')
                n['g'] = kind_of(n['ext'], cfg) if n['k'] == 'f' else 'folder'
                n['mt'] = ev.get('mt', n['mt'])
                self.nodes[rel] = n
                for k in list(self.edges):
                    a, b, kd = k.split('\t')
                    if old in (a, b):
                        e = self.edges.pop(k)
                        self.edges[edge_key(rel if a == old else a, rel if b == old else b, kd)] = e
                if self.prev_open == old:
                    self.prev_open = rel
        elif ty == 'index':
            if n is not None:
                n['links'], n['loops'], n['idx'] = ev.get('links', []), ev.get('loops', []), True
                n['lu'] = ev.get('mt', t)
        elif ty == 'co':
            paths = [p for p in ev.get('paths', []) if p in self.nodes]
            made = 0
            for i in range(len(paths)):
                for j in range(i + 1, len(paths)):
                    k = edge_key(paths[i], paths[j], 'co')
                    if k in self.edges:
                        hebb(self.edges[k], cfg['strengthen_rate'], t, cfg)
                    elif made < 15:
                        self.edges[k] = {'w': cfg['co_change_weight'], 't': t, 'on': True}
                        made += 1
        elif ty == 'open':
            if n is not None:
                n['op'] += 1
                bump(n, cfg['heat_open'], t, cfg, act=True)
                pv = self.prev_open
                if pv and pv != rel and pv in self.nodes:
                    k = edge_key(pv, rel, 'seen')
                    if k in self.edges:
                        hebb(self.edges[k], cfg['strengthen_rate'], t, cfg)
                    else:
                        self.edges[k] = {'w': cfg['open_sequence_weight'], 't': t, 'on': True}
                self.prev_open = rel
        elif ty == 'search':
            res = [p for p in ev.get('results', []) if p in self.nodes]
            top = cfg['heat_search_top']
            for i, p in enumerate(res):
                m = self.nodes[p]
                m['se'] += 1
                bump(m, top[i] if i < len(top) else cfg['heat_search_other'], t, cfg, act=True)
            for i in range(len(res)):
                for j in range(i + 1, len(res)):
                    k = edge_key(res[i], res[j], 'seen')
                    if k in self.edges:
                        hebb(self.edges[k], cfg['strengthen_rate'], t, cfg)
            made, top5 = 0, res[:5]
            for i in range(len(top5)):
                for j in range(i + 1, len(top5)):
                    k = edge_key(top5[i], top5[j], 'seen')
                    if k not in self.edges and made < 4:
                        self.edges[k] = {'w': cfg['seen_weight'], 't': t, 'on': True}
                        made += 1
            for w in ev.get('terms', []):
                o = self.prefs.get(w) or {'v': 0.0, 't': t}
                o['v'] = o['v'] * math.exp(-max(0, t - o['t']) / (cfg['heat_decay_tau_days'] * 2 * 86400)) + 1
                o['t'] = t
                self.prefs[w] = o
        elif ty == 'forget':
            for m in self.nodes.values():
                m['h'] = max(0.0, m['h'] - m['ha'])
                m['ha'], m['op'], m['se'] = 0.0, 0, 0
            for k in [k for k in self.edges if k.endswith('\tseen')]:
                del self.edges[k]
            self.prefs, self.prev_open = {}, None
        elif ty == 'loop_action':
            self.loop_actions[ev['key']] = {'status': ev['action'], 'until': ev.get('until')}
        elif ty == 'scan_done':
            self.baseline = True
        if 'id' in ev:
            self.last_event_id = max(self.last_event_id, ev['id'])
        if 'batch' in ev:
            self.last_batch = max(self.last_batch, ev['batch'])


# ───────────────────────────── Downloads analysis (8.11) ─────────────────────────────
COPY_RX = re.compile(r'^(?P<base>.+?)(?:\s*\(\d+\)|\s*-\s*Copy(?:\s*\(\d+\))?|\s+Copy(?:\s*\(\d+\))?)(?P<ext>\.[^.]+)?$', re.I)


def analyze_downloads(root, files, dirs, partials, cfg, now, hash_cache=None):
    """names, sizes and dates only. The one exception: raw bytes of files, hashed to find exact duplicates."""
    hash_cache = hash_cache if hash_cache is not None else {}
    total = sum(s for s, _ in files.values())
    pub = os.path.basename

    by_kind = {}
    for r, (s, mt) in files.items():
        k = kind_of(ext_of(r), cfg)
        o = by_kind.setdefault(k, {'kind': k, 'files': 0, 'bytes': 0})
        o['files'] += 1
        o['bytes'] += s
    buckets = [('under 7 days', 7), ('under 30 days', 30), ('under 90 days', 90), ('older', None)]
    by_age = [{'bucket': b, 'files': 0, 'bytes': 0} for b, _ in buckets]
    for r, (s, mt) in files.items():
        age = (now - mt) / 86400
        for i, (_, lim) in enumerate(buckets):
            if lim is None or age < lim:
                by_age[i]['files'] += 1
                by_age[i]['bytes'] += s
                break

    # exact duplicates: size -> first 64 KB -> full hash
    hashed = 0
    by_size = {}
    for r, (s, mt) in files.items():
        if s > 0 and s <= cfg['hash_max_gb'] * 1024 ** 3:
            by_size.setdefault(s, []).append(r)
    dup_groups = []
    for s, rels in by_size.items():
        if len(rels) < 2:
            continue
        h64 = {}
        for r in rels:
            key = (r, s, files[r][1], 64)
            if key not in hash_cache:
                hash_cache[key] = hash_file(os.path.join(root, *r.split('/')), r, 65536, cfg)
                hashed += 1
            h64.setdefault(hash_cache[key], []).append(r)
        for grp in h64.values():
            if len(grp) < 2:
                continue
            full = {}
            for r in grp:
                key = (r, s, files[r][1], 0)
                if key not in hash_cache:
                    hash_cache[key] = hash_file(os.path.join(root, *r.split('/')), r, None, cfg)
                    hashed += 1
                full.setdefault(hash_cache[key], []).append(r)
            for g2 in full.values():
                if len(g2) > 1:
                    dup_groups.append((s, g2))

    def keeper(g):
        return sorted(g, key=lambda r: (bool(COPY_RX.match(os.path.basename(r))), files[r][1], len(r), r))[0]

    dup_files, dup_out = set(), []
    for s, g in sorted(dup_groups, key=lambda x: -x[0] * (len(x[1]) - 1)):
        k = keeper(g)
        extra = [r for r in g if r != k]
        dup_files.update(extra)
        dup_out.append({'size': s, 'count': len(g), 'keep': os.path.basename(k), 'copies': [os.path.basename(r) for r in extra[:6]],
                        'wasted': s * len(extra), 'paths': extra})
    wasted = sum(d['wasted'] for d in dup_out)

    # copy-pattern names (name evidence only)
    copies = []
    low = {r.lower(): r for r in files}
    for r, (s, mt) in files.items():
        if r in dup_files:
            continue
        m = COPY_RX.match(os.path.basename(r))
        if not m:
            continue
        parent = r.rsplit('/', 1)[0] + '/' if '/' in r else ''
        orig = low.get((parent + m.group('base') + (m.group('ext') or '')).lower())
        if orig and orig != r:
            copies.append(r)

    old_part = [r for r, (s, mt) in partials.items() if now - mt > cfg['partial_old_hours'] * 3600]
    inst = [r for r, (s, mt) in files.items() if ext_of(r) in cfg['installer_extensions']
            and (now - mt) / 86400 > cfg['installer_old_days']]
    twins = []
    dlow = {d.lower(): d for d in dirs}
    for r, (s, mt) in files.items():
        if ext_of(r) in cfg['archive_twin_extensions']:
            stem = r[: -len(ext_of(r))]
            if stem.lower() in dlow:
                folder = dlow[stem.lower()]
                nfiles = sum(1 for x in files if x.startswith(folder + '/'))
                twins.append({'archive': r, 'folder': folder, 'bytes': s, 'folder_files': nfiles})
    big = sorted(files.items(), key=lambda kv: -kv[1][0])[:20]
    run, biggest = 0, []
    for r, (s, mt) in big:
        run += s
        biggest.append({'name': pub(r), 'size': s, 'cum_share': round(run / total, 4) if total else 0})
    stale = [(r, v) for r, v in files.items() if (now - v[1]) / 86400 > cfg['stale_days']]
    stale_top = sorted(stale, key=lambda kv: -kv[1][0])[:20]

    # proposals: each file counted once (priority order), sizes summed by code
    used, props = set(), []

    def prop(pid, title, why, rels, note=None):
        rels = [r for r in rels if r not in used]
        if not rels:
            return
        used.update(rels)
        sz = sum((files.get(r) or partials.get(r))[0] for r in rels)
        props.append({'id': pid, 'title': title, 'why': why, 'count': len(rels), 'bytes': sz, 'status': 'pending',
                      'examples': [os.path.basename(r) for r in rels][:5], 'note': note})

    prop('partials', 'Remove leftover partial downloads', 'Partial or temp files older than %d hours' % cfg['partial_old_hours'], old_part)
    prop('dups', 'Remove exact duplicate copies', 'Identical bytes; one copy of each is kept', sorted(dup_files))
    prop('twins', 'Remove zip files that sit beside their extracted folder', 'Matched by name only; the zip was not opened', [t['archive'] for t in twins])
    prop('installers', 'Remove old installers', 'Installers older than %d days' % cfg['installer_old_days'], inst)
    prop('copies', 'Review files named like copies', 'Name pattern only; content was not compared', copies, note='name evidence only')

    return {
        'generated': now,
        'overview': {'files': len(files), 'bytes': total, 'folders': len(dirs), 'by_kind': sorted(by_kind.values(), key=lambda o: -o['bytes']), 'by_age': by_age},
        'duplicates': {'groups': len(dup_out), 'copies': sum(len(d['paths']) for d in dup_out), 'wasted': wasted,
                       'top': [{k: v for k, v in d.items() if k != 'paths'} for d in dup_out[:10]]},
        'copy_pattern': {'count': len(copies), 'bytes': sum(files[r][0] for r in copies)},
        'leftovers': {'count': len(old_part), 'bytes': sum(partials[r][0] for r in old_part), 'names': [os.path.basename(r) for r in old_part[:10]]},
        'installers': {'count': len(inst), 'bytes': sum(files[r][0] for r in inst), 'names': [os.path.basename(r) for r in sorted(inst, key=lambda r: -files[r][0])[:10]]},
        'twins': twins[:20],
        'biggest': biggest,
        'big_file_mb': cfg['big_file_mb'],
        'stale': {'days': cfg['stale_days'], 'count': len(stale), 'bytes': sum(v[0] for _, v in stale),
                  'top': [{'name': pub(r), 'size': v[0]} for r, v in stale_top]},
        'proposals': props,
        'reclaimable': sum(p['bytes'] for p in props),
        'method': {'content_interpreted': False, 'hashed_for_duplicates': hashed,
                   'note': 'Names, sizes and dates only. Raw bytes of files were hashed to find exact duplicates.'},
    }


def report_markdown(name, r):
    o = r['overview']
    L = ['# Downloads report: %s' % name, '', '%d files, %s in %d folders.' % (o['files'], human(o['bytes']), o['folders']), '', '## By kind']
    L += ['- %s: %d files, %s' % (k['kind'], k['files'], human(k['bytes'])) for k in o['by_kind']]
    L += ['', '## By age'] + ['- %s: %d files, %s' % (a['bucket'], a['files'], human(a['bytes'])) for a in o['by_age']]
    d = r['duplicates']
    L += ['', '## Duplicates', '%d groups, %d extra copies, %s wasted.' % (d['groups'], d['copies'], human(d['wasted']))]
    L += ['', '## Proposals (none executed)'] + ['- %s: %d files, %s' % (p['title'], p['count'], human(p['bytes'])) for p in r['proposals']]
    L += ['', 'Reclaimable: %s' % human(r['reclaimable']), '', '_%s_' % r['method']['note']]
    return '\n'.join(L) + '\n'


# ───────────────────────────── discovery ─────────────────────────────
EXCLUDE_DIRS = {'appdata', 'windows', 'program files', 'program files (x86)', 'programdata', '$recycle.bin',
                'system volume information', 'node_modules', 'library', 'site-packages', 'venv', '.venv', '__pycache__',
                'proc', 'sys', 'dev', 'snap', 'onedrivetemp', 'anaconda3', 'miniconda3', 'go', 'cache', '.cache'}
STANDARD = ['Downloads', 'Documents', 'Desktop', 'Pictures', 'Videos', 'Music']


def is_excluded(path):
    parts = [p.lower() for p in re.split(r'[\\/]+', path) if p]
    return any(p in EXCLUDE_DIRS for p in parts)


def discover(registry, cfg):
    home = os.path.expanduser('~')
    seen, out = set(), []

    def add(path, name, reason, kind, profile):
        rp = os.path.realpath(path)
        if rp in seen or registry.is_skipped(rp) or registry.has_path(rp):
            return
        seen.add(rp)
        out.append({'path': rp, 'name': name, 'reason': reason, 'kind': kind, 'profile': profile})

    for s in STANDARD:
        p = os.path.join(home, s)
        if os.path.isdir(p):
            if s == 'Downloads':
                add(p, s, 'Your Downloads folder. Names, sizes and dates only; file contents are never read.', 'standard', 'downloads')
            elif s in ('Documents', 'Desktop'):
                add(p, s, 'Your %s folder. Text and Markdown notes only.' % s, 'standard', 'generic')
            else:
                add(p, s, 'Your %s folder. Names, sizes and dates only.' % s, 'standard', 'generic')
    deadline = time.time() + cfg['discovery_seconds']
    stack = [(home, 0)]
    while stack and time.time() < deadline:
        d, depth = stack.pop()
        try:
            names = os.listdir(d)
        except OSError:
            continue
        if '.obsidian' in names and d != home:
            add(d, os.path.basename(d), 'Obsidian vault (it has a .obsidian folder).', 'obsidian', 'generic')
            continue
        if '.git' in names and d != home:
            add(d, os.path.basename(d), 'Git repository (it has a .git folder).', 'git', 'generic')
            continue
        if depth >= cfg['discovery_depth']:
            continue
        for nm in names:
            if nm.startswith('.') or nm.lower() in EXCLUDE_DIRS:
                continue
            p = os.path.join(d, nm)
            if os.path.isdir(p) and not os.path.islink(p):
                stack.append((p, depth + 1))
    dropin = HERE
    if not (os.path.isdir(os.path.join(os.path.dirname(HERE), 'tests')) and os.path.isdir(os.path.join(HERE, 'web', 'vendor'))):
        add(dropin, os.path.basename(dropin), 'Symbiote is inside this folder, so it is suggested as the place.', 'dropin', propose_profile(dropin))
    cwd = os.getcwd()
    if os.path.realpath(cwd) not in (os.path.realpath(home), os.path.realpath(HERE), os.path.sep) and not is_excluded(cwd):
        add(cwd, os.path.basename(cwd), 'You started Symbiote from this folder.', 'cwd', propose_profile(cwd))
    return out


def propose_profile(path):
    base = os.path.basename(os.path.normpath(path)).lower()
    return 'downloads' if base == 'downloads' else 'generic'


# ───────────────────────────── registry ─────────────────────────────
class Registry:
    def __init__(self):
        self.path = os.path.join(home_dir(), 'registry.json')
        self.lock = threading.RLock()
        self.data = {'places': {}, 'skipped': []}
        try:
            with open(self.path, encoding='utf-8') as f:
                self.data.update(json.load(f))
        except (OSError, ValueError):
            pass

    def save(self):
        atomic_write(self.path, json.dumps(self.data, indent=1))

    def is_skipped(self, p):
        return p in self.data['skipped']

    def has_path(self, p):
        return any(os.path.realpath(v['path']) == p for v in self.data['places'].values())

    def skip(self, p):
        with self.lock:
            p = os.path.realpath(p)
            if p not in self.data['skipped']:
                self.data['skipped'].append(p)
                self.save()

    def add(self, path, profile=None):
        with self.lock:
            rp = os.path.realpath(path)
            pid = hashlib.sha1(rp.encode()).hexdigest()[:10]
            if rp in self.data['skipped']:
                self.data['skipped'].remove(rp)
            self.data['places'].setdefault(pid, {'id': pid, 'path': rp, 'name': os.path.basename(rp) or rp,
                                                  'profile': profile or propose_profile(rp), 'status': 'active', 'added': Clock.now()})
            self.save()
            return self.data['places'][pid]


# ───────────────────────────── a place at runtime ─────────────────────────────
class Place:
    def __init__(self, meta):
        self.meta = meta
        self.id, self.path, self.name, self.profile = meta['id'], meta['path'], meta['name'], meta['profile']
        self.dir = os.path.join(home_dir(), 'places', self.id)
        os.makedirs(self.dir, exist_ok=True)
        self.lock = threading.RLock()
        self.mem = Mem()
        self.next_id = 1
        self.status = {'phase': 'starting', 'done': 0, 'total': 0, 'message': 'Starting'}
        self.subs, self.ring, self.seq = [], [], 0
        self.pending, self.buf, self.last_add, self.first_add = {}, {}, 0.0, 0.0
        self.last_scan = ({}, set(), {})
        self.report, self.report_at, self.report_dirty = None, 0.0, True
        self.hash_cache, self.tiers = {}, {}
        self.txt_cache = {}   # rel -> (mtime, size, text): what is inside notes, for search only, never saved to disk
        self.index_q = []
        self.stop = threading.Event()
        self.thread = None
        self.wake, self.notifier, self.settle_until = threading.Event(), None, 0.0
        self.detect = {'mode': 'polling', 'reason': 'not started yet'}
        self.last_snapshot = 0.0
        self.head = None
        self.recent_bursts = []
        self.logf = None

    # ── log + memory
    def log_path(self):
        return os.path.join(self.dir, 'events.jsonl')

    def append(self, evs):
        """Log first, then memory (WT-5)."""
        cfg = CFG()
        with self.lock:
            if self.logf is None:
                self.logf = open(self.log_path(), 'a', encoding='utf-8')
            lines = []
            for ev in evs:
                ev['id'] = self.next_id
                self.next_id += 1
                ev.setdefault('t', Clock.now())
                lines.append(json.dumps(ev, ensure_ascii=False))
            self.logf.write('\n'.join(lines) + '\n')
            self.logf.flush()
            for ev in evs:
                self.mem.apply(ev, cfg)

    def snapshot(self, force=False):
        if not force and time.time() - self.last_snapshot < 2:
            return
        with self.lock:
            atomic_write(os.path.join(self.dir, 'state.json'), json.dumps(self.mem.to_json(), ensure_ascii=False))
            self.last_snapshot = time.time()

    def load(self):
        cfg = CFG()
        try:
            with open(os.path.join(self.dir, 'state.json'), encoding='utf-8') as f:
                self.mem = Mem.from_json(json.load(f))
        except (OSError, ValueError):
            self.mem = Mem()
        maxid, replayed = 0, 0
        try:
            with open(self.log_path(), encoding='utf-8') as f:
                for line in f:
                    try:
                        ev = json.loads(line)
                    except ValueError:
                        continue  # a half-written last line
                    maxid = max(maxid, ev.get('id', 0))
                    if ev.get('id', 0) > self.mem.last_event_id:
                        self.mem.apply(ev, cfg)
                        replayed += 1
        except OSError:
            pass
        self.next_id = max(maxid, self.mem.last_event_id) + 1
        return replayed

    # ── stream
    def emit(self, typ, payload):
        with self.lock:
            self.seq += 1
            msg = {'seq': self.seq, 'type': typ, 'data': payload}
            self.ring.append(msg)
            del self.ring[:-2000]
            for q in list(self.subs):
                q.append(msg)
        return msg

    def feed(self, kind, head, detail=None, why=None):
        return {'id': secrets.token_hex(4), 't': Clock.now(), 'kind': kind, 'head': head, 'detail': detail, 'why': why}

    def set_status(self, phase, message, done=0, total=0):
        self.status = {'phase': phase, 'done': done, 'total': total, 'message': message, 'detect': dict(self.detect)}
        self.emit('status', self.status)

    # ── display helpers
    def disp(self, rel):
        n = self.mem.nodes.get(rel)
        return n['name'] if n else os.path.basename(rel)

    def node_view(self, rel, t, skip=0.0):
        cfg = CFG()
        n = self.mem.nodes[rel]
        h = heat_now(n, t + skip, cfg)
        d = {'id': nid(rel), 'n': n['name'] or self.name,
             'k': 'r' if rel == '' else n['k'], 'g': n['g'], 'sz': n['size'], 'mt': n['mt'], 'c': n['c'], 'i': 1 if n['idx'] else 0,
             's': round(score_of(h, cfg), 4), 'h': round(h, 4), 'op': n['op'], 'se': n['se'], 'ed': n['ed'],
             'par': nid(n['par']) if rel != '' else None}
        d['p'] = rel
        return d

    def edges_view(self, t, skip=0.0):
        cfg = CFG()
        tt = t + skip
        out, names = [], {}
        for rel, n in self.mem.nodes.items():
            if n['k'] == 'f' and n['ext'] in ('.md', '.markdown'):
                names.setdefault(n['name'][: -len(n['ext'])].lower(), rel)
        for rel, n in self.mem.nodes.items():
            if not n['links']:
                continue
            seen = set()
            w = cfg['written_link_start'] * math.exp(-max(0.0, tt - n['lu']) / (cfg['link_decay_tau_days'] * 86400))
            for stem in n['links']:
                tgt = names.get(stem.lower())
                if tgt is None or tgt == rel or tgt in seen:
                    continue
                seen.add(tgt)
                out.append({'a': nid(rel), 'b': nid(tgt), 't': 'wiki', 'w': round(w, 4), 'on': 1 if w >= cfg['archive_below'] else 0})
        for k, e in self.mem.edges.items():
            a, b, kd = k.split('\t')
            if a not in self.mem.nodes or b not in self.mem.nodes:
                continue
            w = edge_w(e, tt, cfg)
            if e.get('on', True) and w < cfg['archive_below']:
                e['on'] = False
            elif not e.get('on', True) and w > cfg['revive_above']:
                e['on'] = True
            out.append({'a': nid(a), 'b': nid(b), 't': kd, 'w': round(w, 4), 'on': 1 if e.get('on', True) else 0})
        return out

    def counts(self, t):
        cfg = CFG()
        files = hot = scored = 0
        for n in self.mem.nodes.values():
            if n['k'] != 'f':
                continue
            files += 1
            s = score_of(heat_now(n, t, cfg), cfg)
            scored += s > cfg['scored_score']
            hot += s >= cfg['hot_score']
        return {'files': files, 'folders': sum(1 for n in self.mem.nodes.values() if n['k'] == 'd'), 'scored': scored,
                'working_memory': hot, 'links': len(self.mem.edges), 'written_links': sum(len(n['links']) for n in self.mem.nodes.values())}

    def graph(self, skip_days=0.0):
        t = Clock.now()
        skip = skip_days * 86400
        with self.lock:
            if '' not in self.mem.nodes:
                self.mem.nodes[''] = new_node('', 'd', 0, t, CFG())
            nodes = [self.node_view(r, t, skip) for r in self.mem.nodes]
            return {'place': self.public(), 'now': t, 'skip_days': skip_days, 'seq': self.seq, 'nodes': nodes,
                    'edges': self.edges_view(t, skip), 'counts': self.counts(t + skip)}

    def public(self):
        with self.lock:
            return self._public()

    def _public(self):
        return {'id': self.id, 'name': self.name, 'path': self.path, 'profile': self.profile, 'status': self.status,
                'paused': self.meta.get('status') == 'paused', 'detect': self.detect, 'counts': {'files': sum(1 for n in self.mem.nodes.values() if n['k'] == 'f')}}

    # ── why card
    def why(self, node_id):
        cfg = CFG()
        t = Clock.now()
        with self.lock:
            rel = next((r for r in self.mem.nodes if nid(r) == node_id), None)
            if rel is None:
                return None
            n = self.mem.nodes[rel]
            h = heat_now(n, t, cfg)
            sc = score_of(h, cfg)
            lines, src = [], []
            what = 'a folder' if n['k'] == 'd' else '%s file (%s), %s' % (n['g'], n['ext'] or 'no extension', human(n['size']))
            lines.append('This is %s.' % what)
            if n['k'] == 'f':
                parts = []
                if n['op']:
                    parts.append('opened %d time%s' % (n['op'], '' if n['op'] == 1 else 's'))
                if n['se']:
                    parts.append('appeared in %d search%s' % (n['se'], '' if n['se'] == 1 else 'es'))
                if n['ed']:
                    parts.append('edited %d time%s' % (n['ed'], '' if n['ed'] == 1 else 's'))
                hot = sc >= cfg['hot_score']
                if sc > cfg['scored_score']:
                    lines.append('Purple (heat %.2f, score %.2f) because it was %s.' % (h, sc, ', '.join(parts) or 'created recently') + (' That puts it in working memory.' if hot else ''))
                else:
                    lines.append('Not purple: score %.2f is below the lit line %.2f. %s' % (sc, cfg['scored_score'], ('It was ' + ', '.join(parts) + '.') if parts else 'Nothing has used it recently.'))
                if n['c'] is not None:
                    age = (t - n['c']) / 60
                    isnew = (not n['idx']) or age < cfg['new_file_red_minutes']
                    if isnew:
                        lines.append('Red because it arrived %.0f minute%s ago%s.' % (age, '' if round(age) == 1 else 's', '' if n['idx'] else ' and is not indexed yet'))
                to_hot = max(0.0, -cfg['score_k'] * math.log(1 - cfg['hot_score']) - h)
                if sc < cfg['hot_score']:
                    lines.append('To reach working memory it needs about %.1f more heat: roughly %d more open%s (%.1f each).' % (to_hot, math.ceil(to_hot / cfg['heat_open']), '' if math.ceil(to_hot / cfg['heat_open']) == 1 else 's', cfg['heat_open']))
                if h > 0.01:
                    half = cfg['heat_decay_tau_days'] * math.log(2)
                    lines.append('Left alone, its heat halves about every %.1f days.' % half)
                if n['links']:
                    lines.append('It writes %d link%s to other notes.' % (len(n['links']), '' if len(n['links']) == 1 else 's'))
                loops = [l for l in n['loops']]
                if loops:
                    lines.append('%d open loop%s in this note.' % (len(loops), '' if len(loops) == 1 else 's'))
                    src += [{'path': rel, 'line': l['line'], 'text': l['text']} for l in loops[:3]]
            ev = self.edges_view(t)
            mine = [e for e in ev if nid(rel) in (e['a'], e['b'])]
            names = {nid(r): self.disp(r) for r in self.mem.nodes}
            kinds = {'wiki': 'a link written in a note (blue)', 'co': 'changed together (teal)', 'seen': 'seen together by Symbiote (gold)'}
            link_lines = []
            for e in mine[:8]:
                other = e['b'] if e['a'] == nid(rel) else e['a']
                link_lines.append('%s: %s, strength %.2f%s' % (names.get(other, '?'), kinds.get(e['t'], e['t']), e['w'], '' if e['on'] else ' (dim, idle)'))
            if n['k'] == 'f':
                lines.append('It sits in %s.' % ('the place root' if n['par'] == '' else self.disp(n['par'])))
            return {'id': node_id, 'name': n['name'] or self.name, 'path': rel,
                    'kind': n['k'], 'score': round(sc, 3), 'heat': round(h, 3), 'lines': lines, 'links': link_lines, 'sources': src,
                    'opens': n['op'], 'searches': n['se'], 'edits': n['ed'], 'size': n['size'], 'mtime': n['mt']}

    # ── loops
    def loops(self):
        t = Clock.now()
        today = datetime.date.fromtimestamp(t)
        groups = {}
        with self.lock:
            for rel, n in self.mem.nodes.items():
                if not n['loops']:
                    continue
                for l in n['loops']:
                    key = loop_key(l['text'], l['due'])
                    groups.setdefault(key, []).append((rel, n, l))
            out = []
            for key, items in groups.items():
                act = self.mem.loop_actions.get(key)
                if act and (act['status'] == 'done' or (act['status'] == 'snooze' and (act.get('until') or 0) > t)):
                    continue
                items.sort(key=lambda x: (-x[1]['mt'], len(x[0]), x[0]))
                rel, n, l = items[0]
                days = None
                if l['due']:
                    try:
                        days = (today - datetime.date.fromisoformat(l['due'])).days
                    except ValueError:
                        days = None
                out.append({'key': key, 'kind': l['kind'], 'text': l['text'], 'due': l['due'], 'days_overdue': days, 'pri': l['pri'],
                            'source': {'path': rel, 'name': n['name'].rsplit('.', 1)[0], 'line': l['line']},
                            'also_in': [{'path': r, 'name': nn['name'].rsplit('.', 1)[0], 'line': ll['line']} for r, nn, ll in items[1:]]})

        def urg(x):
            d = x['days_overdue']
            if d is not None and d > 0:
                return (0, -d)
            if d is not None:
                return (1, -d)
            return (2 if x['kind'] == 'question' else 3, 0)

        out.sort(key=lambda x: (urg(x), x['text'].lower()))
        return out

    # ── ask (no model in this milestone: keyword match on names, honest about it)
    def ask(self, q):
        cfg = CFG()
        t = Clock.now()
        q = (q or '').strip()
        if not q:
            return {'kind': 'empty'}
        if re.search(r'\b(grades?|marks?|gpa|predict|estimate)\b', q, re.I):
            return {'kind': 'not_enough_evidence', 'missing': 'No marks or past-paper results are on record, and the School profile that records them is not built yet. I will not guess a grade.',
                    'head': 'I cannot estimate that: no marks are on record.'}
        with self.lock:
            if re.search(r'\b(what do i|i like|favou?rite|about me|my habits)\b', q, re.I):
                terms = sorted(((k, o['v'] * math.exp(-(t - o['t']) / (cfg['heat_decay_tau_days'] * 2 * 86400))) for k, o in self.mem.prefs.items()), key=lambda x: -x[1])[:5]
                hot = sorted(((r, heat_now(n, t, cfg)) for r, n in self.mem.nodes.items() if n['k'] == 'f'), key=lambda x: -x[1])
                hot = [(r, h) for r, h in hot if h > 0.02][:5]
                if not terms and not hot:
                    return {'kind': 'not_enough_evidence', 'missing': 'Nothing has been searched or opened yet, so there is nothing to learn from.', 'head': 'It has learned nothing about you yet.'}
                return {'kind': 'profile', 'terms': [{'term': k, 'weight': round(v, 2)} for k, v in terms],
                        'notes': [{'id': nid(r), 'name': self.disp(r), 'heat': round(h, 2)} for r, h in hot],
                        'results': [nid(r) for r, _ in hot]}
            pass
        return self.search(q, cfg, t)

    # ── search: names, paths and what is inside notes, newest edits first
    SEARCH_STOP = set('the and for that this with was were what which where when who how about from into have has had you your are but not can did does done file files note notes document documents doc docs word one some any all its it\'s ive i\'ve there their them then than too very just like want need find show give get got made make wrote write written writing working work worked editing edited edit open opened save saved lately recently recent earlier last before after during today yesterday night morning week month ago something somewhere somewhere about'.split())
    RECENT_RE = re.compile(r'\b(recent(ly)?|lately|just now|earlier|editing|edited|working on|worked on|wrote|writing|yesterday|today|tonight|this (week|morning)|last (night|week)|few days|other day)\b', re.I)

    def _recent_window(self, q, cfg):
        """Days to look back, or None when the question does not ask about time."""
        ql = q.lower()
        if re.search(r'\b(today|this morning|tonight|just now|earlier)\b', ql):
            return 1.5
        if re.search(r'\b(yesterday|last night)\b', ql):
            return 2.5
        if re.search(r'\b(this week|few days|other day)\b', ql):
            return 7
        if re.search(r'\blast week\b', ql):
            return 14
        if self.RECENT_RE.search(ql):
            return float(cfg['search_recent_days'])
        return None

    def _inside(self, rel, n, cfg):
        """Text inside a note for search, cached by mtime and size. Reads happen outside the lock."""
        c = self.txt_cache.get(rel)
        if c and c[0] == n['mt'] and c[1] == n['size']:
            return c[2]
        text = read_text(self.path, rel, self.profile, cfg, search=True)
        if text is None:
            self.txt_cache[rel] = (n['mt'], n['size'], '')
            return ''
        self.txt_cache[rel] = (n['mt'], n['size'], text)
        cap = cfg['search_cache_max_mb'] * 1024 * 1024
        if sum(len(v[2]) for v in self.txt_cache.values()) > cap:     # keep memory bounded: drop the oldest-edited text first
            for r in sorted(self.txt_cache, key=lambda k: self.txt_cache[k][0] or 0):
                if sum(len(v[2]) for v in self.txt_cache.values()) <= cap * 0.8:
                    break
                self.txt_cache.pop(r, None)
        return text

    def search(self, q, cfg, t):
        toks = []
        for x in re.split(r'[^a-z0-9]+', q.lower()):
            if len(x) > 2 and x not in self.SEARCH_STOP and x not in toks:
                toks.append(x)
        window = self._recent_window(q, cfg)
        with self.lock:
            cands = [(r, dict(n)) for r, n in self.mem.nodes.items() if n['k'] == 'f']
        if not toks and window is None:
            return {'kind': 'no_match', 'head': 'Tell me a word or two to look for.',
                    'detail': 'For example: "enzymes", or "what I was editing about enzymes yesterday".'}
        scored = []
        for r, n in cands:
            low, pl = n['name'].lower(), r.lower()
            s = 0.0
            where, hit = [], None
            matched = 0
            text = self._inside(r, n, cfg) if toks else ''
            for x in toks:
                got = False
                if x in low:
                    s += 1 + len(x) / 10; got = True
                    if 'name' not in where: where.append('name')
                elif x in pl:
                    s += 0.5; got = True
                    if 'folder' not in where: where.append('folder')
                if text:
                    m = re.search(re.escape(x), text, re.I)
                    if m:
                        cnt = min(len(re.findall(re.escape(x), text, re.I)), 6)
                        s += 0.4 + 0.1 * cnt; got = True
                        if 'inside' not in where: where.append('inside')
                        if hit is None: hit = m
                matched += 1 if got else 0
            if toks:
                if s <= 0:
                    continue
                s *= matched / len(toks)             # a note with every word beats one with a single word
            age_days = max(0.0, (t - (n['mt'] or 0)) / 86400)
            if window is not None:
                if age_days > window * 4:
                    if toks:
                        s *= 0.3                          # asked about recent edits: old matches still shown, but far down
                    else:
                        continue
                rec = math.exp(-age_days / max(window, 0.5))
                s = (s if toks else 1.0) * (1 + 3 * rec)
            else:
                s *= 1 + 0.5 * math.exp(-age_days / cfg['search_recent_days'])
            with self.lock:
                nn = self.mem.nodes.get(r)
                s *= 1 + score_of(heat_now(nn, t, cfg), cfg) if nn else 1
            snip = None
            if hit is not None:
                a0, b0 = max(0, hit.start() - 60), min(len(text), hit.end() + 80)
                snip = ('…' if a0 else '') + re.sub(r'\s+', ' ', text[a0:b0]).strip() + ('…' if b0 < len(text) else '')
            scored.append((r, s, where, snip, n))
        scored.sort(key=lambda x: -x[1])
        res = [x[0] for x in scored[:20]]
        if not res:
            if window is not None and not toks:
                return {'kind': 'no_match', 'head': 'No notes were edited in that time.', 'detail': 'Nothing changed in the last %g days.' % window}
            return {'kind': 'no_match', 'head': 'Nothing matches "%s".' % q[:60],
                    'detail': 'I looked in file names, folders and inside notes (%s). Try one word, or a different one.' % ', '.join(sorted(set(cfg['readable_extensions'] + cfg.get('search_extra_extensions', []))))}
        with self.lock:
            self.append([{'type': 'search', 'q': q[:200], 'results': res, 'terms': toks}])
            self.snapshot()
        k = cfg['search_results']
        return {'kind': 'matches', 'head': '%d match%s for "%s".' % (len(res), '' if len(res) == 1 else 'es', q[:60]),
                'detail': 'Searched names, folders and inside notes. %s' % ('Recent edits first.' if window is not None else 'Close matches that were edited lately come first.'),
                'results': [{'id': nid(r), 'name': self.disp(r), 'score': round(s, 2), 'folder': n['par'], 'ext': n['ext'], 'mtime': n['mt'],
                             'where': w, 'snippet': sn} for r, s, w, sn, n in scored[:k]],
                'seeds': [nid(r) for r in res[:3]]}

    def launch_node(self, node_id):
        """Open the real file with the computer's default program. Only a plain file inside the watched place."""
        with self.lock:
            rel = next((r for r, n in self.mem.nodes.items() if nid(r) == node_id), None)
            if rel is None or self.mem.nodes[rel]['k'] != 'f':
                return None
        root = os.path.realpath(self.path)
        full = os.path.realpath(os.path.join(root, *rel.split('/')))
        if os.path.commonpath([root, full]) != root or not os.path.isfile(full):
            return None
        launch_path(full)
        self.record_open(rel, 'opened from search')
        return {'ok': True, 'id': node_id}

    def open_node(self, node_id):
        with self.lock:
            rel = next((r for r, n in self.mem.nodes.items() if nid(r) == node_id), None)
            if rel is None or self.mem.nodes[rel]['k'] != 'f':
                return None
            before = score_of(heat_now(self.mem.nodes[rel], Clock.now(), CFG()), CFG())
            self.append([{'type': 'open', 'path': rel}])
            self.snapshot()
            self.after_user_event(rel, before)
            return {'ok': True, 'id': node_id}

    def record_open(self, rel, source):
        with self.lock:
            n = self.mem.nodes.get(rel)
            if n is None or n['k'] != 'f':
                return False  # unknown or a folder: never recorded
            before = score_of(heat_now(n, Clock.now(), CFG()), CFG())
            self.append([{'type': 'open', 'path': rel}])
            self.snapshot()
            self.after_user_event(rel, before, source)
            return True

    def forget(self):
        with self.lock:
            self.append([{'type': 'forget'}])
            self.snapshot(True)
        self.emit('feed', {'lines': [self.feed('INFO', 'Your searches and opens were forgotten', 'Edits and new files keep their heat.')]})
        return {'ok': True}

    def loop_action(self, key, action, hours=24):
        with self.lock:
            self.append([{'type': 'loop_action', 'key': key, 'action': action, 'until': Clock.now() + hours * 3600 if action == 'snooze' else None}])
            self.snapshot()
        self.emit('loops', {})
        return {'ok': True}

    def suggest(self):
        cfg = CFG()
        t = Clock.now()
        with self.lock:
            hot = sorted(((r, heat_now(n, t, cfg)) for r, n in self.mem.nodes.items() if n['k'] == 'f'), key=lambda x: -x[1])
            terms = sorted(((k, o['v']) for k, o in self.mem.prefs.items()), key=lambda x: -x[1])
            chips = [{'label': self.disp(r), 'kind': 'note', 'id': nid(r)} for r, h in hot[:4] if h > 0.02]
            chips += [{'label': k, 'kind': 'term'} for k, _ in terms[:3]]
            if terms or chips:
                chips.append({'label': 'what do I like?', 'kind': 'term'})
            return chips

    def after_user_event(self, rel, before, source=None):
        cfg = CFG()
        n = self.mem.nodes.get(rel)
        if not n:
            return
        sc = score_of(heat_now(n, Clock.now(), cfg), cfg)
        lines = [self.feed('OPEN', '%s opened' % self.disp(rel), 'heat +%.1f, opened %d time%s%s' % (cfg['heat_open'], n['op'], '' if n['op'] == 1 else 's', ' (' + source + ')' if source else ''),
                           {'path': rel})]
        if before < cfg['hot_score'] <= sc:
            lines.append(self.feed('HEAT', '%s reached working memory' % self.disp(rel), '%d open%s, %d edit%s, %d search%s' % (n['op'], '' if n['op'] == 1 else 's', n['ed'], '' if n['ed'] == 1 else 's', n['se'], '' if n['se'] == 1 else 'es'), {'path': rel}))
            self.tiers[rel] = 2
        self.emit('batch', {'id': 0, 'src': 'user', 'upsert': [self.node_view(rel, Clock.now())], 'remove': [], 'edges': self.edges_view(Clock.now()), 'feed': lines, 'counts': self.counts(Clock.now())})

    # ── watcher loop
    def run(self):
        cfg = CFG()
        try:
            if not os.path.isdir(self.path):
                self.set_status('offline', 'Folder is not available (drive removed?)')
                self.wait_offline()
                if self.stop.is_set():
                    return
            replayed = self.load()
            self.emit('feed', {'lines': [self.feed('INFO', 'Watching %s' % self.name, 'Replayed %d unapplied event%s from the log.' % (replayed, '' if replayed == 1 else 's') if replayed else None)]})
            self.head = git_head(self.path)
            self.set_status('scanning', 'Scanning %s' % self.name, 0, len(self.mem.nodes))
            self.reconcile(first=not self.mem.baseline)
            self.snapshot(True)
            self.build_report(force=True)
            self.index_pending(initial=True)
            self.set_status('watching', 'Watching %s' % self.name, len(self.mem.nodes), len(self.mem.nodes))
            last_sweep = 0.0
            last_poll = time.time()  # the start-up reconcile just ran, so the next safety-net rescan is a full interval away
            self.start_detection(CFG())
            while not self.stop.is_set():
                cfg = CFG()
                try:
                    if self.notifier:
                        # idle: sleep until Windows reports a change (or 5 s for the cooling sweep). No scanning.
                        busy = bool(self.pending or self.buf) or time.time() < self.settle_until
                        self.wake.wait(cfg['poll_seconds'] if busy else 5.0)
                        if self.stop.is_set():
                            break
                        self.wake.clear()
                        now = time.time()
                        do_poll = bool(self.pending or self.buf) or now < self.settle_until or now - last_poll >= cfg['reconcile_seconds']
                    else:
                        time.sleep(cfg['poll_seconds'])
                        do_poll = True
                    if do_poll:
                        self.poll(cfg)
                        last_poll = time.time()
                    if time.time() - last_sweep > 5:
                        last_sweep = time.time()
                        self.sweep_tiers()
                        if self.profile == 'downloads' and self.report_dirty and time.time() - self.report_at > cfg['report_refresh_seconds']:
                            self.build_report()
                except OSError:
                    self.set_status('offline', 'Folder is not available (drive removed?)')
                    self.wait_offline()
                    self.set_status('watching', 'Watching %s' % self.name)
        except Exception:
            traceback.print_exc()
            self.set_status('error', 'The watcher for this place stopped. See the daemon log.')

    def poke(self):
        cfg = CFG()
        self.settle_until = time.time() + cfg['stable_checks'] * cfg['poll_seconds'] + cfg['debounce_seconds'] + 1
        self.wake.set()

    def start_detection(self, cfg):
        """Use Windows change notifications if they are proven to work here; otherwise poll, and say why."""
        reason = None
        if not cfg.get('use_notifications', True):
            reason = 'switched off in settings'
        else:
            ok, why = WinNotifier.supported(self.path)
            reason = None if ok else why
        n = None
        if reason is None:
            seen, marker = threading.Event(), '.symbiote-selftest-' + secrets.token_hex(4)

            def on_event(name):
                if name is None or name == marker:
                    seen.set()
                if name is None or notify_relevant(name, CFG()):
                    self.poke()
            n = WinNotifier(self.path, on_event, self.notify_failed)
            try:
                n.start()
                mp = os.path.join(self.path, marker)
                try:
                    # Touch the marker again every half second until Windows reports it. If the watcher
                    # thread was slow to start, the first write can happen before Windows is listening.
                    end = time.time() + cfg.get('notify_selftest_seconds', 6)
                    while not seen.is_set():
                        with open(mp, 'a') as f:
                            f.write('x')
                        if seen.wait(min(0.5, max(0.0, end - time.time()))) or time.time() >= end:
                            break
                    if not seen.is_set():
                        reason = 'start-up test failed: no notification arrived'
                finally:  # keep the marker until its event arrives, then always remove it
                    try:
                        os.remove(mp)
                    except OSError:
                        pass
            except Exception as ex:
                reason = 'could not start (%s)' % ex
            if reason:
                n.close()
                n = None
        self.notifier = n
        self.detect = {'mode': 'notifications', 'reason': None} if n else {'mode': 'polling', 'reason': reason}
        head = 'Detecting changes: notifications' if n else 'Detecting changes: polling'
        detail = 'Windows tells Symbiote when something changes; a full rescan runs every %d min as a safety net.' % (cfg['reconcile_seconds'] // 60) if n else reason
        self.emit('feed', {'lines': [self.feed('INFO', head, detail)]})
        self.set_status(self.status['phase'], self.status['message'], self.status['done'], self.status['total'])

    def notify_failed(self, why):
        if self.stop.is_set():
            return
        self.notifier = None
        self.detect = {'mode': 'polling', 'reason': 'notifications stopped: ' + why}
        self.emit('feed', {'lines': [self.feed('WARN', 'Detecting changes: back to polling', why)]})
        self.set_status(self.status['phase'], self.status['message'], self.status['done'], self.status['total'])
        self.wake.set()

    def wait_offline(self):
        while not self.stop.is_set() and not os.path.isdir(self.path):
            time.sleep(3)

    def reconcile(self, first=False):
        """Full diff of the folder against memory. Used at start (catches changes made while off) and for the baseline."""
        cfg = CFG()
        total_guess = len(self.mem.nodes)

        def tick(c):
            self.set_status('scanning', 'Scanning %s: %s files so far' % (self.name, format(c, ',')), c, max(total_guess, c))
        info = {}
        files, dirs, partials = scan_tree(self.path, cfg, tick, cfg['max_nodes_per_place'], info)
        self.last_scan = (files, dirs, partials)
        self.truncated = bool(info.get('truncated'))
        if self.truncated:
            self.emit('feed', {'lines': [self.feed('WARN', '%s is very large' % self.name, 'Only the first %s entries are tracked (setting max_nodes_per_place).' % format(cfg['max_nodes_per_place'], ','))]})
        if not self.mem.baseline:
            evs = [{'type': 'create', 'path': '', 'k': 'd', 'base': 1, 'batch': 0, 'src': 'scan'}]
            evs += [{'type': 'create', 'path': d, 'k': 'd', 'base': 1, 'batch': 0, 'src': 'scan'} for d in sorted(dirs)]
            evs += [{'type': 'create', 'path': r, 'k': 'f', 'size': s, 'mt': mt, 'base': 1, 'batch': 0, 'src': 'scan'} for r, (s, mt) in sorted(files.items())]
            for i in range(0, len(evs), 2000):
                self.append(evs[i:i + 2000])
                self.set_status('scanning', 'Recording %s: %s of %s' % (self.name, format(min(i + 2000, len(evs)), ','), format(len(evs), ',')), min(i + 2000, len(evs)), len(evs))
            self.append([{'type': 'scan_done', 'batch': 0, 'src': 'scan'}])
            self.emit('feed', {'lines': [self.feed('INFO', 'Scanned %s: %s files' % (self.name, format(len(files), ',')), 'Metadata only. No file was opened for this.')]})
            return
        self.diff_commit(files, dirs, src='catchup')

    def diff_commit(self, files, dirs, src):
        """Immediate diff (used by catch-up). The live path goes through poll() with stability checks."""
        with self.lock:
            changes = self.compute_changes(files, dirs)
        if changes:
            self.flush(changes, src)

    def compute_changes(self, files, dirs):
        nodes = self.mem.nodes
        ch = {}
        for r, (s, mt) in files.items():
            n = nodes.get(r)
            if n is None or n['k'] != 'f':
                ch[r] = ('create', 'f', s, mt)
            elif n['size'] != s or abs(n['mt'] - mt) > 1e-6:
                ch[r] = ('modify', 'f', s, mt)
        for d in dirs:
            if d not in nodes:
                ch[d] = ('create', 'd', 0, 0)
        for r, n in nodes.items():
            if r == '' or getattr(self, 'truncated', False):
                continue
            if n['k'] == 'f' and r not in files:
                ch[r] = ('delete', 'f', 0, 0)
            elif n['k'] == 'd' and r not in dirs:
                ch[r] = ('delete', 'd', 0, 0)
        return ch

    def poll(self, cfg):
        info = {}
        files, dirs, partials = scan_tree(self.path, cfg, None, cfg['max_nodes_per_place'], info)
        self.last_scan = (files, dirs, partials)
        self.truncated = bool(info.get('truncated'))
        now = time.time()
        with self.lock:
            changes = self.compute_changes(files, dirs)
            # stability: a change counts only after it looks the same on stable_checks polls in a row
            for r in list(self.pending):
                if r not in changes:
                    del self.pending[r]
            for r, ch in changes.items():
                if r in self.buf and self.buf[r] != ch:
                    del self.buf[r]  # it changed again after being accepted: wait for it to settle once more
                    self.pending.pop(r, None)
                sig = ch
                p = self.pending.get(r)
                if p and p['sig'] == sig:
                    p['n'] += 1
                else:
                    self.pending[r] = {'sig': sig, 'n': 1}
                if self.pending[r]['n'] >= cfg['stable_checks'] and r not in self.buf:
                    self.buf[r] = ch
                    if not self.first_add:
                        self.first_add = now
                    self.last_add = now
            if self.buf:
                unsettled = [r for r in self.pending if r not in self.buf]
                quiet = now - self.last_add >= cfg['debounce_seconds']
                waited = now - self.first_add >= cfg['batch_max_wait_seconds']
                if (quiet and not unsettled) or waited:
                    buf, self.buf, self.first_add = self.buf, {}, 0.0
                    for r in buf:
                        self.pending.pop(r, None)
                    self.flush(buf, None)
        self.index_pending()
        # partial leftovers or other report inputs changed
        if self.profile == 'downloads':
            self.report_dirty = True

    def flush(self, changes, src):
        """One burst of changes becomes one batch: log first, then memory, then the stream."""
        cfg = CFG()
        t = Clock.now()
        with self.lock:
            batch = self.mem.last_batch + 1
            nfiles = sum(1 for c in changes.values() if c[1] == 'f' and c[0] != 'delete')
            if src is None:
                head = git_head(self.path)
                if head and head != self.head:
                    src = 'push'
                elif nfiles > cfg['sync_burst_files']:
                    src = 'sync'
                elif self.profile == 'downloads':
                    src = 'download'
                else:
                    src = 'edit'
                self.head = head or self.head
            # renames: a delete and a create in the same batch with the same size and mtime
            dels = {r: c for r, c in changes.items() if c[0] == 'delete' and c[1] == 'f'}
            crs = {r: c for r, c in changes.items() if c[0] == 'create' and c[1] == 'f'}
            renames = {}
            for cr, c in crs.items():
                for dr, d in dels.items():
                    old = self.mem.nodes.get(dr)
                    if dr not in renames.values() and old and old['size'] == c[2] and abs(old['mt'] - c[3]) < 1e-3:
                        renames[cr] = dr
                        break
            evs, touched, created = [], [], []
            for r, (ty, k, s, mt) in sorted(changes.items()):
                if r in renames.values():
                    continue
                if r in renames:
                    evs.append({'type': 'rename', 'path': r, 'from': renames[r], 'k': 'f', 'mt': mt, 'batch': batch, 'src': src, 'bn': nfiles})
                    continue
                evs.append({'type': ty, 'path': r, 'k': k, 'size': s, 'mt': mt, 'batch': batch, 'src': src, 'bn': nfiles})
                if k == 'f' and ty != 'delete':
                    touched.append(r)
                    if ty == 'create':
                        created.append(r)
            if CFG()['co_change_min'] <= len(touched) <= CFG()['co_change_max']:
                evs.append({'type': 'co', 'paths': list(touched), 'batch': batch, 'src': src})
            deleted = [r for r, c in changes.items() if c[0] == 'delete' and c[1] == 'f' and r not in renames.values()]
            names_deleted = [self.disp(r) for r in deleted]
            before = {r: score_of(heat_now(self.mem.nodes[r], t, cfg), cfg) for r in touched if r in self.mem.nodes}
            self.append(evs)
            self.snapshot()
            self.index_q.extend(r for r in touched if r in self.mem.nodes)
            self.report_dirty = True
            # agent lines: every one is built from computed facts
            lines = []
            where = self.name
            if len(created) == 1:
                lines.append(self.feed('NEW', '%s arrived in %s' % (self.disp(created[0]), where), 'No links yet.', {'path': created[0]}))
            elif len(created) > 1:
                lines.append(self.feed('NEW', '%d new files in %s' % (len(created), where), 'No links yet. Each has a small share of heat because they arrived together (weight %.2f).' % batch_weight(nfiles, cfg)))
            modified = [r for r in touched if r not in created and r not in renames]
            if len(modified) == 1:
                n = self.mem.nodes.get(modified[0])
                lines.append(self.feed('CHG', '%s changed' % self.disp(modified[0]), 'edited %d time%s' % (n['ed'], '' if n['ed'] == 1 else 's') if n else None, {'path': modified[0]}))
            elif len(modified) > 1:
                lines.append(self.feed('CHG', '%d files changed in %s' % (len(modified), where), 'source: %s, heat weight %.2f each' % (src, batch_weight(nfiles, cfg))))
            for new, old in renames.items():
                lines.append(self.feed('CHG', '%s was renamed' % self.disp(new), 'It keeps its history and heat.'))
            if deleted and not renames:
                lines.append(self.feed('DEL', '%s removed' % (names_deleted[0] if len(deleted) == 1 else '%d files' % len(deleted)), 'Memory keeps its history; nothing is deleted from your folder by Symbiote.'))
            if src == 'catchup':
                lines.insert(0, self.feed('INFO', 'Caught up with changes made while Symbiote was off', '%d change%s' % (len(changes), '' if len(changes) == 1 else 's')))
            for r in touched:
                n = self.mem.nodes.get(r)
                if n and before.get(r, 0) < cfg['hot_score'] <= score_of(heat_now(n, t, cfg), cfg):
                    lines.append(self.feed('HEAT', '%s reached working memory' % self.disp(r), '%d edit%s, %d open%s' % (n['ed'], '' if n['ed'] == 1 else 's', n['op'], '' if n['op'] == 1 else 's'), {'path': r}))
                    self.tiers[r] = 2
            if any(e['type'] == 'co' for e in evs):
                lines.append(self.feed('LINK', 'Files changed together are now linked', '%d files in one batch (teal links)' % len(touched)))
            tnow = Clock.now()
            upsert = [self.node_view(e['path'], tnow) for e in evs if e['type'] in ('create', 'modify', 'rename') and e['path'] in self.mem.nodes]
            remove = [nid(e['path']) for e in evs if e['type'] == 'delete']
            remove += [nid(e['from']) for e in evs if e['type'] == 'rename']
            self.emit('batch', {'id': batch, 'src': src, 'n': len(evs), 'upsert': upsert, 'remove': remove, 'edges': self.edges_view(tnow),
                                'feed': lines, 'counts': self.counts(tnow)})

    def index_pending(self, initial=False):
        """Reading and link extraction run after the batch, like a job: the dot appears first, its links a moment later."""
        cfg = CFG()
        with self.lock:
            if initial:
                q = [r for r, n in self.mem.nodes.items() if n['k'] == 'f' and n['ext'] in cfg['readable_extensions']] if self.profile != 'downloads' else []
            else:
                q = list(dict.fromkeys(self.index_q))
            self.index_q = []
        evs = []
        for r in q:
            with self.lock:
                n = self.mem.nodes.get(r)
            if n is None or n['k'] != 'f':
                continue
            txt = read_text(self.path, r, self.profile, cfg)
            links = parse_links(txt) if txt is not None else []
            loops = parse_loops(txt, cfg) if txt is not None else []
            if initial and (txt is None or (links == n['links'] and loops == n['loops'])):
                continue
            evs.append({'type': 'index', 'path': r, 'mt': n['mt'], 'links': links, 'loops': loops, 'src': 'index'})
        if not evs:
            return
        t = Clock.now()
        lines = []
        with self.lock:
            old = {e['path']: len(self.mem.nodes[e['path']]['loops']) for e in evs if e['path'] in self.mem.nodes}
            self.append(evs)
            self.snapshot()
            if not initial:
                for e in evs:
                    n = self.mem.nodes.get(e['path'])
                    if not n:
                        continue
                    if len(n['loops']) != old.get(e['path'], 0):
                        lines.append(self.feed('LOOP', 'Open loops in %s: now %d' % (self.disp(e['path']), len(n['loops'])), None, {'path': e['path']}))
                    if e['links']:
                        lines.append(self.feed('LINK', '%s indexed and linked' % self.disp(e['path']), '%d written link%s found' % (len(e['links']), '' if len(e['links']) == 1 else 's'), {'path': e['path']}))
            nodes = [self.node_view(e['path'], t) for e in evs if e['path'] in self.mem.nodes]
            self.emit('batch', {'id': 0, 'src': 'index', 'upsert': nodes, 'remove': [], 'edges': self.edges_view(t), 'feed': lines, 'counts': self.counts(t)})
            self.emit('loops', {})

    def sweep_tiers(self):
        cfg = CFG()
        t = Clock.now()
        lines = []
        with self.lock:
            cooled, promoted = [], []
            for r, n in self.mem.nodes.items():
                if n['k'] != 'f' or n['h'] <= 0:
                    continue
                tier = 2 if score_of(heat_now(n, t, cfg), cfg) >= cfg['hot_score'] else 0
                old = self.tiers.get(r, 0)
                if tier != old:
                    (promoted if tier > old else cooled).append(r)
                    self.tiers[r] = tier
            for r in promoted[:3]:
                n = self.mem.nodes[r]
                lines.append(self.feed('HEAT', '%s reached working memory' % self.disp(r), '%d open%s, %d edit%s' % (n['op'], '' if n['op'] == 1 else 's', n['ed'], '' if n['ed'] == 1 else 's'), {'path': r}))
            if cooled:
                days = min((t - self.mem.nodes[r]['ht']) / 86400 for r in cooled if r in self.mem.nodes) if cooled else 0
                lines.append(self.feed('COOL', '%d note%s left working memory' % (len(cooled), '' if len(cooled) == 1 else 's'), 'untouched for at least %.0f day%s' % (days, '' if round(days) == 1 else 's')))
        if lines:
            self.emit('feed', {'lines': lines})

    def build_report(self, force=False):
        if self.profile != 'downloads':
            return
        cfg = CFG()
        files, dirs, partials = self.last_scan
        if not files and not partials and not force:
            return
        if not files and not partials:
            files, dirs, partials = scan_tree(self.path, cfg)
            self.last_scan = (files, dirs, partials)
        self.set_status('analyzing', 'Analysing %s' % self.name, 0, len(files))
        rep = analyze_downloads(self.path, files, dirs, partials, cfg, Clock.now(), self.hash_cache)
        rep['place'] = self.name
        with self.lock:
            self.report = rep
            self.report_at, self.report_dirty = time.time(), False
        try:
            atomic_write(os.path.join(self.dir, 'report.json'), json.dumps(rep))
            atomic_write(os.path.join(self.dir, 'report.md'), report_markdown(self.name, rep))
        except OSError:
            pass
        self.set_status('watching', 'Watching %s' % self.name, len(files), len(files))
        self.emit('report', {'generated': rep['generated']})
        self.emit('feed', {'lines': [self.feed('INFO', 'Report ready for %s' % self.name,
                                               '%d files, %s; %s could be tidied (proposals only, nothing is moved).' % (rep['overview']['files'], human(rep['overview']['bytes']), human(rep['reclaimable'])))]})

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop.clear()
        self.thread = threading.Thread(target=self.run, name='place-' + self.id, daemon=True)
        self.thread.start()
        if CFG().get('watch_opens', True):
            threading.Thread(target=self.watch_opens, name='opens-' + self.id, daemon=True).start()

    def watch_opens(self):
        """Count opens that happen outside Symbiote (double-click in Explorer, a video player, an image viewer),
        for files inside THIS place only. Everything else the OS reports is dropped on the spot."""
        root = os.path.normcase(os.path.realpath(self.path))
        state, last_fire, since = {}, {}, Clock.now()
        recent_opens(0, state)  # remember what already exists so old history is not replayed as new opens
        while not self.stop.wait(max(1.0, CFG().get('opens_poll_seconds', 2))):
            if not CFG().get('watch_opens', True):
                continue
            try:
                for tgt, mt in recent_opens(since, state):
                    full = os.path.normcase(os.path.realpath(tgt))
                    if not full.startswith(root + os.sep):
                        continue  # outside the chosen folder: ignored, never stored
                    rel = os.path.relpath(full, root).replace(os.sep, '/')
                    with self.lock:
                        key = next((r for r in self.mem.nodes if os.path.normcase(r) == os.path.normcase(rel)), None)
                    if key is None or time.time() - last_fire.get(key, 0) < CFG().get('opens_min_gap_seconds', 20):
                        continue
                    last_fire[key] = time.time()
                    self.record_open(key, 'seen by the operating system')
                since = Clock.now() - 1
            except Exception:
                symbiote_front.get_logger().exception('watching file opens failed for %s', self.name)

    def shutdown(self):
        self.stop.set()
        self.wake.set()
        if self.notifier:
            self.notifier.close()
        try:
            self.snapshot(True)
        except Exception:
            pass



# ───────────────────────────── opens from the operating system ─────────────────────────────
# When you open a file, Windows (and most Linux desktops) records it in a "recent files" list.
# We read only that list, and only keep entries that point INSIDE a folder you chose to watch.
def recent_sources():
    out = []
    if os.name == 'nt':
        d = os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Recent')
        if os.path.isdir(d):
            out.append(('lnk', d))
    else:
        x = os.path.join(os.path.expanduser('~'), '.local', 'share', 'recently-used.xbel')
        if os.path.isfile(x):
            out.append(('xbel', x))
    return out


def parse_lnk_target(path):
    """Read the target path out of a Windows .lnk shortcut (binary parse; nothing is executed)."""
    import struct
    try:
        b = open(path, 'rb').read(65536)
        if len(b) < 0x4C or struct.unpack_from('<I', b, 0)[0] != 0x4C:
            return None
        flags = struct.unpack_from('<I', b, 0x14)[0]
        pos = 0x4C
        if flags & 1:  # has link target id list
            pos += 2 + struct.unpack_from('<H', b, pos)[0]
        if not flags & 2:  # no link info
            return None
        base = pos
        size, hsize, lflags = struct.unpack_from('<III', b, base)
        if not lflags & 1:
            return None
        if hsize >= 0x24:
            off = struct.unpack_from('<I', b, base + 0x1C)[0]
            if off:
                e = b.index(b'\x00\x00', base + off)
                e += (e - (base + off)) % 2
                return b[base + off:e].decode('utf-16-le')
        off = struct.unpack_from('<I', b, base + 0x10)[0]
        e = b.index(b'\x00', base + off)
        return b[base + off:e].decode('mbcs' if os.name == 'nt' else 'latin-1')
    except Exception:
        return None


_ICONS = None


def program_icons():
    """The one icon reader for this run (it remembers what it has read)."""
    global _ICONS
    if _ICONS is None:
        _ICONS = symbiote_icons.Icons(parse_lnk_target, symbiote_apps.start_menu_dirs)
    return _ICONS


def recent_opens(since, state):
    """Yield (absolute_path, time) for files the OS says were opened after `since`."""
    res = []
    for kind, src in recent_sources():
        if kind == 'lnk':
            try:
                entries = [e for e in os.scandir(src) if e.name.lower().endswith('.lnk')]
            except OSError:
                continue
            for e in entries:
                try:
                    mt = e.stat().st_mtime
                except OSError:
                    continue
                if mt <= since or state.get(e.path) == mt:
                    continue
                state[e.path] = mt
                tgt = parse_lnk_target(e.path)
                if tgt:
                    res.append((tgt, mt))
        else:
            try:
                import xml.etree.ElementTree as ET
                for bm in ET.parse(src).getroot().iter('bookmark'):
                    v = bm.get('visited') or bm.get('modified') or ''
                    t = datetime.datetime.strptime(v[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp()
                    href = urllib.parse.unquote(bm.get('href', ''))
                    if t > since and href.startswith('file://') and state.get(href) != t:
                        state[href] = t
                        res.append((href[7:], t))
            except Exception:
                continue
    return res



# ───────────────────────────── change notifications (D-19) ─────────────────────────────
# Windows can tell us when something in a folder changes, so nothing has to be rescanned while idle.
# We call ReadDirectoryChangesW directly (ctypes, built in; no extra library). The notification only
# WAKES the existing stability and batching logic: it never decides what changed, the scan still does.
def parse_notify_buffer(buf):
    """FILE_NOTIFY_INFORMATION records -> list of (action, path relative to the watched folder)."""
    import struct
    out, pos, n = [], 0, len(buf)
    while pos + 12 <= n:
        nxt, act, ln = struct.unpack_from('<III', buf, pos)
        out.append((act, bytes(buf[pos + 12:pos + 12 + ln]).decode('utf-16-le', 'replace')))
        if not nxt:
            break
        pos += nxt
    return out


def notify_relevant(name, cfg):
    """False for events inside ignored places (hidden folders, _symbiote, node_modules...) so they do not wake the watcher."""
    ign, part = cfg['ignore_patterns'], cfg['partial_patterns']
    for comp in name.replace('\\', '/').split('/'):
        if comp and match_any(comp, ign) and not match_any(comp, part):
            return False
    return True


class WinNotifier:
    FILTER = 0x01 | 0x02 | 0x08 | 0x10 | 0x40  # file name, folder name, size, last write, creation

    def __init__(self, path, on_event, on_fail):
        self.path, self.on_event, self.on_fail = path, on_event, on_fail
        self.closing, self.thread, self.handle, self.k = False, None, None, None
        self.armed = threading.Event()

    @staticmethod
    def supported(path):
        if os.name != 'nt':
            return False, 'change notifications are only built for Windows so far'
        try:
            import ctypes
            root = os.path.splitdrive(os.path.abspath(path))[0] + '\\'
            kind = ctypes.windll.kernel32.GetDriveTypeW(root)
            if kind in (2, 4):
                return False, 'this is a %s drive, where notifications are unreliable' % ('network' if kind == 4 else 'removable')
            return True, None
        except Exception as ex:
            return False, 'Windows interface not available (%s)' % ex

    def start(self):
        import ctypes
        from ctypes import wintypes
        k = self.k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        k.ReadDirectoryChangesW.restype = wintypes.BOOL
        k.ReadDirectoryChangesW.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID, wintypes.LPVOID]
        k.CancelIoEx.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        # list-directory access, share everything, open the directory itself (backup semantics)
        h = k.CreateFileW(self.path, 0x0001, 0x7, None, 3, 0x02000000, None)
        if h is None or h == ctypes.c_void_p(-1).value:
            raise OSError('could not open the folder for watching (error %d)' % ctypes.get_last_error())
        self.handle = h
        self.thread = threading.Thread(target=self._loop, name='notify', daemon=True)
        self.thread.start()
        # Windows only queues changes once the first ReadDirectoryChangesW call is made, so give the
        # thread a moment to get there. The start-up test below also retries, in case this is not enough.
        self.armed.wait(1.0)
        time.sleep(0.05)

    def _loop(self):
        import ctypes
        from ctypes import wintypes
        k, h = self.k, self.handle
        buf = ctypes.create_string_buffer(256 * 1024)
        ret = wintypes.DWORD(0)
        while not self.closing:
            self.armed.set()
            ok = k.ReadDirectoryChangesW(h, buf, len(buf), True, self.FILTER, ctypes.byref(ret), None, None)
            if self.closing:
                return
            if not ok:
                self.on_fail('Windows reported error %d' % ctypes.get_last_error())
                return
            if ret.value == 0:
                self.on_event(None)  # buffer overflowed: some events were lost, so ask for a full scan
                continue
            for _act, name in parse_notify_buffer(ctypes.string_at(buf, ret.value)):
                self.on_event(name)

    def close(self):
        self.closing = True
        if self.k and self.handle:
            try:
                self.k.CancelIoEx(self.handle, None)
                if self.thread:
                    self.thread.join(2)
                self.k.CloseHandle(self.handle)
            except Exception:
                pass
            self.handle = None


# ───────────────────────────── the daemon ─────────────────────────────
ALLOWED_ROOT_NAMES = ('/mnt', '/media', '/Volumes')


def browse_roots():
    home = os.path.expanduser('~')
    roots = [home]
    if os.name == 'nt':
        import string
        roots += [d + ':\\' for d in string.ascii_uppercase if os.path.exists(d + ':\\')]
    else:
        roots += [p for p in ALLOWED_ROOT_NAMES if os.path.isdir(p)]
    return [os.path.realpath(r) for r in roots]


def browse(path):
    roots = browse_roots()
    if not path:
        return {'path': '', 'parent': None, 'dirs': [{'name': r, 'path': r} for r in roots], 'roots': True}
    rp = os.path.realpath(path)
    if not any(rp == r or rp.startswith(r.rstrip(os.sep) + os.sep) for r in roots) or is_excluded(rp):
        raise PermissionError('That location is outside your home folder and drives.')
    out = []
    try:
        for e in sorted(os.scandir(rp), key=lambda e: e.name.lower()):
            if e.is_dir(follow_symlinks=False) and not e.name.startswith('.') and e.name.lower() not in EXCLUDE_DIRS:
                out.append({'name': e.name, 'path': e.path})
    except OSError as ex:
        raise PermissionError(str(ex))
    parent = os.path.dirname(rp) if rp not in roots else None
    return {'path': rp, 'parent': parent, 'dirs': out, 'roots': False}



_PS_PICKER = r"""
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class SymPick {
 [ComImport, Guid("DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7")] class FileOpenDialogRCW {}
 [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface IShellItem { void BindToHandler(IntPtr p, ref Guid b, ref Guid r, out IntPtr o); void GetParent(out IShellItem s); void GetDisplayName(uint n, [MarshalAs(UnmanagedType.LPWStr)] out string name); void GetAttributes(uint m, out uint a); void Compare(IShellItem s, uint h, out int o); }
 [ComImport, Guid("42f85136-db7e-439c-85f1-e4075d135fc8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface IFileOpenDialog {
  [PreserveSig] int Show(IntPtr hwnd);
  void SetFileTypes(uint c, IntPtr t); void SetFileTypeIndex(uint i); void GetFileTypeIndex(out uint i);
  void Advise(IntPtr p, out uint c); void Unadvise(uint c);
  void SetOptions(uint o); void GetOptions(out uint o);
  void SetDefaultFolder(IShellItem s); void SetFolder(IShellItem s); void GetFolder(out IShellItem s);
  void GetCurrentSelection(out IShellItem s);
  void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string n); void GetFileName([MarshalAs(UnmanagedType.LPWStr)] out string n);
  void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string t);
  void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string t); void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string t);
  void GetResult(out IShellItem s);
 }
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 public static string Pick(string title) {
  var d = (IFileOpenDialog)new FileOpenDialogRCW();
  uint o; d.GetOptions(out o); d.SetOptions(o | 0x20 | 0x40 | 0x800); // pick folders, file-system only, path must exist
  d.SetTitle(title); d.SetOkButtonLabel("Select folder");
  int hr = d.Show(GetForegroundWindow());
  if (hr == unchecked((int)0x800704C7)) return "";
  if (hr != 0) throw new Exception("dialog failed " + hr);
  IShellItem it; d.GetResult(out it); string path; it.GetDisplayName(0x80058000, out path); return path;
 }
}
'@
[Console]::Out.Write([SymPick]::Pick('Choose a folder for Symbiote to watch'))
"""

_PS_WINFORMS = r"""
Add-Type -AssemblyName System.Windows.Forms
$f = New-Object System.Windows.Forms.FolderBrowserDialog
$f.Description = 'Choose a folder for Symbiote to watch'
$o = New-Object System.Windows.Forms.Form; $o.TopMost = $true
if ($f.ShowDialog($o) -eq 'OK') { [Console]::Out.Write($f.SelectedPath) }
"""

def pick_folder_tk(outfile):
    """Runs in its own process (`symbiote_watch.py pick-folder <file>`): a Tk dialog, the answer written to <file>.
    A file, not stdout, because a program with no window has no stdout; and no `python -c`, because once bundled
    there is no separate python to ask."""
    import tkinter as tk
    from tkinter import filedialog
    r = tk.Tk()
    r.withdraw()
    r.attributes('-topmost', True)
    chosen = filedialog.askdirectory(title='Choose a folder for Symbiote to watch', mustexist=True) or ''
    with open(outfile, 'w', encoding='utf-8') as f:
        f.write(chosen)
    return 0


def _tk_attempt():
    import tempfile
    fd, out = tempfile.mkstemp(suffix='.pick')
    os.close(fd)
    return out, symbiote_supervisor.self_command('pick-folder', out)


def _run_picker(cmd, **kw):
    flags = 0x08000000 if os.name == 'nt' else 0  # CREATE_NO_WINDOW: no flashing console, dialog still shows
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, creationflags=flags, **kw)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def pick_folder_native():
    """Open the operating system's own folder dialog (the Explorer window you see in Save As).
    Returns (path or None, error text or None). path None with no error means the person cancelled."""
    attempts = []
    if os.name == 'nt':
        import tempfile
        fd, ps1 = tempfile.mkstemp(suffix='.ps1')
        with os.fdopen(fd, 'w', encoding='utf-8-sig') as f:
            f.write(_PS_PICKER)
        attempts.append(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-File', ps1])
        tk_out, tk_cmd = _tk_attempt()
        attempts.append(tk_cmd)
        fd2, ps2 = tempfile.mkstemp(suffix='.ps1')
        with os.fdopen(fd2, 'w', encoding='utf-8-sig') as f:
            f.write(_PS_WINFORMS)
        attempts.append(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-File', ps2])
    elif sys.platform == 'darwin':
        attempts.append(['osascript', '-e', 'POSIX path of (choose folder with prompt "Choose a folder for Symbiote to watch")'])
    else:
        attempts.append(['zenity', '--file-selection', '--directory', '--title=Choose a folder for Symbiote to watch'])
        attempts.append(['kdialog', '--getexistingdirectory', os.path.expanduser('~')])
        tk_out, tk_cmd = _tk_attempt()
        attempts.append(tk_cmd)
    last = 'No folder dialog is available on this computer.'
    for cmd in attempts:
        try:
            rc, out, err = _run_picker(cmd)
        except Exception as ex:
            last = str(ex)
            continue
        if 'pick-folder' in cmd:
            try:
                with open(cmd[-1], encoding='utf-8') as f:
                    out = f.read().strip()
            except OSError:
                out = ''
            try:
                os.remove(cmd[-1])
            except OSError:
                pass
        if rc == 0:
            if len(out) > 1:
                out = out.rstrip('/\\') if not (os.name == 'nt' and len(out) <= 3) else out
            return (out, None) if out and os.path.isdir(out) else (None, None)
        if rc == 1 and not err and 'zenity' in cmd[0]:
            return None, None  # zenity: cancelled
        last = err or ('dialog exited with code %s' % rc)
    return None, last


class Daemon:
    def __init__(self):
        os.makedirs(home_dir(), exist_ok=True)
        CFG()
        self.registry = Registry()
        self.places = {}
        self.token = secrets.token_urlsafe(24)
        self.port = None
        self.started = time.time()
        self.cand_cache = None
        self.front = self.input = self.device = self.cycle = self.programs = None
        self.recording = False

    def start_recording(self, extra_paths=()):
        """Everything that watches or records starts here, and only after the agreement is accepted (SH8b)."""
        if self.recording:
            return
        if not symbiote_paths.recording_allowed():
            symbiote_front.get_logger().info('the agreement is not accepted or setup is not finished yet; nothing is recorded')
            return
        self.recording = True
        log = symbiote_front.get_logger()
        self.start_places()
        try:
            self.front = symbiote_front.start(CFG)
        except Exception:
            log.exception('could not start front sampler')
        try:
            self.input = symbiote_input.start(CFG)
        except Exception:
            log.exception('could not start input listener')
        try:
            self.device = symbiote_device.start(CFG)
        except Exception:
            log.exception('could not start device reader')
        try:
            if self.front:
                self.programs = symbiote_procs.start(CFG, self.front)
        except Exception:
            log.exception('could not start the program watcher')
        try:
            checkin_code()
            import symbiote_cycle
            self.cycle = symbiote_cycle.start(CFG, symbiote_front.LOG_DIR)
        except Exception:
            log.exception('could not start the daily loop')
        for p in extra_paths:
            try:
                self.add_place(p)
            except Exception as ex:
                print('could not add %s: %s' % (p, ex))

    def start_places(self):
        for pid, meta in self.registry.data['places'].items():
            self.activate(meta)

    def activate(self, meta):
        if meta['id'] not in self.places:
            self.places[meta['id']] = Place(meta)
        if meta.get('status') != 'paused':
            self.places[meta['id']].start()

    def add_place(self, path, profile=None):
        if not os.path.isdir(path):
            raise FileNotFoundError('That folder does not exist.')
        rp = os.path.realpath(path)
        if is_excluded(rp) or rp in (os.path.sep,):
            raise PermissionError('System folders are not offered or watched.')
        meta = self.registry.add(rp, profile)
        self.cand_cache = None
        self.activate(meta)
        return self.places[meta['id']].public()

    def shutdown(self):
        for p in self.places.values():
            p.shutdown()


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = 'Symbiote/' + VERSION
    daemon = None

    def log_message(self, *a):
        pass

    def _send(self, code, obj=None, ctype='application/json', raw=None):
        body = raw if raw is not None else json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype + ('; charset=utf-8' if ctype.startswith('text') or ctype == 'application/json' else ''))
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        o = self.headers.get('Origin')
        if o and symbiote_browser.allowed_origin(o):
            self.send_header('Access-Control-Allow-Origin', o)
        self.end_headers()
        self.wfile.write(body)

    def _guard(self, q):
        d = self.daemon
        host = (self.headers.get('Host') or '').rsplit(':', 1)[0].strip('[]')
        if host not in ('127.0.0.1', 'localhost', '::1'):
            self._send(403, {'error': 'bad host'})
            return False
        origin = self.headers.get('Origin')
        if origin and origin not in ('http://127.0.0.1:%d' % d.port, 'http://localhost:%d' % d.port):
            # One exception: our own browser extension, and only for the two things it needs.
            p = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
            ok = symbiote_browser.allowed_origin(origin) and (self.command, p) in (
                ('GET', '/api/session'), ('POST', '/api/browser/tab'), ('OPTIONS', '/api/session'), ('OPTIONS', '/api/browser/tab'))
            if not ok:
                self._send(403, {'error': 'cross-origin requests are refused'})
                return False
        return True

    def _auth(self, q):
        tok = self.headers.get('X-Symbiote-Token') or (q.get('t') or [''])[0]
        if not secrets.compare_digest(tok, self.daemon.token):
            self._send(401, {'error': 'missing or wrong session token'})
            return False
        return True

    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 1 << 20:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b'{}')
        except ValueError:
            return {}

    def do_GET(self):
        self.route('GET')

    def do_POST(self):
        self.route('POST')

    def do_OPTIONS(self):
        # Only the browser extension's pre-check ever gets a yes (the guard refuses every other origin).
        if not self._guard({}):
            return
        o = self.headers.get('Origin')
        if not (o and symbiote_browser.allowed_origin(o)):
            return self._send(403, {'error': 'not allowed'})
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', o)
        self.send_header('Access-Control-Allow-Headers', 'X-Symbiote-Token, Content-Type')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_PATCH(self):
        self.route('PATCH')

    def do_DELETE(self):
        self.route('DELETE')

    def route(self, method):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        path = urllib.parse.unquote(u.path)
        if not self._guard(q):
            return
        d = self.daemon
        try:
            if method == 'GET' and path in ('/agreement', '/agreement.html'):
                with open(AGREEMENT_PAGE, 'rb') as f:
                    return self._send(200, ctype='text/html', raw=f.read())
            if method == 'GET' and path == '/icon.png':
                with open(os.path.join(HERE, 'assets', 'symbiote-icon-128.png'), 'rb') as f:
                    return self._send(200, ctype='image/png', raw=f.read())
            if method == 'GET' and path == '/favicon.ico':
                with open(os.path.join(HERE, 'assets', 'symbiote.ico'), 'rb') as f:
                    return self._send(200, ctype='image/x-icon', raw=f.read())
            if method == 'GET' and path in ('/', '/index.html', '/symbiote-brain.html', '/setup', '/setup.html', '/habits') \
                    and not symbiote_paths.agreement_accepted():
                self.send_response(302)          # nothing is shown or recorded until the agreement is accepted
                self.send_header('Location', '/agreement')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            if method == 'GET' and path in ('/', '/index.html', '/symbiote-brain.html'):
                with open(VIEWER, 'rb') as f:
                    return self._send(200, ctype='text/html', raw=f.read())
            if method == 'GET' and path in ('/setup', '/setup.html'):
                with open(SETUP_PAGE, 'rb') as f:
                    return self._send(200, ctype='text/html', raw=f.read())
            if method == 'GET' and path == '/habits':
                with open(HABITS_PAGE, 'rb') as f:
                    return self._send(200, ctype='text/html', raw=f.read())
            if method == 'GET' and path == '/vendor/three.min.js':
                with open(THREE, 'rb') as f:
                    return self._send(200, ctype='application/javascript', raw=f.read())
            if not path.startswith('/api/'):
                return self._send(404, {'error': 'not found'})
            if method == 'GET' and path == '/api/session':
                return self._send(200, {'token': d.token, 'version': VERSION})
            if not self._auth(q):
                return
            self.api(method, path, q)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except PermissionError as ex:
            self._send(403, {'error': str(ex)})
        except FileNotFoundError as ex:
            self._send(404, {'error': str(ex)})
        except Exception as ex:
            traceback.print_exc()
            symbiote_front.get_logger().exception('the page asked for something that failed: %s', self.path.split('?')[0])
            self._send(500, {'error': 'internal error: %s' % ex})

    def api(self, method, path, q):
        d = self.daemon
        g = lambda k, default=None: (q.get(k) or [default])[0]
        if method == 'GET' and path == '/api/health':
            return self._send(200, {'ok': True, 'version': VERSION, 'pid': os.getpid(), 'started': d.started, 'places': len(d.places),
                                    'model': {'used': False, 'note': 'No model is used in this milestone.'}})
        if method == 'GET' and path == '/api/config':
            return self._send(200, CFG())
        if method == 'GET' and path == '/api/agreement':
            return self._send(200, {'accepted': symbiote_paths.agreement_accepted(), 'version': symbiote_paths.AGREEMENT_VERSION})
        if method == 'POST' and path == '/api/agreement':
            b = self._body()
            if b.get('accept') is not True or b.get('version') != symbiote_paths.AGREEMENT_VERSION:
                return self._send(400, {'error': 'the agreement was not accepted'})
            symbiote_paths.accept_agreement(Clock.now())
            d.start_recording()
            return self._send(200, {'accepted': True})
        if not symbiote_paths.recording_allowed() and (method, path) in (('POST', '/api/browser/tab'), ('POST', '/api/places')):
            return self._send(403, {'error': 'the agreement has not been accepted or setup is not finished, so nothing is recorded'})
        if method == 'POST' and path == '/api/setup/finish':
            if not symbiote_paths.agreement_accepted():
                return self._send(403, {'error': 'the agreement has not been accepted'})
            first = not symbiote_paths.setup_done()
            symbiote_paths.finish_setup(Clock.now())
            d.start_recording()
            if first and CFG().get('mascot_enabled', True) and not os.environ.get('SYMBIOTE_NO_BROWSER'):
                symbiote_window.launch_mascot()              # it walks in now, not before
            return self._send(200, {'finished': True})
        if method == 'GET' and path == '/api/setup':
            K = checkin_code()
            return self._send(200, {'setup': K.load_setup(SETUP_FILE), 'kinds': list(K.KINDS),
                                    'places': sorted(p.path for p in d.places.values()),
                                    'names': {k: K.NAMES[k] for k in K.KINDS}, 'explain': {k: K.EXPLAIN[k] for k in K.KINDS}})
        if method == 'POST' and path == '/api/export':
            try:
                return self._send(200, symbiote_export.make_export(symbiote_paths.data_dir(), Clock.now()))
            except RuntimeError as ex:
                return self._send(500, {'error': str(ex)})
        if method == 'POST' and path == '/api/export/open':
            folder = symbiote_export.export_dir(symbiote_paths.data_dir())
            os.makedirs(folder, exist_ok=True)
            return self._send(200, {'opened': symbiote_export.open_folder(folder)})
        if method == 'GET' and path == '/api/habits':
            if not symbiote_paths.agreement_accepted():
                return self._send(403, {'error': 'the agreement has not been accepted'})
            checkin_code()
            import symbiote_habits
            return self._send(200, symbiote_habits.report(symbiote_paths.data_dir(), Clock.now()))
        if method == 'GET' and path == '/api/apps':
            res = symbiote_apps.program_list(os.path.join(symbiote_front.LOG_DIR, 'front.jsonl'), parse_lnk_target)
            res['icons'] = symbiote_icons.available()          # the page asks for real icons only where they can be read
            return self._send(200, res)
        if method == 'GET' and path == '/api/app-icon':
            png = program_icons().png(g('exe', ''))
            if png is None:
                raise FileNotFoundError('no icon for that program')
            return self._send(200, ctype='image/png', raw=png)
        if method == 'POST' and path == '/api/setup':
            K = checkin_code()
            return self._send(200, {'setup': K.save_setup(SETUP_FILE, self._body().get('setup'))})
        if method == 'POST' and path == '/api/browser/tab':
            rec = symbiote_browser.clean(self._body(), Clock.now())
            if rec is None:
                return self._send(400, {'error': 'unknown kind'})
            symbiote_browser.append(rec)
            return self._send(200, {'ok': True})
        if method == 'GET' and path == '/api/places':
            return self._send(200, {'places': [p.public() for p in d.places.values()], 'now': Clock.now()})
        if method == 'GET' and path == '/api/discover':
            if d.cand_cache is None or g('refresh'):
                d.cand_cache = discover(d.registry, CFG())
            return self._send(200, {'candidates': d.cand_cache})
        if method == 'POST' and path == '/api/discover/skip':
            d.registry.skip(self._body().get('path', ''))
            d.cand_cache = None
            return self._send(200, {'ok': True})
        if method == 'POST' and path == '/api/places':
            b = self._body()
            return self._send(200, d.add_place(b.get('path', ''), b.get('profile')))
        m = re.match(r'^/api/places/([0-9a-f]+)$', path)
        if m:
            pl = d.places.get(m.group(1))
            if not pl:
                raise FileNotFoundError('unknown place')
            if method == 'PATCH':
                b = self._body()
                if b.get('status') in ('paused', 'active'):
                    pl.meta['status'] = b['status']
                    d.registry.data['places'][pl.id]['status'] = b['status']
                    if b['status'] == 'paused':
                        pl.stop.set()
                    else:
                        pl.start()
                if b.get('profile') in ('generic', 'downloads'):
                    pl.profile = pl.meta['profile'] = d.registry.data['places'][pl.id]['profile'] = b['profile']
                d.registry.save()
                return self._send(200, pl.public())
            if method == 'DELETE':
                pl.shutdown()
                d.places.pop(pl.id, None)
                d.registry.data['places'].pop(pl.id, None)
                d.registry.save()
                d.cand_cache = None
                return self._send(200, {'ok': True, 'note': 'The place is no longer watched. Its memory is kept.'})
        if method == 'POST' and path == '/api/pick-folder':
            path_, err_ = pick_folder_native()
            return self._send(200, {'path': path_, 'error': err_, 'unavailable': bool(err_)})
        if method == 'GET' and path == '/api/browse':
            return self._send(200, browse(g('path', '')))
        if method == 'POST' and path == '/api/shutdown':
            symbiote_supervisor.request_stop(symbiote_paths.data_dir())      # a stop on purpose: the supervisor must not restart it
            self._send(200, {'ok': True})
            threading.Thread(target=lambda: (time.sleep(0.2), d.httpd.shutdown()), daemon=True).start()
            return
        m = re.match(r'^/api/p/([0-9a-f]+)/(\w[\w-]*)(?:/(\w+))?$', path)
        if m:
            pl = d.places.get(m.group(1))
            if not pl:
                raise FileNotFoundError('unknown place')
            what, sub = m.group(2), m.group(3)
            if method == 'GET' and what == 'graph':
                return self._send(200, pl.graph(float(g('skip_days', 0) or 0)))
            if method == 'GET' and what == 'stream':
                return self.stream(pl, int(g('since', 0) or 0))
            if method == 'GET' and what == 'report':
                if pl.profile != 'downloads':
                    return self._send(200, {'profile': pl.profile, 'report': None, 'status': pl.status,
                                            'message': 'This place uses the Generic profile; it has no report in this milestone. Open loops and heat apply.'})
                return self._send(200, {'profile': pl.profile, 'report': pl.report, 'status': pl.status})
            if method == 'GET' and what == 'loops':
                lp = pl.loops()
                return self._send(200, {'loops': lp[:CFG()['loops_shown']], 'total': len(lp), 'today': datetime.date.fromtimestamp(Clock.now()).isoformat()})
            if method == 'POST' and what == 'loops' and sub:
                b = self._body()
                return self._send(200, pl.loop_action(sub, b.get('action', 'done'), b.get('hours', 24)))
            if method == 'GET' and what == 'why':
                r = pl.why(g('id', ''))
                if r is None:
                    raise FileNotFoundError('unknown note')
                return self._send(200, r)
            if method == 'GET' and what == 'suggest':
                return self._send(200, {'chips': pl.suggest()})
            if method == 'POST' and what == 'ask':
                return self._send(200, pl.ask(self._body().get('q', '')))
            if method == 'POST' and what == 'open':
                r = pl.open_node(self._body().get('id', ''))
                if r is None:
                    raise FileNotFoundError('That item cannot be opened (a folder, or unknown).')
                return self._send(200, r)
            if method == 'POST' and what == 'launch':
                r = pl.launch_node(self._body().get('id', ''))
                if r is None:
                    raise FileNotFoundError('That file cannot be opened (a folder, moved or unknown).')
                return self._send(200, r)
            if method == 'POST' and what == 'forget':
                return self._send(200, pl.forget())
        self._send(404, {'error': 'not found'})

    def stream(self, pl, since):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'keep-alive')
        self.end_headers()
        q = []
        with pl.lock:
            backlog = [m for m in pl.ring if m['seq'] > since]
            pl.subs.append(q)
        try:
            def send(m):
                self.wfile.write(('id: %d\nevent: %s\ndata: %s\n\n' % (m['seq'], m['type'], json.dumps(m['data'], ensure_ascii=False))).encode('utf-8'))
            self.wfile.write(b'retry: 2000\n\n')
            for m in backlog:
                send(m)
            self.wfile.flush()
            idle = 0.0
            while True:
                if q:
                    while q:
                        send(q.pop(0))
                    self.wfile.flush()
                    idle = 0.0
                else:
                    time.sleep(0.15)
                    idle += 0.15
                    if idle >= 15:
                        self.wfile.write(b': keep-alive\n\n')
                        self.wfile.flush()
                        idle = 0.0
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            with pl.lock:
                if q in pl.subs:
                    pl.subs.remove(q)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    # Windows: reuse would let another program share our port, so keep it off there.
    # Linux/macOS: reuse only skips TIME_WAIT leftovers and is safe (fixes 'no free port' on repeat runs).
    allow_reuse_address = (os.name != 'nt')


def make_server(daemon, port):
    for p in range(port, port + 20):
        try:
            Handler.daemon = daemon
            srv = Server(('127.0.0.1', p), Handler)
            daemon.port, daemon.httpd = p, srv
            return srv
        except OSError:
            continue
    raise OSError('no free port near %d' % port)


def session_path():
    return os.path.join(home_dir(), 'session.json')


def read_session():
    try:
        with open(session_path(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def api_call(sess, path, method='GET', body=None, timeout=3):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (sess['port'], path), method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'X-Symbiote-Token': sess['token'], 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def daemon_alive():
    s = read_session()
    if not s:
        return None
    try:
        api_call(s, '/api/health')
        return s
    except Exception:
        return None


def serve(foreground=True, extra_paths=()):
    symbiote_paths.migrate_legacy()      # SH8: move data an older version left beside the program
    symbiote_front.log_uncaught('watcher')
    d = Daemon()
    srv = make_server(d, int(os.environ.get('PORT') or CFG()['port']))
    atomic_write(session_path(), json.dumps({'port': d.port, 'token': d.token, 'pid': os.getpid(), 'version': VERSION}))
    d.start_recording(extra_paths)
    print('Symbiote %s listening on http://127.0.0.1:%d/ (home: %s)' % (VERSION, d.port, home_dir()), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for part in ('input', 'device', 'cycle', 'programs'):
            try:
                getattr(d, part).close()
            except Exception:
                pass
        d.shutdown()
        try:
            os.remove(session_path())
        except OSError:
            pass


def start_background():
    s = daemon_alive()
    if s:
        return s
    try:
        os.remove(session_path())
    except OSError:
        pass
    os.makedirs(home_dir(), exist_ok=True)
    log = open(os.path.join(home_dir(), 'daemon.log'), 'a')
    kw = {}
    if os.name == 'nt':
        # a console that exists but is hidden: with no console at all (DETACHED_PROCESS) a child Python can open a visible one
        kw['creationflags'] = symbiote_supervisor.CREATE_NO_WINDOW | 0x00000200       # CREATE_NEW_PROCESS_GROUP
    else:
        kw['start_new_session'] = True
    symbiote_supervisor.clear_stop(symbiote_paths.data_dir())
    subprocess.Popen(symbiote_supervisor.self_command('run'), stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=os.getcwd(), **kw)
    for _ in range(60):
        time.sleep(0.25)
        s = daemon_alive()
        if s:
            return s
    st = symbiote_supervisor.read_status(symbiote_paths.data_dir()) or {}
    raise RuntimeError(st.get('message') or ('Symbiote did not start; see %s' % os.path.join(home_dir(), 'daemon.log')))


def viewer_url(s):
    return 'http://127.0.0.1:%d/' % s['port']


def cmd_today(show_all=False):
    """Works with or without the daemon: reads the saved memory directly."""
    reg = Registry()
    shown = 0
    for pid, meta in reg.data['places'].items():
        if meta['profile'] == 'downloads' and not show_all:
            continue
        pl = Place(meta)
        pl.load()
        lp = pl.loops()
        if not lp:
            continue
        print('%s' % meta['name'])
        for l in lp[:CFG()['loops_shown']]:
            if l['days_overdue'] is not None and l['days_overdue'] > 0:
                when = '%d days overdue (due %s)' % (l['days_overdue'], datetime.date.fromisoformat(l['due']).strftime('%d %b'))
            elif l['due']:
                when = 'due %s' % l['due']
            else:
                when = 'open question' if l['kind'] == 'question' else 'open item'
            print('  - %s: %s  [%s, line %d]' % (l['text'], when, l['source']['name'], l['source']['line']))
            if l['also_in']:
                print('      also in: ' + ', '.join('%s (line %d)' % (a['path'], a['line']) for a in l['also_in']))
            shown += 1
    if not shown:
        print('No open loops found (or no places are being watched yet).')



def cmd_bench():
    """Measure what polling costs and what notifications cost, so the choice is confirmed with numbers."""
    import tempfile, shutil
    N = 5000
    d = tempfile.mkdtemp(prefix='symbiote-bench-')
    try:
        for i in range(N):
            with open(os.path.join(d, 'f%05d.txt' % i), 'w') as f:
                f.write('x')
        cfg = CFG()
        t, c = time.perf_counter(), time.process_time()
        for _ in range(5):
            scan_tree(d, cfg)
        wall, cpu = (time.perf_counter() - t) / 5, (time.process_time() - c) / 5
        print('POLLING: one rescan of %d files takes %.0f ms (%.0f ms of CPU).' % (N, wall * 1000, cpu * 1000))
        print('         At one rescan per second that is about %.1f%% of one CPU core, all day, even when nothing changes.' % (cpu * 100))
        if os.name != 'nt':
            print('NOTIFICATIONS: skipped (Windows only so far).')
            return
        ev = [0]
        wn = WinNotifier(d, lambda name: ev.__setitem__(0, ev[0] + 1), lambda why: print('notifier failed:', why))
        wn.start()
        time.sleep(0.5)
        c = time.process_time()
        time.sleep(5)
        print('NOTIFICATIONS: idle for 5 s used %.0f ms of CPU (polling would have used about %.0f ms).' % ((time.process_time() - c) * 1000, cpu * 5000))
        ev[0], c, t = 0, time.process_time(), time.perf_counter()
        for i in range(N):
            with open(os.path.join(d, 'g%05d.txt' % i), 'w') as f:
                f.write('y')
        last, quiet = -1, 0
        while quiet < 3:
            time.sleep(0.3)
            quiet = quiet + 1 if ev[0] == last else 0
            last = ev[0]
        print('NOTIFICATIONS: %d files created -> %d events, %.0f ms of CPU (includes writing the files), %.1f s elapsed.' % (N, ev[0], (time.process_time() - c) * 1000, time.perf_counter() - t))
        wn.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main(argv):
    symbiote_supervisor.quiet_streams()          # no window means no stdout; print() must not crash us
    cmd = argv[0] if argv else ''
    if cmd == 'run':
        return symbiote_supervisor.run_watcher()
    if cmd == 'window':
        return symbiote_window.show(argv[1] if len(argv) > 1 else '', start_background)
    if cmd == 'mascot':
        import symbiote_mascot
        return symbiote_mascot.main()
    if cmd == 'pick-folder' and len(argv) > 1:
        return pick_folder_tk(argv[1])
    if cmd == 'serve':
        return serve(True)
    if cmd == 'bench':
        return cmd_bench()
    if cmd == 'today':
        return cmd_today('--all' in argv)
    if cmd == 'status':
        s = daemon_alive()
        print('running on %s' % viewer_url(s) if s else 'not running. Start it with: python symbiote_watch.py')
        if s:
            for p in api_call(s, '/api/places')['places']:
                dt = p.get('detect') or {}
                mode = dt.get('mode', '?') + (' (%s)' % dt['reason'] if dt.get('reason') else '')
                print('  %s  [%s]  %s  |  detecting changes: %s' % (p['name'], p['profile'], p['status']['message'], mode))
        return
    if cmd == 'stop':
        symbiote_supervisor.request_stop(symbiote_paths.data_dir())      # also stops a supervisor that is waiting to restart it
        symbiote_window.close_mascot()
        s = daemon_alive()
        if s:
            api_call(s, '/api/shutdown', 'POST', {})
            print('stopped')
        else:
            print('not running')
        return
    if cmd in ('places', 'discover'):
        s = start_background()
        if cmd == 'places':
            for p in api_call(s, '/api/places')['places']:
                print('%s  %s  [%s]' % (p['id'], p['path'], p['profile']))
        else:
            for c in api_call(s, '/api/discover?refresh=1', timeout=15)['candidates']:
                print('%s  [%s]  %s' % (c['path'], c['profile'], c['reason']))
        return
    paths = [a for a in argv if not a.startswith('-')]
    s = start_background()
    accepted = symbiote_paths.agreement_accepted()
    ready = symbiote_paths.recording_allowed()
    for p in paths:
        if ready and os.path.isdir(p):
            api_call(s, '/api/places', 'POST', {'path': os.path.abspath(p)})
    page = 'agreement' if not accepted else ('' if ready else 'setup')
    url = viewer_url(s) + page
    if not accepted:
        print('Read and accept the agreement first. Nothing is recorded until you do.')
    elif not ready:
        print('Finish the setup first. Nothing is recorded until you do.')
    print('Symbiote is running in the background.\nOpen %s' % url)
    if not os.environ.get('SYMBIOTE_NO_BROWSER'):
        if ready and CFG().get('mascot_enabled', True):
            symbiote_window.launch_mascot()                  # a second one closes itself; before setup is finished there is none
        symbiote_window.launch(page)


if __name__ == '__main__':
    main(sys.argv[1:])
