"""DC5: read the results of a real stretch of data and list what looks wrong, data first (Emergent Pipeline DC5).

    python learning/symbiote_review.py [data_dir] [--out review.md]

Reads what the other steps already wrote in data_dir: front.jsonl, browser_tabs.jsonl, input.jsonl, device.jsonl,
time_table.jsonl, receipts.jsonl, answers.jsonl, watcher_gaps.jsonl. It changes nothing. It prints plain words and
writes the same text to a file. Each finding says what was seen, so you can check it yourself.

The checks go bottom up like the error ladder (Algorithm Structure 7): is the data there, do the sources agree with each
other, then what the clues and guesses did with it.
"""
import os, sys, json, argparse, datetime
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')     # the data folder (SH8)
sys.path.insert(0, HERE)
import symbiote_measure as sm
import symbiote_guess as sg
import symbiote_clues as sc
import symbiote_timetable as tt
import title_words as tw

BROWSERS = sm.BROWSERS


def jl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding='utf-8') as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


def stamp(t):
    return datetime.datetime.fromtimestamp(t).strftime('%d %b %H:%M')


def span(rows):
    ts = [r['t'] for r in rows if isinstance(r.get('t'), (int, float))]
    return (min(ts), max(ts)) if ts else None


def review(d):
    F, B, I, D = (jl(os.path.join(d, n)) for n in ('front.jsonl', 'browser_tabs.jsonl', 'input.jsonl', 'device.jsonl'))
    gaps = jl(os.path.join(d, 'watcher_gaps.jsonl'))
    rows = sg.read_rows(os.path.join(d, 'time_table.jsonl')) if os.path.exists(os.path.join(d, 'time_table.jsonl')) else []
    rcs = jl(os.path.join(d, 'receipts.jsonl'))
    ans = jl(os.path.join(d, 'answers.jsonl'))
    good, bad, note = [], [], []          # findings: fine, looks wrong, to know

    # ── 1. is the data there? ───────────────────────────────────────────────────────────────────────
    L = ['# Data review', '', '## 1. What data there is']
    for name, rs in (('front.jsonl (front window)', F), ('browser_tabs.jsonl (extension)', B), ('input.jsonl (keys, mouse)', I),
                     ('device.jsonl (sound, lock, battery)', D)):
        s = span(rs)
        L.append('- %s: %d lines%s' % (name, len(rs), ', %s to %s' % (stamp(s[0]), stamp(s[1])) if s else ' (none)'))
    ev = sm.find_events()
    L.append('- file events (events.jsonl under the Symbiote home): %d file(s)' % len(ev))
    if not ev:
        bad.append('No `events.jsonl` was found, so every minute has `files: null` and the five file clues (`file_edit`, `file_open_no_edit`, '
                   'and the three Algos clues) had no data at all. The file side of the guess cannot be judged yet.')
    if gaps:
        tot = sum(g.get('seconds', 0) for g in gaps)
        bad.append('The watcher was not running for %d minutes in %d stretch(es): %s. Those minutes have no data and are not "away".' % (
            round(tot / 60), len(gaps), '; '.join('%s to %s' % (stamp(g['start']), stamp(g['end'])) for g in gaps[:5])))
    if F and not B:
        note.append('Front data without any browser data.')
    L.append('')

    # ── 2. do the sources agree? ────────────────────────────────────────────────────────────────────
    L.append('## 2. Do the sources agree with each other?')
    fi = sm.intervals(sorted(F, key=lambda r: r['t']))

    def front_at(t):
        for a, b, r in fi:
            if a <= t < b:
                return r
        return None
    # typing while the front window says you are away
    typ_away = [r for r in I if (r.get('typing_keys') or 0) >= 5 and (lambda f: f and (f.get('away') or f.get('exe') in sm.LOCKED))(front_at(r['t'] + 30))]
    typ_all = [r for r in I if (r.get('typing_keys') or 0) >= 5]
    if typ_all:
        (bad if len(typ_away) > 0.1 * len(typ_all) else good).append(
            'Typing minutes where the front window said "away": %d of %d.' % (len(typ_away), len(typ_all)))
    # browser lines while a non-browser program was in front
    nb = [r for r in B if (lambda f: f and f.get('exe') not in BROWSERS and not f.get('away'))(front_at(r['t']))]
    if B and F:
        fr = [r for r in B if front_at(r['t'])]
        if fr:
            (note if len(nb) > 0.5 * len(fr) else good).append(
                'Browser lines while another program was in front: %d of %d (the measure ignores those seconds, so this is expected).' % (len(nb), len(fr)))
    # sound vs the extension's "playing"
    snd = {int(r['t'] // 60): r for r in D if r.get('sound_known') and r.get('sound_secs') is not None}
    play = Counter()
    for a, b, r in sm.intervals(sorted(B, key=lambda r: r['t'])):
        if r.get('playing'):
            s = int(a)
            while s < b:
                play[int(s // 60)] += min(b, s + 1) - max(a, s)
                s += 1
    if snd:
        both = [m for m in snd if play.get(m, 0) >= 20 and snd[m]['sound_secs'] >= 20]
        only_sound = [m for m in snd if snd[m]['sound_secs'] >= 20 and play.get(m, 0) < 20]
        only_play = [m for m in snd if play.get(m, 0) >= 20 and snd[m]['sound_secs'] < 20]
        browser_sound = sum(1 for m in only_sound if any(k in BROWSERS for k in snd[m]['sound_programs']))
        L.append('- Sound minutes (device) vs "playing" pages (extension): both %d, sound only %d, playing only %d.' % (len(both), len(only_sound), len(only_play)))
        if only_sound:
            note.append('%d minutes had sound but the extension said nothing was playing (%d of them from a browser). That is normal for a tab '
                        'in the background, or when the extension had no line for that minute; the sound reader is the better source for "sound".' % (len(only_sound), browser_sound))
        unavailable = sum(1 for r in D if not r.get('sound_known'))
        if unavailable:
            bad.append('The sound reader was unavailable in %d of %d device minutes. Those minutes say "no data", not silence.' % (unavailable, len(D)))
    # switching rate
    act_s = sum(sum(v for k, v in (s.get('front_secs') or {}).items() if k != '(symbiote)') for r in rows for s in r['slots'].values())
    sw = sum(s.get('switches', 0) for r in rows for s in r['slots'].values())
    if act_s >= 600:
        per_h = sw / (act_s / 3600)
        (bad if per_h > 60 else good).append('Program switches per active hour: %.0f.%s' % (
            per_h, ' That is a lot (more than one a minute). Short visits to Explorer, Task Manager or the file dialog probably count as switches; '
                   'the `switch_many` clue (4 or more in a minute) may be firing on tool windows rather than on you being stuck.' if per_h > 60 else ''))
    # front lines that have no program
    nameless = sum(1 for r in F if not r.get('exe'))
    if nameless:
        bad.append('%d front lines have no program name.' % nameless)
    L.append('')

    # ── 3. what the clues did ──────────────────────────────────────────────────────────────────────
    L.append('## 3. Clues')
    fired, nodata, quiet = Counter(), Counter(), Counter()
    slots_n = 0
    for r in rcs:
        for s in r['slots'].values():
            slots_n += 1
            for c in s['clues']:
                (fired if c['fired'] else (nodata if c['measure'] is None else quiet))[c['name']] += 1
    if slots_n:
        L.append('%d minutes scored. Per clue: fired / quiet / no data' % slots_n)
        for name in sc.CLUES:
            L.append('- `%s`: %d / %d / %d' % (name, fired[name], quiet[name], nodata[name]))
        never = [n for n in sc.CLUES if fired[n] == 0]
        if never:
            note.append('Clues that never fired in this data: %s. Either nothing in this stretch triggered them, or they had no data (see the counts).' % ', '.join(never))
        allno = [n for n in sc.CLUES if nodata[n] == slots_n]
        if allno:
            bad.append('Clues with no data in every minute: %s. They are not working yet in this stretch.' % ', '.join(allno))
    L.append('')

    # ── 4. guesses ───────────────────────────────────────────────────────────────────────────────────
    L.append('## 4. Guesses')
    if rcs:
        g = Counter(r['guess'] for r in rcs)
        L.append('%d five-minute rows: %s' % (len(rcs), ', '.join('%s %d' % (k or 'no guess', v) for k, v in g.most_common())))
        away_rows = [r for r in rcs if r['slots'] and all(s['combine']['has_data'] and
                                                         any(c['name'] == 'idle_long' and c['fired'] for c in s['clues']) for s in r['slots'].values())]
        if away_rows:
            bad.append('%d of %d rows are away the whole time, and %d of those got a guess (%s). "Away" is not one of the four options; '
                       'these rows swamp the totals (they are %d%% of all rows) and would count as "Resting" in any weekly summary. '
                       'Decision for you: keep them as Resting, or give them no guess and leave them out of the totals.' % (
                           len(away_rows), len(rcs), sum(1 for r in away_rows if r['guess']), Counter(r['guess'] for r in away_rows).most_common(1)[0][0],
                           round(100 * len(away_rows) / len(rcs))))
        weak = [r for r in rcs if r['guess'] and (r.get('margin') or 0) < 0.05]
        if weak:
            note.append('%d guesses have a margin under 5 points between first and second (close calls).' % len(weak))
    if ans:
        n_ok = sum(1 for a in ans if a.get('type') == 'answer')
        L.append('%d lines in answers.jsonl (%d real answers).' % (len(ans), n_ok))
    else:
        bad.append('No answers yet (`answers.jsonl` is empty or missing), so nothing can be learned and guess accuracy cannot be measured. '
                   'The check-in bubble has not run on this PC.')
    L.append('')

    # ── 5. title words ────────────────────────────────────────────────────────────────────────────────
    L.append('## 5. Title words (list %s)' % tw.load_words()['version'])
    seen, tags, miss = set(), Counter(), []
    for r in B:
        key = (r.get('title'), r.get('url'))
        if key in seen or sm.own_page(r):
            continue
        seen.add(key)
        m = tw.match(sm.clean_title(r.get('title')), r.get('url') or '')
        tags[m['silenced'] and 'silenced' or m['lean']] += 1
        if r.get('kind') == 'video' and m['lean'] == 'none' and not m['silenced']:
            miss.append(sm.clean_title(r.get('title')))
    L.append('%d different pages: %s' % (len(seen), ', '.join('%s %d' % kv for kv in tags.most_common())))
    if miss:
        L.append('Videos that matched nothing: ' + '; '.join(miss[:10]))
    if tags.get('learning', 0) == 0 and tags.get('learning_needs_second_clue', 0) == 0:
        note.append('No page title matched a learning word in this stretch, so the learning side of the list is untested on real data.')
    L.append('')

    # ── 6. habit facts ───────────────────────────────────────────────────────────────────────────────
    L.append('## 6. Habit facts from the time table')
    slots = tt.load_time_table(os.path.join(d, 'time_table.jsonl')) if rows else []
    facts = tt.time_table_facts(slots)
    for k, v in facts.items():
        L.append('- %s: %s' % (k, v))
    days = tt.day_matrix(slots)[0] if slots else []
    L.append('- days with enough activity for Me: %d (needs 14 for unusual-day checks)' % len(days))
    if len(days) < 7:
        note.append('Only %d usable day(s): too few for habits, weekly facts or unusual days. This review is a check that the data is sound, not a read of your week.' % len(days))
    L.append('')

    out = ['# Data review: what looks wrong, what looks fine', '']
    out += ['## Looks wrong (fix data first)'] + (['- ' + x for x in bad] or ['- nothing found']) + ['']
    out += ['## Looks fine'] + (['- ' + x for x in good] or ['- nothing checked']) + ['']
    out += ['## Good to know'] + (['- ' + x for x in note] or ['- nothing']) + ['']
    return '\n'.join(out + L[1:])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('data_dir', nargs='?', default=_DATA)
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    text = review(a.data_dir)
    print(text)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
