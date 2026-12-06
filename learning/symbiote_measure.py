"""Stage B, MEASURE (DC2b). Reads front.jsonl and browser_tabs.jsonl and writes the time table:
one row per 5 minutes, holding five 1-minute slots (R-2). Each number carries how many lines are behind it.

    python learning/symbiote_measure.py [data_dir] [--out time_table.jsonl] [--since EPOCH]

data_dir is the folder holding front.jsonl and browser_tabs.jsonl (default: the repo folder).
Rebuilds the whole table each run (R-4). Problems go to symbiote_data.log in data_dir and are also printed.
Rules (5.16, stage B): a line holds until the next line but at most `hold` seconds; Symbiote's own page is
ignored; a leading "(52) " is stripped from titles; identical consecutive lines are one stretch; layout
'unknown' adds nothing to split seconds; browser seconds count only while a browser is the front program
(when front data exists for that moment).
"""
import os, sys, re, json, argparse, logging
from collections import defaultdict, Counter

HOLD = 90
BROWSERS = {'chrome.exe', 'msedge.exe', 'brave.exe', 'opera.exe', 'vivaldi.exe', 'firefox.exe', 'chromium.exe'}
OWN = ('127.0.0.1', 'localhost')
OWN_TITLES = ('Symbiote \u00b7 living memory', 'Choose a folder for Symbiote')   # Symbiote's own page and its folder dialog
LOCKED = {'lockapp.exe'}                                                       # the lock screen counts as away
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


def read_lines(path, lg):
    out, bad = [], 0
    if not os.path.exists(path):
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


def slot_of(t):
    return int(t // 60) * 60


def build(front, tabs, lg=None):
    """Returns {minute_start: slot dict}."""
    slots = defaultdict(lambda: {'front_secs': Counter(), 'away_secs': 0.0, 'front_n': 0, 'switches': 0,
                                  'b_kind': Counter(), 'b_play': 0.0, 'b_split': 0.0, 'b_unknown': 0.0,
                                  'b_domain': Counter(), 'b_tag': Counter(), 'b_browser': Counter(),
                                  'b_other_pane': Counter(), 'page_changes': 0, 'b_n': 0})
    fi = intervals(front)
    # front seconds, and a per-second map of "which exe is in front" so browser seconds can be checked
    exe_at = {}
    for a, b, r in fi:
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
    return slots


def top(c):
    return c.most_common(1)[0][0] if c else None


def slot_out(sl):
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
    }


def rows(slots):
    by5 = defaultdict(dict)
    for m, sl in slots.items():
        by5[int(m // 300) * 300][str(int((m % 300) // 60))] = slot_out(sl)
    return [{'t': t, 'slots': by5[t]} for t in sorted(by5)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('data_dir', nargs='?', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--out', default=None)
    ap.add_argument('--since', type=float, default=0)
    a = ap.parse_args(argv)
    lg = log_for(a.data_dir)
    try:
        front = [r for r in read_lines(os.path.join(a.data_dir, 'front.jsonl'), lg) if r['t'] >= a.since]
        tabs = [r for r in read_lines(os.path.join(a.data_dir, 'browser_tabs.jsonl'), lg) if r['t'] >= a.since]
        table = rows(build(front, tabs, lg))
        out = a.out or os.path.join(a.data_dir, 'time_table.jsonl')
        tmp = out + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            for r in table:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, out)
        msg = '%d front lines, %d browser lines -> %d rows in %s' % (len(front), len(tabs), len(table), out)
        lg.info(msg)
        print(msg)
        return 0
    except Exception:
        lg.exception('measure failed')
        raise


if __name__ == '__main__':
    sys.exit(main())
