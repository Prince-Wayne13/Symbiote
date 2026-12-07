import os, sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
import symbiote_clues as sc
import symbiote_guess as sg
import symbiote_learn as ln
from test_guess import slot, inp


def receipt(t, **kw):
    row = {'t': t, 'slots': {str(i): slot(**kw) for i in range(3)}}
    return sg.guess_row(row)


def answer(rc, pick, shown_at=None, swapped=False, order=None):
    return {'type': 'answer', 'shown_ok': True, 'shown_at': shown_at or rc['t'] + 10, 'answered_at': (shown_at or rc['t'] + 10) + 5,
            'pick': pick, 'label': None, 'list': order or list(sc.OPTIONS), 'order': order or list(sc.OPTIONS), 'swapped': swapped}


def typing_rows(n, t0=1_000_000):
    return [receipt(t0 + 300 * i, input=inp(typing_keys=40), input_n=1) for i in range(n)]


def test_no_answers_means_nothing_learned():
    cnt, log = ln.replay(typing_rows(3), [])
    assert log == [] and cnt.weights() == {k: v[1] for k, v in sc.CLUES.items()}


def test_clue_that_agrees_with_your_answers_gets_stronger_and_one_that_disagrees_weaker():
    rows = typing_rows(6)
    # typing_share leans Doing. You say Doing: it gains. You say Resting: it loses.
    cnt, _ = ln.replay(rows, [answer(r, 'doing') for r in rows])
    assert cnt.weights()['typing_share'] > sc.CLUES['typing_share'][1]
    rows = typing_rows(6)
    cnt, _ = ln.replay(rows, [answer(r, 'resting') for r in rows])
    assert cnt.weights()['typing_share'] < sc.CLUES['typing_share'][1]


def test_answers_count_more_than_the_rule_guess_and_the_numbers_are_countable():
    rows = typing_rows(1)
    cnt, _ = ln.replay(rows, [answer(rows[0], 'doing')], prior_n=6, answer_weight=3)
    s0 = sc.CLUES['typing_share'][1]
    assert cnt.hits['typing_share'] == 1
    assert abs(cnt.weights()['typing_share'] - (6 * s0 + 3) / (6 + 3)) < 1e-3
    cnt2, _ = ln.replay(typing_rows(1), [answer(rows[0], 'doing')], prior_n=6, answer_weight=6)
    assert cnt2.weights()['typing_share'] > cnt.weights()['typing_share']      # a heavier answer moves it further


def test_predicts_first_then_learns():
    rows = typing_rows(8)
    _, log = ln.replay(rows, [answer(r, 'resting') for r in rows])
    # the first guess is made before it has seen any answer, so it equals the plain rule guess and is wrong
    assert log[0]['guess'] == log[0]['plain_guess'] == 'doing' and not log[0]['right']
    # the plain rule guess never changes, so it stays wrong on identical rows; learning must end up better than it
    assert all(not x['plain_right'] for x in log)
    assert sum(x['right'] for x in log) > 0 and log[-1]['guess'] == 'resting'


def test_only_real_answers_to_the_four_options_are_used():
    rows = typing_rows(4)
    ans = [answer(rows[0], 'something_else'), {'type': 'skip', 'shown_ok': True, 'shown_at': rows[1]['t'] + 5, 'pick': 'skip'},
           {'type': 'ignored', 'shown_ok': True, 'shown_at': rows[2]['t'] + 5, 'pick': None}]
    bad = answer(rows[3], 'doing'); bad['shown_ok'] = False
    cnt, log = ln.replay(rows, ans + [bad])
    assert log == []


def test_a_silent_clue_is_not_marked():
    rows = [receipt(1_000_000, input=inp(typing_keys=0), input_n=1)]
    marks = ln.row_marks(rows[0], 'learning')
    assert 'typing_share' not in marks


def test_rescoring_changes_strength_but_not_what_was_measured():
    rc = typing_rows(1)[0]
    recs = rc['slots']['0']['clues']
    new = ln.rescore_slot(recs, {'typing_share': 0.1})
    a = {r['name']: r for r in recs}['typing_share']; b = {r['name']: r for r in new}['typing_share']
    assert b['measure'] == a['measure'] and b['fired'] == a['fired'] and b['strength'] < a['strength']


def test_run_saves_weights_history_and_log_and_guess_can_use_them(tmp_path):
    rows = typing_rows(6)
    d = str(tmp_path)
    with open(os.path.join(d, 'receipts.jsonl'), 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    with open(os.path.join(d, 'answers.jsonl'), 'w') as f:
        for r in rows:
            f.write(json.dumps(answer(r, 'doing')) + '\n')
    cnt, log, summ = ln.run(d)
    assert summ['answers_used'] == 6 and os.path.exists(os.path.join(d, 'weights.json')) and os.path.exists(os.path.join(d, 'learn_log.jsonl'))
    ln.run(d)                                                  # second run keeps yesterday's copy, does not double count
    assert os.path.isdir(os.path.join(d, 'weights_history'))
    w, version = sc.load_weights(os.path.join(d, 'weights.json'))
    assert w['typing_share'] > sc.CLUES['typing_share'][1] and version.startswith('ln1-')
    assert 'No answers' not in ln.words(summ)


def test_net_ready_needs_75_percent_over_enough_answers():
    rows = typing_rows(25)
    _, log = ln.replay(rows, [answer(r, 'doing') for r in rows])
    s = ln.summary(log, ln.Counts())
    assert s['net_ready'] is True and s['recent_n'] == 20
    _, log = ln.replay(rows[:5], [answer(r, 'doing') for r in rows[:5]])
    assert ln.summary(log, ln.Counts())['net_ready'] is False       # too few answers


def test_swap_is_reported():
    rows = typing_rows(3)
    order = ['resting', 'doing', 'learning', 'stuck']
    ans = [answer(r, 'resting', swapped=True, order=order) for r in rows]
    _, log = ln.replay(rows, ans)
    s = ln.summary(log, ln.Counts())
    assert s['swapped_answers'] == 3 and s['tapped_top_when_swapped'] == 3
