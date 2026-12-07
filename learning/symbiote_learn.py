"""Stage H, LEARN (LN1): the counting learner (Algorithm Structure 6, stage 1; R-17, D-48).

Your answers teach the clue strengths. It is plain counting, so every number can be explained:

  strength(clue) = (PRIOR_N * start_strength + ANSWER_WEIGHT * hits) / (PRIOR_N + ANSWER_WEIGHT * (hits + misses))

  start_strength  the rule guess for that clue (symbiote_clues.CLUES). It counts as PRIOR_N imaginary votes.
  hit             the clue was ON in the 15 minutes before you answered and it leaned toward your answer.
  miss            the clue was ON and it leaned away from your answer, or leaned to something else only.
  ANSWER_WEIGHT   how many votes ONE real answer is worth (setup question "how fast should your answers change it?":
                  slow 1.5, normal 3, fast 6). An answer where you also tapped one of YOUR OWN labels counts
                  LABEL_FACTOR times that, because you looked closer. "Other" is not a label.

Counting also learns the BASE CHANCES, your past rate of each answer (the combiner's starting point, Algorithm
Structure 5): base(option) = (BASE_PRIOR + your answers of that option) / (4 * BASE_PRIOR + all your answers). Without
it a clue that leans the wrong way for you could only fade to nothing, never let the right option win.

Only real answers to the four options are used (Learning, Doing, Resting, Stuck) and only when the prompt was shown
properly. "Something else", Skip and ignored teach nothing about the four. Nothing here touches the readings (L0, L1).

It rebuilds from the whole diary each run (R-4): start at the rule guesses, replay your answers in time order,
PREDICT FIRST then learn, so the accuracy it prints is honest (it never saw the answer when it guessed).

    python learning/symbiote_learn.py run [data_dir] [--prior 6] [--answer-weight 3] [--keep-days 7]
        reads receipts.jsonl (from symbiote_guess.py run) and answers.jsonl (from the check-in)
        writes weights.json (use it with: symbiote_guess.py run --weights weights.json),
               learn_log.jsonl (one line per run), weights_history/weights_<date>.json (kept for a week)
    python learning/symbiote_learn.py report [data_dir]     # accuracy per week and per clue, in plain words
"""
import os, sys, json, time, argparse, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')     # the data folder (SH8)
sys.path.insert(0, HERE)
import symbiote_clues as sc
import symbiote_combine as sb
import symbiote_guess as sg
import symbiote_checkin as ck

LEARN_VERSION = 'ln1-1'
PRIOR_N = 6.0            # starting guess: how many votes the rule guess itself is worth
ANSWER_WEIGHT = 3.0      # starting guess (OPEN, B-9): how many votes one real answer is worth
LABEL_FACTOR = 1.5       # starting guess: an answer with one of your own labels counts this much more than one without
TOD_MIN = 5              # starting guess: answers needed in a part of the day before it says anything
TOD_SHRINK = 5.0         # starting guess: pull a part of the day toward your overall rate, as if this many extra answers
NET_READY_ACC = 0.75     # your idea: the small net (Me) switches on at about 75% right ...
NET_READY_N = 20         # ... over at least this many recent answers (starting guess)
BASE_PRIOR = 2.0         # starting guess: imaginary answers per option before yours, so the base chances start equal
RECENT = 20
MIN_STRENGTH, MAX_STRENGTH = 0.0, 1.0


# ───────────────────────── rescoring a stored receipt with other weights ─────────────────────────
def rescore_slot(clues, weights, tod=None):
    """Same clue records, new strengths: strength = weight * min(1, n / full_n); no data stays 0. Nothing is re-read,
    so a past row can be re-scored when the weights change (D-50)."""
    out = []
    for c in clues:
        c = dict(c)
        if c['name'] == 'time_of_day' and c['measure'] is not None:     # its lean is itself learned: use today's table
            lean = (tod or {}).get(sc.hour_block(c['measure']))
            c['fired'] = bool(lean)
            c['lean'] = {o: (lean or {}).get(o, 0.0) for o in sc.OPTIONS}
        w = weights.get(c['name'], c['base_strength'])
        thin = min(1.0, c['n'] / c['full_n']) if c['full_n'] else 0.0
        c['base_strength'] = w
        c['strength'] = round(w * thin, 3) if c['measure'] is not None else 0.0
        out.append(c)
    return out


def row_spread(receipt, weights, base=None, tod=None):
    """The row's spread of chances (mean of the minutes that had data) and its order, with the given weights."""
    chances = []
    for m in sorted(receipt['slots'], key=int):
        res = sb.combine(rescore_slot(receipt['slots'][m]['clues'], weights, tod), base)
        if res['has_data']:
            chances.append(res['chances'])
    if not chances:
        return None, [], None
    ch = {o: sum(c[o] for c in chances) / len(chances) for o in sc.OPTIONS}
    order = sorted(ch, key=ch.get, reverse=True)
    ok = ch[order[0]] - ch[order[1]] >= sg.TIE_MARGIN and len(chances) >= receipt.get('min_slots', sg.MIN_SLOTS)      # a tie or a thin row is no guess
    return ch, order, (order[0] if ok else None)


def row_marks(receipt, pick, tod=None):
    """For each clue that was ON in the row: +1 (hit) if its average lean toward your answer was above zero, else -1
    (miss). Returns {clue: (+1 or -1)}. A clue counts once per row however many minutes it was on."""
    leans = {}
    for s in receipt['slots'].values():
        for c in rescore_slot(s['clues'], {}, tod):
            if c['fired'] and c['strength'] > 0:
                leans.setdefault(c['name'], []).append(c['lean'][pick])
    return {k: (1 if sum(v) / len(v) > 0 else -1) for k, v in leans.items()}


# ───────────────────────── the counting state ─────────────────────────
class Counts:
    def __init__(self, prior_n=PRIOR_N, answer_weight=ANSWER_WEIGHT, start=None):
        self.tod_picks = {b: {o: 0 for o in sc.OPTIONS} for b in sc.HOUR_BLOCKS}
        self.prior_n, self.aw = prior_n, answer_weight
        self.start = dict(start or {k: v[1] for k, v in sc.CLUES.items()})
        self.hits = {k: 0 for k in self.start}
        self.misses = {k: 0 for k in self.start}
        self.picks = {o: 0 for o in sc.OPTIONS}

    def base(self):
        n = sum(self.picks.values())
        return {o: round((BASE_PRIOR + self.picks[o]) / (BASE_PRIOR * len(sc.OPTIONS) + n), 4) for o in sc.OPTIONS}

    def weights(self):
        out = {}
        for k, s in self.start.items():
            v = (self.prior_n * s + self.aw * self.hits[k]) / (self.prior_n + self.aw * (self.hits[k] + self.misses[k]))
            out[k] = round(min(MAX_STRENGTH, max(MIN_STRENGTH, v)), 4)
        return out

    def tod(self):
        """{part of day: lean}: how your answers at that time differ from your answers overall. Only parts with
        TOD_MIN answers appear, so the clue stays silent until there is something to say."""
        total = sum(self.picks.values())
        out = {}
        for block, picks in self.tod_picks.items():
            n = sum(picks.values())
            if n < TOD_MIN or not total:
                continue
            lean = {}
            for o in sc.OPTIONS:
                overall = self.picks[o] / total
                here = (picks[o] + TOD_SHRINK * overall) / (n + TOD_SHRINK)
                lean[o] = round(max(-1.0, min(1.0, 2.0 * (here - overall))), 4)
            if any(abs(v) >= 0.05 for v in lean.values()):
                out[block] = lean
        return out

    def learn(self, marks, pick=None, labelled=False, hour=None):
        """hits and misses are counted in plain answers: a labelled one adds LABEL_FACTOR. The base chances count each
        answer once, so having labels for some options and not others does not tilt your past rate."""
        step = LABEL_FACTOR if labelled else 1
        if pick in self.picks:
            self.picks[pick] += 1
            if hour is not None:
                self.tod_picks[sc.hour_block(hour)][pick] += 1
        for k, m in marks.items():
            if k in self.hits:
                if m > 0:
                    self.hits[k] += step
                else:
                    self.misses[k] += step


# ───────────────────────── reading the diary ─────────────────────────
def usable_answers(receipts, answers, rows=None, ctx=None):
    """[(receipt, answer)] in time order: real answers to one of the four options, shown properly, that have data.
    With the time table `rows` each answer is paired with the 15 minutes BEFORE it was asked (what the guess on screen
    saw). Without them it falls back to the receipt of the 5-minute row the question fell in."""
    out = []
    if rows is None:
        ck.attach_answers(receipts, answers)
        for r in receipts:
            a = r.get('answer')
            if a and a.get('pick') in sc.OPTIONS and r.get('slots_with_data'):
                out.append((r, dict(a, swapped=(r.get('shown') or {}).get('swapped'), list=(r.get('shown') or {}).get('list'))))
    else:
        for a in answers:
            if a.get('type') != 'answer' or not a.get('shown_ok') or a.get('shown_at') is None or a.get('pick') not in sc.OPTIONS:
                continue
            r = sg.window_receipt(rows, a['shown_at'], ctx)
            if r['slots_with_data']:
                out.append((r, {'pick': a['pick'], 'label': a.get('label'), 'at': a.get('answered_at') or a['shown_at'],
                                'swapped': a.get('swapped'), 'list': a.get('list')}))
    return sorted(out, key=lambda x: x[1].get('at') or x[0]['t'])


def replay(receipts, answers, prior_n=PRIOR_N, answer_weight=ANSWER_WEIGHT, start=None, rows=None, ctx=None):
    """Predict first, then learn, one answer at a time. Returns (Counts, log) where log has one dict per answer."""
    cnt = Counts(prior_n, answer_weight, start)
    base_w = dict(cnt.start)
    log = []
    for r, a in usable_answers(receipts, answers, rows, ctx):
        pick, label = a['pick'], a.get('label')
        hour = time.localtime(r['t'] + 60 * (r.get('window_minutes', 5) - 1)).tm_hour       # when you were asked
        _, order, guess = row_spread(r, cnt.weights(), cnt.base(), cnt.tod())
        _, _, plain = row_spread(r, base_w)                  # what the untouched rule guesses would have said
        labelled = bool(label) and label != ck.OTHER
        log.append({'t': r['t'], 'at': a['at'], 'pick': pick, 'label': label, 'labelled': labelled, 'guess': guess,
                    'right': guess == pick, 'plain_guess': plain, 'plain_right': plain == pick,
                    'swapped': bool(a.get('swapped')), 'first_shown': (a.get('list') or [None])[0],
                    'marks': row_marks(r, pick, cnt.tod())})
        before = cnt.weights()
        cnt.learn(log[-1]['marks'], pick, labelled, hour)
        after = cnt.weights()
        log[-1]['changes'] = {k: (before[k], after[k]) for k in log[-1]['marks'] if k in after}
    return cnt, log


# ───────────────────────── reporting ─────────────────────────
def acc(items, key='right'):
    return round(sum(1 for x in items if x[key]) / len(items), 3) if items else None


def week_of(t):
    d = datetime.date.fromtimestamp(t)
    y, w, _ = d.isocalendar()
    return '%d-W%02d' % (y, w)


def summary(log, cnt):
    weeks = {}
    for x in log:
        weeks.setdefault(week_of(x['at'] or x['t']), []).append(x)
    recent = log[-RECENT:]
    swaps = [x for x in log if x['swapped'] and x['first_shown']]
    out = {'answers_used': len(log), 'labelled_answers': sum(1 for x in log if x.get('labelled')),
           'accuracy_learning': acc(log), 'accuracy_plain_rule_guess': acc(log, 'plain_right'),
           'per_week': {w: {'answers': len(v), 'learning': acc(v), 'plain': acc(v, 'plain_right')} for w, v in sorted(weeks.items())},
           'recent_accuracy': acc(recent), 'recent_n': len(recent),
           'net_ready': bool(len(recent) >= NET_READY_N and (acc(recent) or 0) >= NET_READY_ACC),
           # a swapped list shows the second option first: did you tap whatever was on top? (does position steer you?)
           'swapped_answers': len(swaps), 'tapped_top_when_swapped': sum(1 for x in swaps if x['pick'] == x['first_shown']),
           'picks': {o: sum(1 for x in log if x['pick'] == o) for o in sc.OPTIONS}}
    w, start = cnt.weights(), cnt.start
    out['base_now'] = cnt.base()
    out['clues'] = {k: {'start': round(start[k], 3), 'now': w[k], 'hits': cnt.hits[k], 'misses': cnt.misses[k]}
                    for k in sorted(start, key=lambda k: -(cnt.hits[k] + cnt.misses[k])) if cnt.hits[k] + cnt.misses[k]}
    return out


def words(s):
    if not s['answers_used']:
        return 'No answers yet, so nothing has been learned. The clue strengths are still the rule guesses.'
    L = ['%d answers used. Learning got %s right (predicting first); the plain rule guesses would have got %s.' % (
        s['answers_used'], pct(s['accuracy_learning']), pct(s['accuracy_plain_rule_guess']))]
    for w, v in s['per_week'].items():
        L.append('  %s: %d answers, learning %s, plain %s' % (w, v['answers'], pct(v['learning']), pct(v['plain'])))
    L.append('Last %d answers: %s right. The small net (Me) %s.' % (
        s['recent_n'], pct(s['recent_accuracy']),
        'may switch on now (75%% or more over %d answers)' % NET_READY_N if s['net_ready'] else 'stays off (needs 75%% or more over %d answers)' % NET_READY_N))
    if s['swapped_answers']:
        L.append('When the first two options were swapped (%d times) you tapped the one on top %d times.' % (
            s['swapped_answers'], s['tapped_top_when_swapped']))
    L.append('Your past rate (base chances): ' + ', '.join('%s %s' % (o, pct(v)) for o, v in s['base_now'].items()))
    for k, v in list(s['clues'].items())[:8]:
        L.append('  clue %s: %s -> %s (%g agreed, %g disagreed)' % (k, v['start'], v['now'], v['hits'], v['misses']))
    return '\n'.join(L)


def pct(x):
    return 'n/a' if x is None else '%d%%' % round(100 * x)


# ───────────────────────── saving ─────────────────────────
def save_weights(data_dir, cnt, summ, keep_days=7, now=None):
    now = now or time.time()
    w = cnt.weights()
    version = 'ln1-%s-%d' % (datetime.date.fromtimestamp(now).isoformat(), summ['answers_used'])
    doc = {'version': version, 'learn_version': LEARN_VERSION, 'made_at': now, 'prior_n': cnt.prior_n,
           'answer_weight': cnt.aw, 'label_factor': LABEL_FACTOR, 'base': cnt.base(), 'tod': cnt.tod(), 'weights': w, 'hits': cnt.hits, 'misses': cnt.misses}
    path = os.path.join(data_dir, 'weights.json')
    hist = os.path.join(data_dir, 'weights_history')
    os.makedirs(hist, exist_ok=True)
    if os.path.exists(path):                              # keep the previous weights for a week
        stamp = datetime.date.fromtimestamp(now).isoformat()
        prev = os.path.join(hist, 'weights_%s.json' % stamp)
        if not os.path.exists(prev):
            with open(path, encoding='utf-8') as f, open(prev, 'w', encoding='utf-8') as g:
                g.write(f.read())
    for fn in os.listdir(hist):
        fp = os.path.join(hist, fn)
        if os.path.getmtime(fp) < now - keep_days * 86400 and now > 1e9 and abs(now - time.time()) < 86400:
            os.remove(fp)
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1)
    os.replace(tmp, path)
    with open(os.path.join(data_dir, 'learn_log.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'t': now, 'type': 'learn', 'version': version, 'answers_used': summ['answers_used'],
                            'accuracy_learning': summ['accuracy_learning'],
                            'accuracy_plain_rule_guess': summ['accuracy_plain_rule_guess'],
                            'net_ready': summ['net_ready']}) + '\n')
    return doc


def run(data_dir, prior_n=PRIOR_N, answer_weight=None, keep_days=7, save=True):
    receipts = ck.read_jsonl(os.path.join(data_dir, 'receipts.jsonl'))
    answers = ck.read_jsonl(os.path.join(data_dir, 'answers.jsonl'))
    if answer_weight is None:                             # your setup choice, else the starting guess
        speed = ck.load_setup(os.path.join(data_dir, 'setup.json')).get('answer_speed')
        answer_weight = ck.ANSWER_SPEEDS.get(speed, ANSWER_WEIGHT)
    table = os.path.join(data_dir, 'time_table.jsonl')
    rows = sg.read_rows(table) if os.path.exists(table) else None
    ctx = sg.context_for(data_dir)                        # your program lists and PDF program, so those clues learn too
    cnt, log = replay(receipts, answers, prior_n, answer_weight, rows=rows, ctx=ctx)
    summ = summary(log, cnt)
    if save and log:
        save_weights(data_dir, cnt, summ, keep_days)
    return cnt, log, summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('run', 'report'))
    ap.add_argument('data_dir', nargs='?', default=_DATA)
    ap.add_argument('--prior', type=float, default=PRIOR_N)
    ap.add_argument('--answer-weight', type=float, default=None)
    ap.add_argument('--keep-days', type=int, default=7)
    a = ap.parse_args(argv)
    cnt, log, summ = run(a.data_dir, a.prior, a.answer_weight, a.keep_days, save=(a.cmd == 'run'))
    print(words(summ))
    if a.cmd == 'run' and log:
        print('weights written to %s' % os.path.join(a.data_dir, 'weights.json'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
