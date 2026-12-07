"""Stage H, LEARN (LN1): the counting learner (Algorithm Structure 6, stage 1; R-17, D-48).

Your answers teach the clue strengths. It is plain counting, so every number can be explained:

  strength(clue) = (PRIOR_N * start_strength + ANSWER_WEIGHT * hits) / (PRIOR_N + ANSWER_WEIGHT * (hits + misses))

  start_strength  the rule guess for that clue (symbiote_clues.CLUES). It counts as PRIOR_N imaginary votes.
  hit             the clue was ON in the 5 minutes you answered and it leaned toward your answer.
  miss            the clue was ON and it leaned away from your answer, or leaned to something else only.
  ANSWER_WEIGHT   how many votes ONE real answer is worth. Larger than 1 means "your answers count more than the
                  rule guesses". HOW MUCH MORE IS OPEN (needs your word); 3 is a starting guess, B-9.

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
sys.path.insert(0, HERE)
import symbiote_clues as sc
import symbiote_combine as sb
import symbiote_guess as sg
import symbiote_checkin as ck

LEARN_VERSION = 'ln1-0'
PRIOR_N = 6.0            # starting guess: how many votes the rule guess itself is worth
ANSWER_WEIGHT = 3.0      # starting guess (OPEN, B-9): how many votes one real answer is worth
NET_READY_ACC = 0.75     # your idea: the small net (Me) switches on at about 75% right ...
NET_READY_N = 20         # ... over at least this many recent answers (starting guess)
BASE_PRIOR = 2.0         # starting guess: imaginary answers per option before yours, so the base chances start equal
RECENT = 20
MIN_STRENGTH, MAX_STRENGTH = 0.0, 1.0


# ───────────────────────── rescoring a stored receipt with other weights ─────────────────────────
def rescore_slot(clues, weights):
    """Same clue records, new strengths: strength = weight * min(1, n / full_n); no data stays 0. Nothing is re-read,
    so a past row can be re-scored when the weights change (D-50)."""
    out = []
    for c in clues:
        c = dict(c)
        w = weights.get(c['name'], c['base_strength'])
        thin = min(1.0, c['n'] / c['full_n']) if c['full_n'] else 0.0
        c['base_strength'] = w
        c['strength'] = round(w * thin, 3) if c['measure'] is not None else 0.0
        out.append(c)
    return out


def row_spread(receipt, weights, base=None):
    """The row's spread of chances (mean of the minutes that had data) and its order, with the given weights."""
    chances = []
    for m in sorted(receipt['slots'], key=int):
        res = sb.combine(rescore_slot(receipt['slots'][m]['clues'], weights), base)
        if res['has_data']:
            chances.append(res['chances'])
    if not chances:
        return None, [], None
    ch = {o: sum(c[o] for c in chances) / len(chances) for o in sc.OPTIONS}
    order = sorted(ch, key=ch.get, reverse=True)
    ok = ch[order[0]] - ch[order[1]] >= sg.TIE_MARGIN and len(chances) >= sg.MIN_SLOTS      # a tie or a thin row is no guess
    return ch, order, (order[0] if ok else None)


def row_marks(receipt, pick):
    """For each clue that was ON in the row: +1 (hit) if its average lean toward your answer was above zero, else -1
    (miss). Returns {clue: (+1 or -1)}. A clue counts once per row however many minutes it was on."""
    leans = {}
    for s in receipt['slots'].values():
        for c in s['clues']:
            if c['fired'] and c['strength'] > 0:
                leans.setdefault(c['name'], []).append(c['lean'][pick])
    return {k: (1 if sum(v) / len(v) > 0 else -1) for k, v in leans.items()}


# ───────────────────────── the counting state ─────────────────────────
class Counts:
    def __init__(self, prior_n=PRIOR_N, answer_weight=ANSWER_WEIGHT, start=None):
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

    def learn(self, marks, pick=None):
        if pick in self.picks:
            self.picks[pick] += 1
        for k, m in marks.items():
            if k in self.hits:
                if m > 0:
                    self.hits[k] += 1
                else:
                    self.misses[k] += 1


# ───────────────────────── reading the diary ─────────────────────────
def usable_answers(receipts, answers):
    """[(receipt, pick, shown)] in time order: real answers to one of the four options, shown properly."""
    ck.attach_answers(receipts, answers)
    out = []
    for r in receipts:
        a = r.get('answer')
        if a and a.get('pick') in sc.OPTIONS and r.get('slots_with_data'):
            out.append((r, a['pick'], r.get('shown') or {}))
    return sorted(out, key=lambda x: x[0]['answer'].get('at') or x[0]['t'])


def replay(receipts, answers, prior_n=PRIOR_N, answer_weight=ANSWER_WEIGHT, start=None):
    """Predict first, then learn, one answer at a time. Returns (Counts, log) where log has one dict per answer."""
    cnt = Counts(prior_n, answer_weight, start)
    base_w = dict(cnt.start)
    log = []
    for r, pick, shown in usable_answers(receipts, answers):
        _, order, guess = row_spread(r, cnt.weights(), cnt.base())
        _, _, plain = row_spread(r, base_w)                  # what the untouched rule guesses would have said
        log.append({'t': r['t'], 'at': r['answer']['at'], 'pick': pick, 'label': r['answer'].get('label'), 'guess': guess,
                    'right': guess == pick, 'plain_guess': plain, 'plain_right': plain == pick,
                    'swapped': bool(shown.get('swapped')),
                    'first_shown': (shown.get('list') or [None])[0], 'marks': row_marks(r, pick)})
        cnt.learn(log[-1]['marks'], pick)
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
    out = {'answers_used': len(log),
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
        L.append('  clue %s: %s -> %s (%d agreed, %d disagreed)' % (k, v['start'], v['now'], v['hits'], v['misses']))
    return '\n'.join(L)


def pct(x):
    return 'n/a' if x is None else '%d%%' % round(100 * x)


# ───────────────────────── saving ─────────────────────────
def save_weights(data_dir, cnt, summ, keep_days=7, now=None):
    now = now or time.time()
    w = cnt.weights()
    version = 'ln1-%s-%d' % (datetime.date.fromtimestamp(now).isoformat(), summ['answers_used'])
    doc = {'version': version, 'learn_version': LEARN_VERSION, 'made_at': now, 'prior_n': cnt.prior_n,
           'answer_weight': cnt.aw, 'base': cnt.base(), 'weights': w, 'hits': cnt.hits, 'misses': cnt.misses}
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
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1)
    os.replace(tmp, path)
    with open(os.path.join(data_dir, 'learn_log.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'t': now, 'type': 'learn', 'version': version, 'answers_used': summ['answers_used'],
                            'accuracy_learning': summ['accuracy_learning'],
                            'accuracy_plain_rule_guess': summ['accuracy_plain_rule_guess'],
                            'net_ready': summ['net_ready']}) + '\n')
    return doc


def run(data_dir, prior_n=PRIOR_N, answer_weight=ANSWER_WEIGHT, keep_days=7, save=True):
    receipts = ck.read_jsonl(os.path.join(data_dir, 'receipts.jsonl'))
    answers = ck.read_jsonl(os.path.join(data_dir, 'answers.jsonl'))
    cnt, log = replay(receipts, answers, prior_n, answer_weight)
    summ = summary(log, cnt)
    if save and log:
        save_weights(data_dir, cnt, summ, keep_days)
    return cnt, log, summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('run', 'report'))
    ap.add_argument('data_dir', nargs='?', default=os.path.dirname(HERE))
    ap.add_argument('--prior', type=float, default=PRIOR_N)
    ap.add_argument('--answer-weight', type=float, default=ANSWER_WEIGHT)
    ap.add_argument('--keep-days', type=int, default=7)
    a = ap.parse_args(argv)
    cnt, log, summ = run(a.data_dir, a.prior, a.answer_weight, a.keep_days, save=(a.cmd == 'run'))
    print(words(summ))
    if a.cmd == 'run' and log:
        print('weights written to %s' % os.path.join(a.data_dir, 'weights.json'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
