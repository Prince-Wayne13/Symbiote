"""The file side of the guess (GU1): what is known about the file in front, using only what happened BEFORE that minute,
so the file you are working on now cannot make itself look important.

For each watched folder it replays that folder's events.jsonl in time order into Algos (symbiote_algos.TensorMemory)
and answers, for one file at one minute:
  hot         it is one of your HOT_TOP hottest files, with at least HOT_MIN heat
  loop        it has an open loop (an unticked task, TODO, ??? ...) that you have not marked done
  group       how many files are tied to it (edited or opened together at least about twice)
  study       it sits in one of the study folders from setup (None when you named none)
  group_study share of that group that sits in a study folder (None when you named none)

Queries must come in time order. Every number here is a starting guess.
"""
import os, re, json, math, hashlib, logging

HOT_TOP = 5
HOT_MIN = 2.0            # about two saves, or three opens, recently
GROUP_MIN = 0.6          # Hebbian link weight: one co-change gives 0.4, two give 0.64
NOT_YOU = ('scan', 'index', 'sync', 'push', 'download')     # a first scan or a sync burst is not you using a file


def norm(p):
    return str(p or '').replace('\\', '/').rstrip('/').lower()


def in_folders(full, folders):
    """True when `full` (a file path) is inside one of `folders`. A folder may be a full path ('C:/Users/me/School')
    or just a name ('School'), which matches a folder of that name anywhere in the path."""
    f = norm(full)
    for raw in folders or ():
        d = norm(raw)
        if not d:
            continue
        if '/' in d or d.endswith(':'):
            if f.startswith(d + '/'):
                return True
        elif d in f.split('/')[:-1]:
            return True
    return False


def loop_key(text, due):
    """Same key as the watcher uses for 'done' and 'snooze' (symbiote_watch.loop_key)."""
    n = re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).strip()
    return hashlib.sha1((n + '|' + (due or '')).encode()).hexdigest()[:12]


def place_roots(home):
    """{place id: folder path} from the watcher's registry.json. Empty when it cannot be read."""
    try:
        with open(os.path.join(home, 'registry.json'), encoding='utf-8') as f:
            places = json.load(f).get('places', {})
        return {pid: v.get('path', '') for pid, v in places.items() if isinstance(v, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


class _Place:
    def __init__(self, events):
        import symbiote_algos as sa
        self.events, self.i = events, 0
        self.mem = sa.TensorMemory()
        self.loops, self.closed = {}, {}

    def advance(self, t):
        """Apply every event that happened before t."""
        ev = self.events
        while self.i < len(ev) and ev[self.i].get('t', 0) < t:
            e = ev[self.i]
            self.i += 1
            ty, path = e.get('type'), e.get('path')
            if ty == 'index' and path:
                self.loops[path] = [loop_key(l.get('text'), l.get('due')) for l in e.get('loops') or [] if isinstance(l, dict)]
                continue
            if ty == 'loop_action':
                until = float('inf') if e.get('action') == 'done' else (e.get('until') or 0)
                self.closed[e.get('key')] = until
                continue
            if ty == 'rename' and e.get('from') in self.loops:
                self.loops[path] = self.loops.pop(e['from'])
                continue
            if ty == 'delete':
                self.loops.pop(path, None)
            if e.get('k', 'f') != 'f' or e.get('src') in NOT_YOU or e.get('base'):
                continue
            self.mem.apply(e)

    def hot_set(self, t):
        import numpy as np
        m = self.mem
        n = m.n
        if not n:
            return set()
        heat = m.X[:n, 0] * np.exp(-np.maximum(0.0, t - m.ht[:n]) / (m.tau * 86400.0))
        return {m.paths[i] for i in np.argsort(-heat)[:HOT_TOP] if heat[i] >= HOT_MIN}

    def group(self, rel):
        m = self.mem
        i = m.idx.get(rel)
        if i is None:
            return []
        row = m.A[i, :m.n]
        return [m.paths[j] for j in range(m.n) if j != i and row[j] >= GROUP_MIN]


class FileFacts:
    def __init__(self, event_files, roots=None, study_folders=(), lg=None):
        """event_files: paths of events.jsonl, one per place (the parent folder's name is the place id)."""
        self.lg = lg or logging.getLogger('symbiote_measure')
        self.roots, self.study = roots or {}, list(study_folders or ())
        self.places = {}
        for path in event_files:
            pid = os.path.basename(os.path.dirname(path))
            try:
                evs = []
                with open(path, encoding='utf-8') as f:
                    for ln in f:
                        try:
                            e = json.loads(ln)
                        except ValueError:
                            continue
                        if isinstance(e, dict) and isinstance(e.get('t'), (int, float)):
                            evs.append(e)
                self.places[pid] = _Place(sorted(evs, key=lambda e: e['t']))
            except Exception:
                self.lg.exception('file facts: could not read %s', path)

    def is_study(self, key):
        """key = '<place id>:<path inside the folder>'. None when no study folder is set."""
        if not self.study:
            return None
        pid, _, rel = key.partition(':')
        root = self.roots.get(pid)
        return in_folders((root.rstrip('/\\') + '/' + rel) if root else rel, self.study)

    def at(self, key, t):
        """Facts for the file `key` as things stood at time t, or None when its place was not read."""
        pid, _, rel = (key or '').partition(':')
        p = self.places.get(pid)
        if p is None:
            return None
        try:
            p.advance(t)
            group = p.group(rel)
            gs = None
            if self.study and group:
                gs = round(sum(1 for r in group + [rel] if self.is_study(pid + ':' + r)) / (len(group) + 1.0), 3)
            return {'hot': rel in p.hot_set(t), 'group': len(group), 'group_study': gs,
                    'loop': any(p.closed.get(k, 0) <= t for k in p.loops.get(rel, ())),
                    'study': self.is_study(key)}
        except Exception:
            self.lg.exception('file facts failed for %s', key)
            return None
