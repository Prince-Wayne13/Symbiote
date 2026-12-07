"""CK1: setup labels, the check-in prompt, and saving your answers (Design 5.16 stages F and G; R-10, R-13, R-14, R-19).
This file is the LOGIC. It draws nothing; the mascot bubble and the setup page call it (next step). A plain terminal
version is included so answers can start now:

    python learning/symbiote_checkin.py options                     what each option means (the words the setup page uses)
    python learning/symbiote_checkin.py labels list|add|remove      your own labels, each under one of the four kinds
    python learning/symbiote_checkin.py ask [data_dir]              ask once in the terminal, save the answer
    python learning/symbiote_checkin.py run [data_dir]              watch the data files and ask at good moments (R-10)
    python learning/symbiote_checkin.py attach receipts.jsonl answers.jsonl    put each answer beside its guess

What it saves, in the data folder:  setup.json (labels), answers.jsonl (one line per question), checkin_state.json.
Every answer line keeps the list shown, its order, whether the first two were swapped, your pick, your label, and
the guess it was a reply to, so learning can use only answers where the prompt was shown properly (Algorithm Structure 6).
Every number is a guess to tune on real days (R-10).
"""
import os, sys, json, time, random, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')     # the data folder (SH8), not the program folder
KINDS = ('learning', 'doing', 'resting', 'stuck')
NAMES = {'learning': 'Learning', 'doing': 'Doing', 'resting': 'Resting', 'stuck': 'Stuck',
         'something_else': 'Something else', 'skip': 'Skip'}
# The words setup shows before you write your labels (R-19.3). Plain, with examples, for anyone.
EXPLAIN = {
    'learning': 'Taking something in. Reading, a lecture, revision, watching a tutorial, studying.',
    'doing': 'Making or finishing something. Work, coding, invoices, emails, spreadsheets, logo design, editing.',
    'resting': 'A break or free time. Music, videos for fun, chatting, games, scrolling for no reason.',
    'stuck': 'Lost or confused. You keep trying and it does not work, or you do not know what to do next.',
}
OTHER = 'Other'
# how many votes one real answer is worth to the learner (the starting rule itself is worth 6), B-9
ANSWER_SPEEDS = {'slow': 1.5, 'normal': 3.0, 'fast': 6.0}

# when to ask (R-10), all guesses
ASK_EVERY = (10 * 60, 15 * 60)       # seconds between questions
ASK_SOONER = 6 * 60                  # when the guess has no clear lead
MAX_OVERDUE = 10 * 60                # after this long past due, any quiet moment will do
QUIET_SECS = 3.0                     # no key or mouse for this long counts as "not typing or scrolling"
SWAP_CHANCE = 0.2                    # now and then the first two options swap, to see whether position steers you
IGNORE_AFTER = 60                    # seconds before an unanswered bubble counts as ignored
FIRST_ASK_AFTER = 15 * 60            # the very first question comes this long after the mascot first appears
MAX_SLOWDOWN = 4                     # after many ignores, ask at most this many times less often


# ---------------------------------------------------------------- setup (stage F)
def clean_name(s):
    s = ' '.join(str(s or '').split())
    return s[:40]


def clean_setup(raw):
    """A setup is {'labels': [{'name', 'kind', 'apps': [lower-case .exe names]}]} plus, when answered:
    'study_folders': [folder paths or names], 'pdf_program': 'x.exe' or 'browser', 'answer_speed': slow|normal|fast.
    Bad entries are dropped, not guessed."""
    out, seen = [], set()
    for lb in (raw or {}).get('labels', []) if isinstance(raw, dict) else []:
        if not isinstance(lb, dict):
            continue
        name, kind = clean_name(lb.get('name')), str(lb.get('kind') or '').lower()
        if not name or kind not in KINDS or name.lower() in seen or name.lower() == OTHER.lower():
            continue
        seen.add(name.lower())
        apps = sorted({str(a).strip().lower() for a in (lb.get('apps') or []) if str(a).strip().lower().endswith('.exe')})
        out.append({'name': name, 'kind': kind, 'apps': apps})
    res = {'labels': out}
    if not isinstance(raw, dict):
        return res
    folders = raw.get('study_folders')
    if isinstance(folders, list):
        clean = []
        for d in folders:
            d = str(d).strip().strip('"')[:300] if isinstance(d, str) else ''
            if d and d not in clean:
                clean.append(d)
        if clean:
            res['study_folders'] = clean[:20]
    pdf = str(raw.get('pdf_program') or '').strip().lower()[:80]
    if pdf == 'browser' or pdf.endswith('.exe'):
        res['pdf_program'] = pdf
    speed = raw.get('answer_speed')
    if speed in ANSWER_SPEEDS:
        res['answer_speed'] = speed
    return res


def load_setup(path):
    try:
        with open(path, encoding='utf-8') as f:
            return clean_setup(json.load(f))
    except (OSError, ValueError):
        return {'labels': []}


def save_setup(path, setup):
    setup = clean_setup(setup)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(setup, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return setup


def app_lists(setup):
    """The lists the clue `app_label` reads: {'doing': [exe...], 'learning': [exe...]} (the other kinds have no clue yet).
    A program on two labels of different kinds is on both lists, so it starts with equal weight for each (R-14.3)."""
    out = {'doing': set(), 'learning': set()}
    for lb in setup.get('labels', []):
        if lb['kind'] in out:
            out[lb['kind']].update(lb['apps'])
    return {k: sorted(v) for k, v in out.items()}


def tag_kinds(setup):
    """The table the clue `browser_tag_mine` reads: {label name in lower case: [kinds]}. A page you tagged with a label's
    name leans toward that label's kind. A name under two kinds has two entries and the clue then says nothing."""
    out = {}
    for lb in setup.get('labels', []):
        ks = out.setdefault(str(lb['name']).strip().lower(), [])
        if lb['kind'] not in ks:
            ks.append(lb['kind'])
    return out


# ---------------------------------------------------------------- the prompt (stage G)
def build_prompt(guess_order, setup=None, rng=None, swap_chance=SWAP_CHANCE):
    """The first row: the guess first, then the rest in order, no percentages, then Something else and Skip. The first
    two are swapped now and then; `swapped` records it. `guess_order` is the receipt's `order` (None when there was no guess)."""
    rng = rng or random
    order = [o for o in (guess_order or []) if o in KINDS]
    order += [k for k in KINDS if k not in order]
    guess = order[0] if guess_order else None
    swapped = bool(guess_order) and rng.random() < swap_chance
    shown = list(order)
    if swapped:
        shown[0], shown[1] = shown[1], shown[0]
    return {'guess': guess, 'order': order, 'swapped': swapped, 'shown': shown + ['something_else', 'skip'],
            'labels': [lb['name'] + '|' + lb['kind'] for lb in (setup or {}).get('labels', [])]}


def second_row(kind, setup):
    """Your labels of the kind you picked, then Other. Empty when you have none of that kind: one tap is enough (R-19.1)."""
    names = [lb['name'] for lb in (setup or {}).get('labels', []) if lb['kind'] == kind]
    return names + [OTHER] if names else []


# ---------------------------------------------------------------- saving
def append_line(path, rec):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def record_answer(path, prompt, pick, label=None, shown_at=None, answered_at=None, row_t=None):
    """pick: one of KINDS, 'something_else', 'skip'. label: a label name, 'Other', or None (no second row, or not tapped)."""
    assert pick in KINDS + ('something_else', 'skip'), pick
    rec = {'type': 'skip' if pick == 'skip' else 'answer', 'shown_at': shown_at or time.time(),
           'answered_at': answered_at or time.time(), 'row_t': row_t, 'guess': prompt.get('guess'), 'order': prompt.get('order'),
           'swapped': prompt.get('swapped'), 'list': prompt.get('shown'), 'pick': pick,
           'label': label if pick in KINDS else None, 'shown_ok': True}
    append_line(path, rec)
    return rec


def record_ignored(path, prompt, shown_at, row_t=None):
    rec = {'type': 'ignored', 'shown_at': shown_at, 'answered_at': None, 'row_t': row_t, 'guess': prompt.get('guess'),
           'order': prompt.get('order'), 'swapped': prompt.get('swapped'), 'list': prompt.get('shown'), 'pick': None,
           'label': None, 'shown_ok': True}
    append_line(path, rec)
    return rec


class CheckinFlow:
    """The bubble's steps with no drawing, so the mascot only has to show `question()` and `buttons()` and call `tap(key)`.
    Stage 'first' (Learning, Doing, Resting, Stuck, Something else, Skip) -> stage 'second' (your labels of that kind and
    Other; only when you have some, R-19.1) -> stage 'done'. Nothing is saved until the flow ends, so one question gives
    exactly one line in answers.jsonl:
      - a first tap with no second row, Something else, or Skip: saved at once
      - a first tap with a second row, then a second tap: saved with the label (or 'Other')
      - a first tap and then no second tap by `expire()`: the first tap still counts, label None (R-19.4)
      - no first tap by `expire()`: an ignored bubble (R-10)"""

    def __init__(self, data_dir, receipt=None, rng=None, now=time.time):
        self.data_dir, self.receipt, self.now = data_dir, receipt, now
        self.setup = load_setup(os.path.join(data_dir, 'setup.json'))
        self.prompt = build_prompt(guess_order(receipt), self.setup, rng)
        self.shown_at = now()
        self.stage, self.pick, self.record = 'first', None, None
        self.row_t = receipt['t'] if receipt else None

    def question(self):
        if self.stage == 'second':
            return 'Which of your things is this for?'
        return 'What are you doing now?'

    def buttons(self):
        """[(key, text)] for the current stage. Keys are what `tap` takes."""
        if self.stage == 'first':
            return [(o, NAMES[o]) for o in self.prompt['shown']]
        if self.stage == 'second':
            return [(t, t) for t in second_row(self.pick, self.setup)]
        return []

    def _save(self, label=None):
        path = os.path.join(self.data_dir, 'answers.jsonl')
        if self.pick is None:
            self.record = record_ignored(path, self.prompt, self.shown_at, self.row_t)
        else:
            self.record = record_answer(path, self.prompt, self.pick, label, self.shown_at, self.now(), self.row_t)
        self.stage = 'done'
        return self.record

    def tap(self, key):
        """Returns the stage now: 'first' (a key that is not on offer is ignored), 'second' or 'done'."""
        if key not in dict(self.buttons()):
            return self.stage
        if self.stage == 'first':
            self.pick = key
            if key in KINDS and second_row(key, self.setup):
                self.stage = 'second'
            else:
                self._save()
        else:
            self._save(label=key)
        return self.stage

    def expire(self):
        """Time ran out (IGNORE_AFTER) or the bubble was closed. Saves what there is; safe to call twice."""
        if self.stage != 'done':
            self._save()
        return self.record

    def answered(self):
        """For the Scheduler: a real answer resets the ignored streak; ignored or Skip makes the next ask rarer."""
        return bool(self.record) and self.record['type'] == 'answer'


def read_jsonl(path):
    try:
        with open(path, encoding='utf-8') as f:
            out = []
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
            return out
    except OSError:
        return []


def attach_answers(receipts, answers):
    """Put each answer beside the receipt of the 5-minute row it was given in (fills `shown` and `answer`). Only real
    answers shown properly are used. Returns how many were attached."""
    n = 0
    for a in answers:
        if a.get('type') != 'answer' or not a.get('shown_ok') or a.get('shown_at') is None:
            continue
        for r in receipts:
            if r['t'] <= a['shown_at'] < r['t'] + 300:
                r['shown'] = {'list': a['list'], 'order': a['order'], 'swapped': a['swapped']}
                r['answer'] = {'pick': a['pick'], 'label': a['label'], 'at': a['answered_at']}
                n += 1
                break
    return n


# ---------------------------------------------------------------- when to ask (R-10)
class Scheduler:
    """Three checks, all must say yes: enough time has passed; it is a quiet moment right after a program switch; it is
    worth asking (an unsure guess can ask sooner). After ignores, the next ask comes at a different kind of moment and
    less often. State is a small dict so it can be saved between runs."""

    def __init__(self, state=None, rng=None):
        self.rng = rng or random
        self.s = {'last_asked': 0.0, 'ignored_streak': 0, 'last_exe': None, 'exe_at_ask': None, 'wait': None}
        self.s.update(state or {})
        if self.s['wait'] is None:
            self.s['wait'] = self.rng.uniform(*ASK_EVERY)

    def due_in(self, now, guess_clear=True):
        wait = self.s['wait'] * min(MAX_SLOWDOWN, 1 + self.s['ignored_streak'])
        if not guess_clear:
            wait = min(wait, ASK_SOONER)
        return self.s['last_asked'] + wait - now

    def update(self, now, exe, idle, away=False, guess_clear=True):
        """Call with every new front reading. Returns True when it is time to ask now."""
        switched = self.s['last_exe'] is not None and exe != self.s['last_exe']
        self.s['last_exe'] = exe
        if away or not exe or idle is None or idle < QUIET_SECS:
            return False
        late = self.due_in(now, guess_clear)
        if late > 0:
            return False
        if self.s['ignored_streak'] and exe == self.s['exe_at_ask'] and -late < MAX_OVERDUE:
            return False                                   # a different moment from the ignored one
        return switched or -late >= MAX_OVERDUE

    def asked(self, now, exe):
        self.s.update(last_asked=now, exe_at_ask=exe, wait=self.rng.uniform(*ASK_EVERY))

    def result(self, answered):
        """A real answer resets the streak; an ignored bubble or a Skip makes the next ask rarer."""
        self.s['ignored_streak'] = 0 if answered else self.s['ignored_streak'] + 1


def load_state(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, sched):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(sched.s, f)
    os.replace(tmp, path)


# ---------------------------------------------------------------- the terminal version
def current_guess(data_dir, now=None):
    """The guess for the 15 minutes before now, with your setup and what has been learned. When the readers have written
    nothing in those minutes there is no guess (old data never stands in for now). Writes nothing."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import symbiote_measure as M, symbiote_guess as G
    now = now or time.time()
    local = os.path.join(data_dir, 'events.jsonl')
    rows, _, _ = M.build_table(data_dir, since=now - (G.WINDOW_MINUTES + 10) * 60, events=[local] if os.path.exists(local) else None)
    model = G.model_for(data_dir)
    return G.window_receipt(rows, now, G.context_for(data_dir, model), model['weights'], model['version'], model['base'])


def guess_order(receipt):
    """The receipt's order, or None when there is no real guess: no chances, or every option tied (a thin row, where the
    order is only the tie order and must not be shown as if it were a guess)."""
    ch = (receipt or {}).get('chances')
    if not ch or max(ch.values()) - min(ch.values()) < 1e-6:
        return None
    if receipt.get('margin') is not None and receipt.get('guess') is None:     # the top two are too close to call (B-10)
        return None
    return receipt.get('order')


def ask_console(data_dir, receipt=None, input_fn=input, print_fn=print, rng=None):
    """Ask once in the terminal. Returns the saved record."""
    setup = load_setup(os.path.join(data_dir, 'setup.json'))
    prompt = build_prompt(guess_order(receipt), setup, rng)
    shown_at = time.time()
    print_fn('\nWhat are you doing now?')
    for i, o in enumerate(prompt['shown'], 1):
        print_fn('  %d. %s' % (i, NAMES[o]))
    pick = _choose(input_fn, len(prompt['shown']))
    if pick is None:
        return record_ignored(os.path.join(data_dir, 'answers.jsonl'), prompt, shown_at, receipt['t'] if receipt else None)
    pick = prompt['shown'][pick]
    label = None
    row2 = second_row(pick, setup) if pick in KINDS else []
    if row2:
        print_fn('Which of your things is this for?')
        for i, o in enumerate(row2, 1):
            print_fn('  %d. %s' % (i, o))
        k = _choose(input_fn, len(row2))
        label = row2[k] if k is not None else None
    return record_answer(os.path.join(data_dir, 'answers.jsonl'), prompt, pick, label, shown_at, time.time(),
                         receipt['t'] if receipt else None)


def _choose(input_fn, n):
    try:
        v = input_fn('number (Enter to ignore): ').strip()
    except EOFError:
        return None
    if not v:
        return None
    try:
        k = int(v) - 1
    except ValueError:
        return None
    return k if 0 <= k < n else None


def last_front(data_dir):
    rows = read_jsonl(os.path.join(data_dir, 'front.jsonl'))
    return rows[-1] if rows else None


def run(data_dir, poll=2.0, once_for_test=None):
    """Watch front.jsonl, ask in the terminal at good moments, save answers. Stop with Ctrl+C."""
    st_path = os.path.join(data_dir, 'checkin_state.json')
    sched = Scheduler(load_state(st_path))
    print('Check-in running. It asks about every 10 to 15 minutes. Ctrl+C stops it.')
    try:
        while True:
            f = last_front(data_dir)
            now = time.time()
            if f and now - f['t'] < 90:
                if sched.update(now, f.get('exe'), f.get('idle'), bool(f.get('away'))):
                    rc = current_guess(data_dir)
                    sched.asked(now, f.get('exe'))
                    rec = ask_console(data_dir, rc)
                    sched.result(rec['type'] == 'answer')
                    save_state(st_path, sched)
            time.sleep(poll)
    except KeyboardInterrupt:
        print('stopped')


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('options')
    lb = sub.add_parser('labels')
    lb.add_argument('action', choices=['list', 'add', 'remove'])
    lb.add_argument('name', nargs='?')
    lb.add_argument('kind', nargs='?')
    lb.add_argument('--apps', nargs='*', default=[])
    lb.add_argument('--dir', default=ROOT)
    for c in ('ask', 'run'):
        p = sub.add_parser(c)
        p.add_argument('data_dir', nargs='?', default=ROOT)
    at = sub.add_parser('attach')
    at.add_argument('receipts')
    at.add_argument('answers')
    a = ap.parse_args(argv)
    if a.cmd == 'options':
        for k in KINDS:
            print('%-9s %s' % (NAMES[k], EXPLAIN[k]))
        print('%-9s %s' % ('Something else', 'None of these fits.'))
        print('%-9s %s' % ('Skip', 'Not now.'))
    elif a.cmd == 'labels':
        path = os.path.join(a.dir, 'setup.json')
        setup = load_setup(path)
        if a.action == 'list':
            for l in setup['labels']:
                print('%-20s %-9s %s' % (l['name'], NAMES[l['kind']], ' '.join(l['apps'])))
        elif a.action == 'add':
            if not a.name or a.kind not in KINDS:
                print('usage: labels add "name" %s [--apps code.exe excel.exe]' % '|'.join(KINDS))
                return 2
            setup['labels'] = [l for l in setup['labels'] if l['name'].lower() != a.name.lower()] + [{'name': a.name, 'kind': a.kind, 'apps': a.apps}]
            save_setup(path, setup)
        else:
            setup['labels'] = [l for l in setup['labels'] if l['name'].lower() != (a.name or '').lower()]
            save_setup(path, setup)
    elif a.cmd == 'ask':
        ask_console(a.data_dir, current_guess(a.data_dir))
    elif a.cmd == 'run':
        run(a.data_dir)
    else:
        recs = read_jsonl(a.receipts)
        n = attach_answers(recs, read_jsonl(a.answers))
        with open(a.receipts + '.tmp', 'w', encoding='utf-8') as f:
            for r in recs:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(a.receipts + '.tmp', a.receipts)
        print('%d answers attached to %d receipts' % (n, len(recs)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
