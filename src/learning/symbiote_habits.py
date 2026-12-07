"""SH6: what Symbiote has learned and why, in plain words, without opening files. Reads only; changes nothing.

report(data_dir) is what the habits page shows:
  now        the guess for the last 15 minutes and the clues behind it
  learned    your answers replayed through the same counting learner the daily loop uses (symbiote_learn.py), so
             today's answers show at once; the guesses in use change at the daily run
  history    your latest answers: what it would have guessed, which clues it saw, and what each answer moved
  programs   how often each program was used and what you said it is for
"Why" here means which clues Symbiote saw. It does not know your reasons.
"""
import os, json, time

import symbiote_checkin as ck
import symbiote_clues as sc
import symbiote_cycle as cy
import symbiote_guess as sg
import symbiote_learn as ln
import symbiote_measure as sm
import symbiote_programs as pr

HISTORY_SHOWN = 15
CLUE_WORDS = {
    'app_label': 'The program in front is on one of your lists',
    'page_pdf': 'A PDF was open in the browser',
    'page_video_sound': 'A video was playing',
    'page_ai_chat': 'An AI chat page was open',
    'page_social': 'A social media page was open',
    'page_mail': 'Your mail was open',
    'page_title_resting': 'The page title had words that sound like time off',
    'page_title_learning': 'The page title had words that sound like studying',
    'sound_on': 'Sound was playing and you were not typing',
    'typing_share': 'You were typing',
    'backspace_heavy': 'You deleted a lot while typing',
    'scroll_slow': 'You scrolled slowly with little typing',
    'scroll_back': 'You scrolled down and back up',
    'cursor_still': 'The mouse and keyboard were almost still',
    'idle_long': 'You were away from the computer',
    'switch_many': 'You switched programs many times',
    'click_burst': 'You clicked the same spot again and again',
    'file_edit': 'You changed or made a file',
    'file_open_no_edit': 'You opened a file and did not change it',
    'file_open_burst': 'You opened several files quickly',
    'study_file': 'A file from your study folders was in use',
    'front_file_hot': 'The file in front is one you use a lot',
    'front_file_loop': 'You keep coming back to this file',
    'co_edit_group': 'This file is usually changed together with others',
    'pdf_reader': 'Your PDF program was in front',
    'browser_tag_mine': 'The page has a tag you gave it',
    'layout_split': 'Two pages were side by side',
    'mouse_heavy': 'You moved or dragged the mouse a lot',
    'time_of_day': 'Your habit at this time of day',
}
PART_WORDS = {'night': 'Night (00:00 to 06:00)', 'morning': 'Morning (06:00 to 12:00)',
              'afternoon': 'Afternoon (12:00 to 18:00)', 'evening': 'Evening (18:00 to 24:00)'}

_cache = {}


def words(name):
    return CLUE_WORDS.get(name, name.replace('_', ' '))


def seen_clues(receipt, tod=None):
    """The clues that were on in a receipt: [{clue, words, minutes, toward: [kinds]}], strongest first."""
    found = {}
    for slot in receipt.get('slots', {}).values():
        for c in ln.rescore_slot(slot['clues'], {}, tod):
            if not c['fired'] or c['strength'] <= 0:
                continue
            f = found.setdefault(c['name'], {'minutes': 0, 'force': 0.0, 'lean': {o: 0.0 for o in sc.OPTIONS}})
            f['minutes'] += 1
            f['force'] += c['strength'] * max(abs(v) for v in c['lean'].values())
            for o in sc.OPTIONS:
                f['lean'][o] += c['lean'][o]
    out = []
    for name, f in sorted(found.items(), key=lambda kv: -kv[1]['force']):
        toward = [o for o in sorted(sc.OPTIONS, key=lambda o: -f['lean'][o]) if f['lean'][o] > 0]
        out.append({'clue': name, 'words': words(name), 'minutes': f['minutes'], 'toward': toward})
    return out


def now_part(data_dir, now):
    try:
        rc = ck.current_guess(data_dir, now)
    except Exception as ex:
        cy.logger(data_dir).exception('habits: could not work out the current guess')
        return {'error': 'The current guess could not be worked out (%s).' % type(ex).__name__}
    model = sg.model_for(data_dir)
    guess = rc['guess'] if ck.guess_order(rc) else None
    why_none = None
    if not guess:
        if not rc['slots_with_data']:
            why_none = 'Nothing was recorded in the last %d minutes.' % sg.WINDOW_MINUTES
        elif rc.get('thin'):
            why_none = 'Only %d of the last %d minutes have data; %d are needed.' % (rc['slots_with_data'], sg.WINDOW_MINUTES, sg.WINDOW_MIN_SLOTS)
        else:
            why_none = 'The top two are too close to call.'
    return {'guess': guess, 'why_none': why_none, 'chances': rc['chances'], 'clues': seen_clues(rc, model.get('tod'))}


def _stamp(path):
    try:
        s = os.stat(path)
        return s.st_mtime_ns, s.st_size
    except OSError:
        return None


def replayed(data_dir):
    """(counts, log, receipts) from your answers, using a fresh time table. Kept until the answers or setup change."""
    key = (data_dir, _stamp(os.path.join(data_dir, 'answers.jsonl')), _stamp(os.path.join(data_dir, 'setup.json')))
    if _cache.get('key') == key:
        return _cache['value']
    answers = ck.read_jsonl(os.path.join(data_dir, 'answers.jsonl'))
    times = [a['shown_at'] for a in answers if isinstance(a.get('shown_at'), (int, float))]
    rows = []
    if times:
        local = os.path.join(data_dir, 'events.jsonl')
        rows = sm.build_table(data_dir, since=min(times) - (sg.WINDOW_MINUTES + 10) * 60, events=[local] if os.path.exists(local) else None)[0]
    ctx = sg.context_for(data_dir)
    speed = ck.load_setup(os.path.join(data_dir, 'setup.json')).get('answer_speed')
    cnt, log = ln.replay([], answers, answer_weight=ck.ANSWER_SPEEDS.get(speed, ln.ANSWER_WEIGHT), rows=rows, ctx=ctx)
    receipts = {a['at']: r for r, a in ln.usable_answers([], answers, rows, ctx)}
    _cache.update(key=key, value=(cnt, log, receipts, answers))
    return _cache['value']


def programs_part(data_dir):
    counts, told = pr.uses(data_dir), pr.history(data_dir)
    setup = ck.load_setup(os.path.join(data_dir, 'setup.json'))
    out = []
    for exe, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if exe in pr.NOT_ASKED or exe in sc.BROWSERS:
            continue
        things = [{'name': lb['name'], 'kind': lb['kind']} for lb in setup['labels'] if exe in lb['apps']]
        if things:
            state = 'listed'
        elif exe == setup.get('pdf_program'):
            state = 'pdf'
        elif exe in told:
            state = 'new' if told[exe]['answer'] == 'new' else 'asked'
        else:
            state = 'ready' if n >= pr.ASK_AFTER_USES else 'counting'
        out.append({'exe': exe, 'name': pr.friendly(exe), 'uses': n, 'state': state, 'things': things})
    return out


def report(data_dir, now=None):
    now = now or time.time()
    cnt, log, receipts, answers = replayed(data_dir)
    summ = ln.summary(log, cnt)
    weights = cnt.weights()
    clues = [{'words': words(k), 'start': v['start'], 'now': v['now'], 'agreed': v['hits'], 'disagreed': v['misses']}
             for k, v in summ['clues'].items()]
    times = []
    for part, lean in cnt.tod().items():
        times.append({'part': PART_WORDS[part], 'more': [o for o in sc.OPTIONS if lean[o] >= 0.05],
                      'less': [o for o in sc.OPTIONS if lean[o] <= -0.05]})
    history = []
    for x in reversed(log[-HISTORY_SHOWN:]):
        r = receipts.get(x['at'])
        changes = [{'words': words(k), 'from': a, 'to': b} for k, (a, b) in x['changes'].items() if abs(b - a) >= 0.005]
        history.append({'at': x['at'], 'you': x['pick'], 'label': x['label'], 'guess': x['guess'], 'right': x['right'],
                        'clues': seen_clues(r) if r else [], 'changes': changes})
    count = lambda t: sum(1 for a in answers if a.get('type') == t)
    status = cy.read_status(data_dir)
    return {
        'now': now_part(data_dir, now),
        'answers': {'given': count('answer'), 'skipped': count('skip'), 'ignored': count('ignored'), 'used': len(log)},
        'learned': {'accuracy': summ['accuracy_learning'], 'plain_accuracy': summ['accuracy_plain_rule_guess'],
                    'base': summ['base_now'], 'clues': clues, 'times': times, 'times_need': ln.TOD_MIN,
                    'clues_total': len(weights)},
        'history': history,
        'programs': programs_part(data_dir),
        'ask_after': pr.ASK_AFTER_USES,
        'daily_run': status.get('at'),
    }
