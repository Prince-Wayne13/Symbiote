"""Stage B, MEASURE (DC2b). Reads front.jsonl, browser_tabs.jsonl, input.jsonl and the watcher's events.jsonl (file opens and edits) and writes the time table:
one row per 5 minutes, holding five 1-minute slots (R-2). Each number carries how many lines are behind it.

    python learning/symbiote_measure.py [data_dir] [--out time_table.jsonl] [--since EPOCH]

data_dir is the folder holding front.jsonl and browser_tabs.jsonl (default: the repo folder).
Rebuilds the whole table each run (R-4). Problems go to symbiote_data.log in data_dir and are also printed.
Rules (5.16, stage B): a line holds until the next line but at most `hold` seconds; Symbiote's own page is
ignored; a leading "(52) " is stripped from titles; identical consecutive lines are one stretch; layout
'unknown' adds nothing to split seconds; browser seconds count only while a browser is the front program
(when front data exists for that moment).
"""
import os, sys, re, json, time, argparse, logging
from collections import defaultdict, Counter

HOLD = 90
BROWSERS = {'chrome.exe', 'msedge.exe', 'brave.exe', 'opera.exe', 'vivaldi.exe', 'firefox.exe', 'chromium.exe'}
OWN = ('127.0.0.1', 'localhost')
OWN_TITLES = ('Symbiote \u00b7 ', 'Symbiote setup', 'Symbiote: before you start',      # Symbiote's own pages and window
              'Choose a folder for Symbiote')                                  # and its folder dialog
LOCKED = {'lockapp.exe'}                                                       # the lock screen counts as away
INPUT_NUMS = ('typing_keys', 'backspaces', 'auto_repeat', 'mouse_px', 'moves', 'double_clicks', 'rage_clicks', 'drags',
              'scroll_events', 'notches_down', 'notches_up', 'hscroll_events', 'ctrl_wheel')
FILE_ACTS = ('create', 'modify', 'delete', 'rename', 'open')   # file events from the watcher (events.jsonl)
BASELINE_SRC = ('scan', 'index')                               # the first scan and indexing are not you doing something
USER_SRC = (None, 'edit')                                      # sync, push and download bursts are counted apart
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import title_words as tw
import symbiote_filefacts as ff
import symbiote_checkin as ck
TITLE_COUNTS = ('resting_strong', 'resting_weak', 'learning_strong', 'learning_weak', 'address')   # match groups kept per slot (R-18)
KINDS = ('pdf', 'video', 'ai_chat', 'docs', 'mail', 'social', 'code', 'search', 'other')


def log_for(d):
    lg = logging.getLogger('symbiote_measure')
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        try:
            h = logging.FileHandler(os.path.join(d, 'symbiote_data.log'), encoding='utf-8')
            h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s measure: %(message)s'))
            lg.addHandler(h)
        except OSError:
            pass
    return lg


_MISSING_SAID = set()


def read_lines(path, lg):
    out, bad = [], 0
    if not os.path.exists(path):
        if path not in _MISSING_SAID:             # once per run of the program, not every few minutes
            _MISSING_SAID.add(path)
            lg.warning('missing %s', path)
        return out
    with open(path, encoding='utf-8') as f:
        for ln in f:
            try:
                r = json.loads(ln)
                if isinstance(r, dict) and isinstance(r.get('t'), (int, float)):
                    out.append(r)
                else:
                    bad += 1
            except ValueError:
                bad += 1
    if bad:
        lg.warning('%s: %d unreadable lines skipped', path, bad)
    return sorted(out, key=lambda r: r['t'])


def intervals(lines, hold=HOLD):
    """[(start, end, line)] where each line lasts until the next one, at most `hold` seconds."""
    res = []
    for i, r in enumerate(lines):
        end = lines[i + 1]['t'] if i + 1 < len(lines) else r['t'] + hold
        res.append((r['t'], min(end, r['t'] + hold), r))
    return res


def clean_title(t):
    return re.sub(r'^\(\d+\)\s*', '', t or '')


def own_page(r):
    return (r.get('domain') or '') in OWN


def stretch_key(r):
    return (r.get('url') or r.get('domain') or '', clean_title(r.get('title')), r.get('playing'), r.get('layout'))


def home_dir():
    return os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')


def find_events():
    """Every watched folder keeps its own events.jsonl under <home>/places/<id>/."""
    base = os.path.join(home_dir(), 'places')
    try:
        return sorted(os.path.join(base, d, 'events.jsonl') for d in os.listdir(base)
                      if os.path.exists(os.path.join(base, d, 'events.jsonl')))
    except OSError:
        return []


def read_events(paths, lg=None):
    """Returns (names, acts). names: lower-case file name -> (key, t) of its latest event (all events, the baseline
    scan included, so a title can be matched to a file). acts: your file events [(t, key, type, src)].
    key = '<place id>:<path inside the folder>'."""
    names, acts = {}, []
    for path in paths:
        pid = os.path.basename(os.path.dirname(path))
        for r in read_lines(path, lg or logging.getLogger('symbiote_measure')):
            if r.get('type') not in FILE_ACTS or not r.get('path') or r.get('k', 'f') != 'f':
                continue
            key = '%s:%s' % (pid, r['path'])
            nm = os.path.basename(r['path']).lower()
            if len(nm) >= 5 and (nm not in names or r['t'] >= names[nm][1]):
                names[nm] = (key, r['t'])
            if r.get('src') not in BASELINE_SRC and not r.get('base'):
                acts.append((r['t'], key, r['type'], r.get('src')))
    return names, acts


def file_in_front(title, names):
    """The file whose name appears in the window title (the longest name wins), else None."""
    t = (title or '').lower()
    best = None
    for nm, (key, _) in names.items():
        if nm in t and (best is None or len(nm) > len(best[0])):
            best = (nm, key)
    return best[1] if best else None


def tmatch(r, words=None):
    """Title-word facts for one browser line (learning/title_words.py). Pages Symbiote does not read a title for give None."""
    if not (r.get('title') or r.get('url')):
        return None
    return tw.match(clean_title(r.get('title')), r.get('url') or '', words)


def slot_of(t):
    return int(t // 60) * 60


def build(front, tabs, lg=None, inp=(), files=None, dev=(), words=None):
    """Returns {minute_start: slot dict}."""
    slots = defaultdict(lambda: {'front_secs': Counter(), 'away_secs': 0.0, 'front_n': 0, 'switches': 0,
                                  'b_kind': Counter(), 'b_play': 0.0, 'b_split': 0.0, 'b_unknown': 0.0,
                                  'b_domain': Counter(), 'b_tag': Counter(), 'b_browser': Counter(),
                                  'b_other_pane': Counter(), 'page_changes': 0, 'b_n': 0,
                                  'in_n': 0, 'in_secs': 0.0, 'in_keys': Counter(), 'in_shortcuts': Counter(),
                                  'in_clicks': Counter(), 'in_num': Counter(),
                                  'f_acts': Counter(), 'f_other': 0, 'f_keys': Counter(), 'f_front': Counter(),
                                  'd_n': 0, 'd_secs': 0.0, 'd_sound_n': 0, 'd_sound': 0.0, 'd_sound_prog': Counter(),
                                  'd_locked': 0.0, 'd_plugged': None, 'd_battery': None,
                                  't_secs': Counter(), 't_match': Counter(), 't_video_nomatch': 0.0,
                                  't_silenced': Counter(), 't_lean': Counter()})
    fi = intervals(front)
    # front seconds, and a per-second map of "which exe is in front" so browser seconds can be checked
    exe_at = {}
    names, acts = files if files else ({}, [])
    for a, b, r in fi:
        fk = None if (r.get('away') or r.get('exe') in LOCKED or (r.get('title') or '').startswith(OWN_TITLES)) \
            else file_in_front(r.get('title'), names)
        s = int(a)
        while s < b:
            lo, hi = max(a, s), min(b, s + 1)
            w = hi - lo
            if w > 0:
                sl = slots[slot_of(s)]
                if r.get('away') or r.get('exe') in LOCKED:
                    sl['away_secs'] += w
                elif (r.get('title') or '').startswith(OWN_TITLES):
                    sl['front_secs']['(symbiote)'] += w
                else:
                    sl['front_secs'][r.get('exe') or '(none)'] += w
                    if fk:
                        sl['f_front'][fk] += w
                exe_at[s] = r.get('exe') or ''
            s += 1
    prev = None
    for r in front:
        sl = slots[slot_of(r['t'])]
        sl['front_n'] += 1
        if prev is not None and (r.get('exe'), r.get('away')) != (prev.get('exe'), prev.get('away')) and not r.get('away') and r.get('exe') not in LOCKED:
            sl['switches'] += 1
        prev = r
    kept = [r for r in tabs if not own_page(r)]
    dropped = len(tabs) - len(kept)
    if dropped and lg:
        lg.info('ignored %d lines from Symbiote\'s own page', dropped)
    ti = intervals(kept)
    last_key = None
    for a, b, r in ti:
        k = stretch_key(r)
        sl0 = slots[slot_of(a)]
        sl0['b_n'] += 1
        if last_key is not None and k[:2] != last_key[:2]:
            sl0['page_changes'] += 1
        last_key = k
        s = int(a)
        while s < b:
            lo, hi = max(a, s), min(b, s + 1)
            w = hi - lo
            if w > 0:
                if exe_at and s in exe_at and exe_at[s] not in BROWSERS:
                    s += 1
                    continue
                sl = slots[slot_of(s)]
                sl['b_kind'][r.get('kind', 'other')] += w
                tm = tmatch(r, words)
                if tm:
                    for g in TITLE_COUNTS:
                        if tm[g]:
                            sl['t_secs'][g] += w
                            for ph in tm[g]:
                                sl['t_match'][ph] += w
                    if tm['silenced']:
                        sl['t_silenced'][tm['silenced']] += w
                    if tm['lean'] != 'none':
                        sl['t_lean'][tm['lean']] += w
                    if r.get('kind') == 'video' and tm['lean'] == 'none' and not tm['silenced']:
                        sl['t_video_nomatch'] += w       # a video that matched nothing: the misses to read (R-18)
                if r.get('playing'):
                    sl['b_play'] += w
                lay = r.get('layout')
                if lay == 'split':
                    sl['b_split'] += w
                    for o in r.get('others') or []:
                        sl['b_other_pane'][o.get('kind', 'other')] += w
                elif lay == 'unknown':
                    sl['b_unknown'] += w
                if r.get('domain'):
                    sl['b_domain'][r['domain']] += w
                if r.get('tag'):
                    sl['b_tag'][r['tag']] += w
                sl['b_browser'][r.get('browser', 'other')] += w
            s += 1
    for t, key, ty, src in acts:        # events.jsonl: your file opens and edits
        sl = slots[slot_of(t)]
        if src in USER_SRC:
            sl['f_acts'][ty] += 1
            sl['f_keys'][key] += 1
        else:
            sl['f_other'] += 1
    for r in dev:                       # device.jsonl: one line per clock minute, t = start of the minute
        sl = slots[slot_of(r['t'])]
        sl['d_n'] += 1
        sl['d_secs'] += float(r.get('seconds') or 0)
        if r.get('sound_known') and r.get('sound_secs') is not None:
            sl['d_sound_n'] += 1
            sl['d_sound'] += float(r['sound_secs'])
            for k, v in (r.get('sound_programs') or {}).items():
                sl['d_sound_prog'][k] += float(v or 0)
        sl['d_locked'] += float(r.get('locked_secs') or 0)
        if r.get('plugged_in') is not None:
            sl['d_plugged'] = bool(r['plugged_in'])
        if r.get('battery_percent') is not None:
            sl['d_battery'] = r['battery_percent']
    for r in inp:                       # input.jsonl: one line per clock minute (symbiote_input.py)
        sl = slots[slot_of(r['t'])]
        sl['in_n'] += 1
        sl['in_secs'] += float(r.get('seconds') or 0)
        sl['in_keys'].update(r.get('keys') or {})
        sl['in_shortcuts'].update(r.get('shortcuts') or {})
        sl['in_clicks'].update(r.get('clicks') or {})
        for k in INPUT_NUMS:
            sl['in_num'][k] += r.get(k) or 0
    return slots


def top(c):
    return c.most_common(1)[0][0] if c else None


def input_out(sl):
    d = {k: round(sl['in_num'][k], 1) for k in INPUT_NUMS}
    d.update(seconds=round(sl['in_secs'], 1), keys=dict(sl['in_keys']), shortcuts=dict(sl['in_shortcuts']),
             clicks=dict(sl['in_clicks']))
    return d


def files_out(sl):
    return {'acts': dict(sl['f_acts']), 'files_touched': len(sl['f_keys']), 'top_file': top(sl['f_keys']),
            'other_source_events': sl['f_other'],            # sync, push and download bursts, kept apart from your edits
            'front_file_secs': {k: round(v, 1) for k, v in sl['f_front'].items()},
            'front_file': top(sl['f_front'])}                # the file whose name was in the window title


def device_out(sl):
    # sound None = the sound reader was not available that minute (not the same as silence)
    return {'n': sl['d_n'], 'seconds': round(sl['d_secs'], 1),
            'sound_secs': round(sl['d_sound'], 1) if sl['d_sound_n'] else None,
            'sound_programs': {k: round(v, 1) for k, v in sl['d_sound_prog'].items()},
            'locked_secs': round(sl['d_locked'], 1), 'plugged_in': sl['d_plugged'], 'battery_percent': sl['d_battery']}


def title_out(sl, version):
    return {'list_version': version, 'secs': {k: round(v, 1) for k, v in sl['t_secs'].items()},
            'matched': {k: round(v, 1) for k, v in sl['t_match'].items()},
            'lean_secs': {k: round(v, 1) for k, v in sl['t_lean'].items()},
            'silenced_secs': {k: round(v, 1) for k, v in sl['t_silenced'].items()},
            'video_no_match_secs': round(sl['t_video_nomatch'], 1)}


def add_file_facts(table, facts, study):
    """Put what is known about the file in front (and whether you touched a study file) into each slot's files block.
    Slots are visited in time order because the facts replay history forward (symbiote_filefacts)."""
    for row in table:
        for m in sorted(row['slots'], key=int):
            f = row['slots'][m].get('files')
            if f is None:
                continue
            t = row['t'] + int(m) * 60
            f['front_facts'] = facts.at(f['front_file'], t) if f.get('front_file') else None
            touched = [k for k in (f.get('front_file'), f.get('top_file')) if k]
            f['study'] = any(facts.is_study(k) for k in touched) if (study and touched) else None
    return table


def build_table(data_dir, since=0, events=None, lg=None):
    """Read the raw files in data_dir and return (table rows, front lines, counts). Writes nothing."""
    lg = lg or log_for(data_dir)
    pick = lambda name: [r for r in read_lines(os.path.join(data_dir, name), lg) if r['t'] >= since]
    front, tabs, inp = pick('front.jsonl'), pick('browser_tabs.jsonl'), pick('input.jsonl')
    dev = pick('device.jsonl') if os.path.exists(os.path.join(data_dir, 'device.jsonl')) else []
    words = tw.load_words()
    ev_paths = events if events is not None else find_events()
    names, acts = read_events(ev_paths, lg)
    acts = [x for x in acts if x[0] >= since]
    table = rows(build(front, tabs, lg, inp, (names, acts), dev, words), files_read=bool(ev_paths), dev_read=bool(dev), version=words['version'])
    if ev_paths:
        study = ck.load_setup(os.path.join(data_dir, 'setup.json')).get('study_folders') or []
        try:
            add_file_facts(table, ff.FileFacts(ev_paths, ff.place_roots(home_dir()), study, lg), study)
        except Exception:                      # the table is still good without the file facts
            lg.exception('file facts failed; the time table is written without them')
    counts = (len(front), len(tabs), len(inp), len(dev), len(acts), len(ev_paths))
    return table, front, counts


def slot_out(sl, files_read=False, dev_read=False, version=None):
    return {
        'front_n': sl['front_n'], 'front_top': top(sl['front_secs']),
        'front_secs': {k: round(v, 1) for k, v in sl['front_secs'].items()},
        'away_secs': round(sl['away_secs'], 1), 'switches': sl['switches'],
        'browser_n': sl['b_n'], 'page_changes': sl['page_changes'],
        'page_kind_secs': {k: round(v, 1) for k, v in sl['b_kind'].items()},
        'playing_secs': round(sl['b_play'], 1), 'split_secs': round(sl['b_split'], 1),
        'layout_unknown_secs': round(sl['b_unknown'], 1),
        'other_pane_secs': {k: round(v, 1) for k, v in sl['b_other_pane'].items()},
        'top_site': top(sl['b_domain']), 'top_tag': top(sl['b_tag']), 'browser': top(sl['b_browser']),
        'input_n': sl['in_n'],          # 0 lines = no data (None below), which is different from zero keys
        'input': input_out(sl) if sl['in_n'] else None,
        'files': files_out(sl) if files_read else None,   # None = no events file was read, which is not the same as no edits
        'device': (device_out(sl) if sl['d_n'] else None) if dev_read else None,   # None = no device line that minute
        'title_words': title_out(sl, version) if sl['b_n'] else None,              # None = no browser line that minute
    }


def rows(slots, files_read=False, dev_read=False, version=None):
    by5 = defaultdict(dict)
    for m, sl in slots.items():
        by5[int(m // 300) * 300][str(int((m % 300) // 60))] = slot_out(sl, files_read, dev_read, version)
    return [{'t': t, 'slots': by5[t]} for t in sorted(by5)]


GAP_SECONDS = 150   # the front sampler writes at least every 30 s, so 150 s of silence means the watcher was not running


def find_gaps(front, min_gap=GAP_SECONDS, now=None):
    """Stretches with no front line at all: the watcher (or its front sampler) was off. Returns [(start, end)].
    Not the same as "away": when you leave, the sampler still writes lines marked away. `now` (epoch) also
    reports a silence that is still going on at the end of the data."""
    gaps = []
    for a, b in zip(front, front[1:]):
        if b['t'] - a['t'] > min_gap:
            gaps.append((a['t'] + HOLD, b['t']))
    if now is not None and front and now - front[-1]['t'] > min_gap:
        gaps.append((front[-1]['t'] + HOLD, now))
    return [(s, e) for s, e in gaps if e - s > 0]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('data_dir', nargs='?', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--out', default=None)
    ap.add_argument('--since', type=float, default=0)
    ap.add_argument('--events', action='append', default=None, help='an events.jsonl (repeat for several); default: every watched folder under the Symbiote home')
    a = ap.parse_args(argv)
    lg = log_for(a.data_dir)
    try:
        table, front, counts = build_table(a.data_dir, a.since, a.events, lg)
        out = a.out or os.path.join(a.data_dir, 'time_table.jsonl')
        gaps = find_gaps(front)
        gpath = os.path.join(os.path.dirname(os.path.abspath(out)), 'watcher_gaps.jsonl')
        with open(gpath, 'w', encoding='utf-8') as g:
            for s0, e0 in gaps:
                g.write(json.dumps({'start': s0, 'end': e0, 'seconds': round(e0 - s0)}) + '\n')
                lg.warning('watcher was not running for %d minutes (%s to %s)', round((e0 - s0) / 60),
                           time.strftime('%d %b %H:%M', time.localtime(s0)), time.strftime('%H:%M', time.localtime(e0)))
        tmp = '%s.%d.tmp' % (out, os.getpid())
        with open(tmp, 'w', encoding='utf-8') as f:
            for r in table:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, out)
        msg = '%d front lines, %d browser lines, %d input lines, %d device lines, %d file events from %d files -> %d rows in %s' % (counts + (len(table), out))
        lg.info(msg)
        print(msg)
        return 0
    except Exception:
        lg.exception('measure failed')
        raise


if __name__ == '__main__':
    sys.exit(main())
