"""CK1: setup labels, the two-row prompt, saving answers, when to ask (R-10, R-13, R-19)."""
import os, sys, json, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
import symbiote_checkin as K


SETUP = {'labels': [
    {'name': 'Exam revision', 'kind': 'learning', 'apps': ['acrord32.exe']},
    {'name': 'Invoices', 'kind': 'doing', 'apps': ['excel.exe', 'EXCEL.EXE']},
    {'name': 'Logo design', 'kind': 'doing', 'apps': ['photoshop.exe']},
]}


def test_setup_is_cleaned_not_guessed():
    s = K.clean_setup({'labels': [
        {'name': '  Invoices  ', 'kind': 'Doing', 'apps': ['EXCEL.EXE', 'notanapp', '']},
        {'name': 'invoices', 'kind': 'doing', 'apps': []},          # same name again: dropped
        {'name': 'Reading', 'kind': 'hobby', 'apps': []},           # not one of the four kinds: dropped
        {'name': 'Other', 'kind': 'doing', 'apps': []},             # "Other" is reserved
        {'name': '', 'kind': 'doing'}, 'junk', None]})
    assert s == {'labels': [{'name': 'Invoices', 'kind': 'doing', 'apps': ['excel.exe']}]}
    assert K.clean_setup(None) == {'labels': []} and K.clean_setup('x') == {'labels': []}


def test_app_lists_feed_the_app_label_clue_by_kind():
    lists = K.app_lists(K.clean_setup(SETUP))
    assert lists['doing'] == ['excel.exe', 'photoshop.exe'] and lists['learning'] == ['acrord32.exe']


def test_first_row_guess_first_no_percentages_ends_with_else_and_skip():
    p = K.build_prompt(['resting', 'stuck', 'learning', 'doing'], SETUP, rng=random.Random(1), swap_chance=0)
    assert p['shown'] == ['resting', 'stuck', 'learning', 'doing', 'something_else', 'skip']
    assert p['guess'] == 'resting' and p['swapped'] is False
    assert not any(isinstance(x, (int, float)) for x in p['shown'])


def test_first_two_are_swapped_now_and_then_and_it_is_recorded():
    n = sum(K.build_prompt(['doing', 'learning', 'resting', 'stuck'], rng=random.Random(i), swap_chance=0.2)['swapped'] for i in range(500))
    assert 60 < n < 140                                              # about one in five
    p = K.build_prompt(['doing', 'learning', 'resting', 'stuck'], rng=random.Random(0), swap_chance=1.0)
    assert p['shown'][:2] == ['learning', 'doing'] and p['order'][:2] == ['doing', 'learning'] and p['swapped']


def test_no_guess_still_gives_all_four_and_never_swaps():
    p = K.build_prompt(None, SETUP, rng=random.Random(0), swap_chance=1.0)
    assert p['shown'][:4] == list(K.KINDS) and p['guess'] is None and not p['swapped']


def test_second_row_has_your_labels_of_that_kind_then_other():
    assert K.second_row('doing', SETUP) == ['Invoices', 'Logo design', 'Other']
    assert K.second_row('learning', SETUP) == ['Exam revision', 'Other']
    assert K.second_row('resting', SETUP) == []                      # no labels of this kind: one tap is enough
    assert K.second_row('stuck', {'labels': []}) == []


def test_answer_is_saved_with_the_list_order_swap_and_label(tmp_path):
    p = K.build_prompt(['doing', 'learning', 'resting', 'stuck'], SETUP, rng=random.Random(0), swap_chance=1.0)
    path = str(tmp_path / 'answers.jsonl')
    rec = K.record_answer(path, p, 'doing', 'Invoices', shown_at=1000.0, answered_at=1004.0, row_t=900)
    got = K.read_jsonl(path)[0]
    assert got == rec and got['pick'] == 'doing' and got['label'] == 'Invoices' and got['swapped'] is True
    assert got['list'][-2:] == ['something_else', 'skip'] and got['guess'] == 'doing' and got['type'] == 'answer'


def test_label_is_only_kept_for_the_four_kinds_and_skip_is_a_skip(tmp_path):
    p = K.build_prompt(None, SETUP, rng=random.Random(0))
    path = str(tmp_path / 'a.jsonl')
    assert K.record_answer(path, p, 'something_else', 'Invoices')['label'] is None
    s = K.record_answer(path, p, 'skip')
    assert s['type'] == 'skip' and s['pick'] == 'skip'
    ig = K.record_ignored(path, p, 5.0)
    assert ig['type'] == 'ignored' and ig['pick'] is None


def test_console_ask_two_taps_and_one_tap(tmp_path):
    d = str(tmp_path)
    K.save_setup(os.path.join(d, 'setup.json'), SETUP)
    rc = {'t': 600, 'order': ['doing', 'learning', 'resting', 'stuck'], 'chances': {'doing': 0.5, 'learning': 0.2, 'resting': 0.2, 'stuck': 0.1}}
    said = []
    answers = iter(['1', '2'])                                        # Doing, then "Logo design"
    r = K.ask_console(d, rc, input_fn=lambda _p: next(answers), print_fn=said.append, rng=random.Random(5))
    assert r['pick'] == 'doing' and r['label'] == 'Logo design' and any('Which of your things' in x for x in said)
    r = K.ask_console(d, rc, input_fn=lambda _p: '3', print_fn=said.append, rng=random.Random(5))   # Resting: no labels, one tap
    assert r['pick'] == 'resting' and r['label'] is None
    r = K.ask_console(d, rc, input_fn=lambda _p: '', print_fn=said.append, rng=random.Random(5))    # Enter = ignored
    assert r['type'] == 'ignored'
    assert [x['type'] for x in K.read_jsonl(os.path.join(d, 'answers.jsonl'))] == ['answer', 'answer', 'ignored']


def test_second_tap_skipped_still_counts_as_an_answer(tmp_path):
    d = str(tmp_path)
    K.save_setup(os.path.join(d, 'setup.json'), SETUP)
    answers = iter(['1', ''])                                          # Doing, then ignore the second row
    r = K.ask_console(d, {'t': 0, 'order': ['doing', 'learning', 'resting', 'stuck'], 'chances': {'doing': 0.5, 'learning': 0.2, 'resting': 0.2, 'stuck': 0.1}}, input_fn=lambda _p: next(answers),
                      print_fn=lambda x: None, rng=random.Random(9))
    assert r['type'] == 'answer' and r['label'] is None


def test_answers_attach_to_the_right_receipt_and_ignored_ones_do_not():
    receipts = [{'t': 0, 'shown': None, 'answer': None}, {'t': 300, 'shown': None, 'answer': None}]
    answers = [{'type': 'answer', 'shown_ok': True, 'shown_at': 320.0, 'answered_at': 325.0, 'list': ['doing'], 'order': ['doing'],
                'swapped': False, 'pick': 'doing', 'label': 'Invoices'},
               {'type': 'ignored', 'shown_ok': True, 'shown_at': 10.0, 'answered_at': None}]
    assert K.attach_answers(receipts, answers) == 1
    assert receipts[0]['answer'] is None and receipts[1]['answer']['label'] == 'Invoices'


def sched(**s):
    return K.Scheduler(dict({'last_asked': 0.0, 'wait': 600.0, 'last_exe': 'code.exe'}, **s), rng=random.Random(0))


def test_does_not_ask_too_soon_or_while_typing_or_away():
    s = sched()
    assert not s.update(300, 'chrome.exe', idle=5)                     # only 5 minutes
    assert not s.update(700, 'excel.exe', idle=0.5)                    # due, switched, but typing or scrolling
    assert not s.update(700, 'word.exe', idle=5, away=True)            # away
    assert s.update(700, 'chrome.exe', idle=5)                         # due, just switched, quiet: ask


def test_asks_at_a_program_switch_not_in_the_middle_of_one_program():
    s = sched(last_exe='code.exe')
    assert not s.update(700, 'code.exe', idle=5)                       # due, but no switch and not very late
    assert s.update(700 + K.MAX_OVERDUE, 'code.exe', idle=5)           # very late: any quiet moment will do


def test_unsure_guess_asks_sooner():
    s = sched(wait=900.0)
    assert not s.update(400, 'chrome.exe', idle=5, guess_clear=True)
    s = sched(wait=900.0)
    assert s.update(400, 'chrome.exe', idle=5, guess_clear=False)      # 6 minutes is enough when the guess is unsure


def test_ignored_bubble_asks_later_at_a_different_moment_and_less_often():
    s = sched(wait=600.0, ignored_streak=0)
    s.asked(1000.0, 'chrome.exe')
    s.s['wait'] = 600.0
    s.result(answered=False)
    assert s.due_in(1000.0 + 600) > 0                                  # twice as long now
    assert not s.update(1000.0 + 1250, 'chrome.exe', idle=5)           # same program as the ignored one: not yet
    assert s.update(1000.0 + 1250, 'excel.exe', idle=5)                # a different moment
    for _ in range(10):
        s.result(answered=False)
    assert s.due_in(1000.0) == 600.0 * K.MAX_SLOWDOWN                  # slowing down is capped
    s.result(answered=True)
    assert s.s['ignored_streak'] == 0                                  # a real answer resets it


def test_state_round_trips(tmp_path):
    p = str(tmp_path / 's.json')
    s = sched(ignored_streak=2)
    K.save_state(p, s)
    assert K.Scheduler(K.load_state(p)).s['ignored_streak'] == 2
    assert K.load_state(str(tmp_path / 'missing.json')) == {}


def test_cli_options_labels_and_attach(tmp_path, capsys):
    assert K.main(['options']) == 0
    out = capsys.readouterr().out
    assert 'Learning' in out and 'Doing' in out and 'Resting' in out and 'Stuck' in out and 'Skip' in out
    d = str(tmp_path)
    assert K.main(['labels', 'add', 'Invoices', 'doing', '--apps', 'excel.exe', '--dir', d]) == 0
    assert K.main(['labels', 'add', 'Hobby', 'fun', '--dir', d]) == 2           # not a kind
    assert K.main(['labels', 'list', '--dir', d]) == 0 and 'Invoices' in capsys.readouterr().out
    assert K.main(['labels', 'remove', 'invoices', '--dir', d]) == 0 and K.load_setup(os.path.join(d, 'setup.json')) == {'labels': []}
    rp, ap_ = str(tmp_path / 'r.jsonl'), str(tmp_path / 'a.jsonl')
    open(rp, 'w').write(json.dumps({'t': 0, 'shown': None, 'answer': None}) + '\n')
    open(ap_, 'w').write(json.dumps({'type': 'answer', 'shown_ok': True, 'shown_at': 10.0, 'answered_at': 12.0, 'list': [], 'order': [],
                                     'swapped': False, 'pick': 'doing', 'label': None}) + '\n')
    assert K.main(['attach', rp, ap_]) == 0 and json.loads(open(rp).read())['answer']['pick'] == 'doing'


def test_tied_or_missing_chances_are_not_shown_as_a_guess(tmp_path):
    tie = {'t': 0, 'order': ['learning', 'doing', 'resting', 'stuck'], 'chances': {o: 0.25 for o in K.KINDS}}
    assert K.guess_order(tie) is None and K.guess_order({'t': 0, 'chances': None, 'order': []}) is None and K.guess_order(None) is None
    real = {'t': 0, 'order': ['doing', 'learning', 'resting', 'stuck'], 'chances': {'doing': 0.5, 'learning': 0.2, 'resting': 0.2, 'stuck': 0.1}}
    assert K.guess_order(real) == real['order']
    d = str(tmp_path)
    r = K.ask_console(d, tie, input_fn=lambda _p: '1', print_fn=lambda x: None, rng=random.Random(0))
    assert r['guess'] is None and r['swapped'] is False and r['list'][:4] == list(K.KINDS)


# ---------------------------------------------------------------- the bubble's steps (SH4)
def _flow(tmp_path, setup=None, receipt=None, t=1000.0):
    if setup is not None:
        (tmp_path / 'setup.json').write_text(json.dumps(setup))
    clock = {'t': t}
    f = K.CheckinFlow(str(tmp_path), receipt, rng=random.Random(5), now=lambda: clock['t'])
    f.clock = clock
    return f


def _lines(tmp_path):
    return K.read_jsonl(str(tmp_path / 'answers.jsonl'))


def test_flow_first_tap_with_no_labels_saves_at_once(tmp_path):
    f = _flow(tmp_path)
    assert f.question() == 'What are you doing now?'
    assert [k for k, _ in f.buttons()][-2:] == ['something_else', 'skip']
    assert f.tap('resting') == 'done'
    (rec,) = _lines(tmp_path)
    assert rec['type'] == 'answer' and rec['pick'] == 'resting' and rec['label'] is None and f.answered()


def test_flow_second_row_then_label_is_saved_once(tmp_path):
    f = _flow(tmp_path, SETUP)
    assert f.tap('doing') == 'second'
    assert f.question() == 'Which of your things is this for?'
    assert [t for _, t in f.buttons()] == ['Invoices', 'Logo design', 'Other']
    assert _lines(tmp_path) == []                                    # nothing saved until the flow ends
    f.clock['t'] = 1007.0
    assert f.tap('Invoices') == 'done'
    (rec,) = _lines(tmp_path)
    assert rec['pick'] == 'doing' and rec['label'] == 'Invoices' and rec['answered_at'] == 1007.0 and rec['shown_at'] == 1000.0


def test_flow_skipping_the_second_row_keeps_the_first_tap(tmp_path):
    f = _flow(tmp_path, SETUP)
    f.tap('learning')                                                # has a label, so a second row is shown
    f.expire()
    f.expire()                                                       # safe twice
    (rec,) = _lines(tmp_path)
    assert rec['type'] == 'answer' and rec['pick'] == 'learning' and rec['label'] is None and f.answered()


def test_flow_no_first_tap_is_an_ignored_bubble(tmp_path):
    f = _flow(tmp_path, SETUP)
    f.expire()
    (rec,) = _lines(tmp_path)
    assert rec['type'] == 'ignored' and rec['pick'] is None and not f.answered()


def test_flow_skip_and_something_else_have_no_second_row(tmp_path):
    f = _flow(tmp_path, SETUP)
    assert f.tap('skip') == 'done' and _lines(tmp_path)[0]['type'] == 'skip' and not f.answered()
    g = _flow(tmp_path, SETUP)
    assert g.tap('something_else') == 'done' and _lines(tmp_path)[1]['pick'] == 'something_else'


def test_flow_ignores_keys_that_are_not_on_offer(tmp_path):
    f = _flow(tmp_path, SETUP)
    assert f.tap('Invoices') == 'first'                              # a label is not a first-row key
    assert f.tap('nonsense') == 'first' and _lines(tmp_path) == []
    f.tap('doing')
    assert f.tap('resting') == 'second'                              # a first-row key is not a second-row key
    assert f.tap('Other') == 'done' and _lines(tmp_path)[0]['label'] == 'Other'


def test_flow_keeps_the_receipt_row_and_a_tied_guess_is_not_shown_as_a_guess(tmp_path):
    receipt = {'t': 600, 'order': ['stuck', 'doing', 'learning', 'resting'], 'chances': {k: 0.25 for k in K.KINDS}}
    f = _flow(tmp_path, receipt=receipt)
    assert f.prompt['guess'] is None and f.row_t == 600
    f.tap('doing')
    assert _lines(tmp_path)[0]['row_t'] == 600
