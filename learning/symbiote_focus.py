"""The focus stream (FS1). A second stream beside the four options (learning, doing, resting, stuck).

The four options say WHAT you were doing. This stream says HOW you were doing it, so a day can be read as
"you studied 4 hours: 2 h 35 focused, 50 min wandering, 20 min skimming, 15 min away".

For every 1-minute slot of the time table it gives one state:
  away       you were not at the computer for most of the minute (idle, locked, or away)
  wandering  your attention moved: several program switches, time on social pages, or the minute split across programs
  skimming   fast scrolling or many page changes with no typing: moving through material, not staying on it
  focused    one program (or a few quiet ones), no distractions, no skimming
  None       not enough data to say (never counted as zero focus)
Order of the rules: away, then wandering, then skimming, then focused. Every measure is saved with the state, also
the ones that did not fire, so a past day can be re-scored when a rule changes (same idea as the receipts, D-50).

EVERY NUMBER BELOW IS A STARTING GUESS (Design 5.16, stage C2). Your answers will change them, once the check-in can
ask "were you focused?" (CK1). Nothing here is a verdict about you; it only counts.

    python learning/symbiote_focus.py run    [data_dir]            # time_table.jsonl -> focus.jsonl
    python learning/symbiote_focus.py report [data_dir] [--day YYYY-MM-DD]   # plain words, uses receipts.jsonl for the option
"""
import os, sys, json, argparse, datetime
from collections import Counter, defaultdict

FOCUS_VERSION = 'fs1-0'
STATES = ('focused', 'skimming', 'wandering', 'away')
OPTIONS = ('learning', 'doing', 'resting', 'stuck')

# starting guesses
MIN_SECS = 30.0           # fewer seconds of front-window data than this in a minute: no state
AWAY_SECS = 30.0          # this many seconds away or locked in the minute: away
PART_AWAY_SECS = 15.0     # a shorter step away still breaks focus: wandering
SWITCHES = 3              # this many program switches in a minute: wandering
SOCIAL_SECS = 20.0        # this many seconds on a social page: wandering
TOP_SHARE = 0.6           # the top program holds less than this share of the minute: wandering
SKIM_NOTCHES = 20         # this many wheel notches in a minute, with no typing: skimming
SKIM_PAGES = 3            # this many page changes in a minute: skimming


def _f(x):
    return float(x or 0.0)


def measures(slot):
    """All the numbers the rules read, each None when its source has no data in this minute."""
    front = slot.get('front_secs') or {}
    total = sum(front.values())
    inp, dev = slot.get('input'), slot.get('device')
    away = _f(slot.get('away_secs'))
    if dev and dev.get('locked_secs') is not None:
        away = max(away, _f(dev['locked_secs']))
    kinds = slot.get('page_kind_secs') or {}
    notches = None
    if inp:
        notches = _f(inp.get('notches_down')) + _f(inp.get('notches_up'))
    return {
        'front_n': slot.get('front_n', 0),
        'front_secs_total': round(total, 1),
        'away_secs': round(away, 1),
        'switches': slot.get('switches') if slot.get('front_n') else None,
        'top_share': round(max(front.values()) / total, 3) if total > 0 else None,
        'social_secs': _f(kinds.get('social')) if slot.get('browser_n') else None,
        'page_changes': slot.get('page_changes') if slot.get('browser_n') else None,
        'wheel_notches': notches,
        'typing_keys': inp.get('typing_keys') if inp else None,
    }


def focus_slot(slot):
    """-> {state, why, measures}. why = the rule that decided (None when no state)."""
    m = measures(slot)
    enough = m['front_secs_total'] + m['away_secs'] >= MIN_SECS
    if not enough:
        return {'state': None, 'why': 'not enough data', 'measures': m}
    if m['away_secs'] >= AWAY_SECS:
        return {'state': 'away', 'why': 'away %.0fs' % m['away_secs'], 'measures': m}
    if m['away_secs'] >= PART_AWAY_SECS:
        return {'state': 'wandering', 'why': 'stepped away %.0fs' % m['away_secs'], 'measures': m}
    if (m['switches'] or 0) >= SWITCHES:
        return {'state': 'wandering', 'why': '%d program switches' % m['switches'], 'measures': m}
    if (m['social_secs'] or 0) >= SOCIAL_SECS:
        return {'state': 'wandering', 'why': '%.0fs on a social page' % m['social_secs'], 'measures': m}
    if m['top_share'] is not None and m['top_share'] < TOP_SHARE and m['front_secs_total'] >= MIN_SECS:
        return {'state': 'wandering', 'why': 'minute split across programs (top holds %d%%)' % round(100 * m['top_share']), 'measures': m}
    if (m['wheel_notches'] or 0) >= SKIM_NOTCHES and not (m['typing_keys'] or 0):
        return {'state': 'skimming', 'why': '%d wheel notches, no typing' % m['wheel_notches'], 'measures': m}
    if (m['page_changes'] or 0) >= SKIM_PAGES:
        return {'state': 'skimming', 'why': '%d page changes' % m['page_changes'], 'measures': m}
    return {'state': 'focused', 'why': 'no rule against it', 'measures': m}


def focus_rows(rows):
    """time table rows -> one focus line per 5-minute row, every slot with its state and measures."""
    out = []
    for row in rows:
        slots = {k: focus_slot(v) for k, v in sorted(row['slots'].items(), key=lambda kv: int(kv[0]))}
        c = Counter(s['state'] for s in slots.values() if s['state'])
        out.append({'t': row['t'], 'type': 'focus', 'version': FOCUS_VERSION, 'slots': slots, 'counts': dict(c)})
    return out


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding='utf-8') as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if isinstance(r, dict) and isinstance(r.get('t'), (int, float)):
                out.append(r)
    return out


def option_by_minute(receipts):
    """{minute_start: option} from the guess receipts (each 1-minute slot that had data)."""
    d = {}
    for rc in receipts:
        for k, s in (rc.get('slots') or {}).items():
            res = s.get('combine') or {}
            if res.get('has_data') and res.get('top'):
                d[rc['t'] + 60 * int(k)] = res['top']
    return d


def summarise(focus, options=None, day=None):
    """-> {option or 'all': {'minutes': {state: n}, 'no_state': n, 'longest_focus': n, 'drifts': n}}.
    A minute with no state is counted apart and never as unfocused. `drifts` = times a focused run broke
    into wandering, skimming or away: the 'did focus hold' count."""
    mins = []
    for fr in focus:
        for k, s in fr['slots'].items():
            t = fr['t'] + 60 * int(k)
            if day and datetime.datetime.fromtimestamp(t).date().isoformat() != day:
                continue
            mins.append((t, s['state']))
    mins.sort()
    groups = defaultdict(list)
    for t, st in mins:
        groups['all'].append((t, st))
        if options is not None:
            groups[options.get(t, 'unknown')].append((t, st))
    out = {}
    for g, items in groups.items():
        c = Counter(st for _, st in items if st)
        longest = run = drifts = 0
        prev, prev_t = None, None
        for t, st in items:
            contiguous = prev_t is not None and t - prev_t <= 60
            if st == 'focused':
                run = run + 1 if (prev == 'focused' and contiguous) else 1
                longest = max(longest, run)
            else:
                run = 0
                if st in ('wandering', 'skimming', 'away') and prev == 'focused' and contiguous:
                    drifts += 1
            prev, prev_t = st, t
        out[g] = {'minutes': {s: c.get(s, 0) for s in STATES},
                  'no_state': sum(1 for _, st in items if not st), 'longest_focus': longest, 'drifts': drifts}
    return out


def _hm(n):
    return ('%d h %02d min' % (n // 60, n % 60)) if n >= 60 else '%d min' % n


def explain(summary):
    """Plain words, one block per option."""
    L = []
    order = [g for g in OPTIONS if g in summary] + [g for g in summary if g not in OPTIONS and g != 'all'] + (['all'] if 'all' in summary else [])
    for g in order:
        s = summary[g]
        m = s['minutes']
        total = sum(m.values())
        if not total:
            L.append('%s: no minutes with enough data.' % g)
            continue
        label = 'All time' if g == 'all' else g.capitalize()
        L.append('%s: %s with data. Focused %s, wandering %s, skimming %s, away %s.' % (
            label, _hm(total), _hm(m['focused']), _hm(m['wandering']), _hm(m['skimming']), _hm(m['away'])))
        at_desk = total - m['away']
        if at_desk:
            L.append('   Of the time you were here, %d%% was focused. Longest unbroken focus: %s. Focus broke %d time%s.' % (
                round(100 * m['focused'] / at_desk), _hm(s['longest_focus']), s['drifts'], '' if s['drifts'] == 1 else 's'))
        if s['no_state']:
            L.append('   %d more minutes had too little data to judge (not counted against you).' % s['no_state'])
    return '\n'.join(L) or 'No data yet.'


def run(data_dir, out=None):
    from_path = os.path.join(data_dir, 'time_table.jsonl')
    rows = [r for r in read_jsonl(from_path) if 'slots' in r]
    rows.sort(key=lambda r: r['t'])
    focus = focus_rows(rows)
    out = out or os.path.join(data_dir, 'focus.jsonl')
    tmp = out + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        for r in focus:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(tmp, out)
    return focus, out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('run', 'report'):
        p = sub.add_parser(name)
        p.add_argument('data_dir', nargs='?', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if name == 'report':
            p.add_argument('--day')
    a = ap.parse_args(argv)
    focus, out = run(a.data_dir)
    if a.cmd == 'run':
        c = Counter()
        for fr in focus:
            c.update(fr['counts'])
        print('%d rows -> %s; minutes by state: %s' % (len(focus), out, dict(c)))
        return 0
    options = option_by_minute(read_jsonl(os.path.join(a.data_dir, 'receipts.jsonl')))
    print(explain(summarise(focus, options or None, a.day)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
