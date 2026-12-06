import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'learning'))
import symbiote_clues as sc
import symbiote_combine as sb
import symbiote_guess as sg


def slot(**kw):
    s = {'front_n': 3, 'front_top': 'code.exe', 'front_secs': {'code.exe': 60.0}, 'away_secs': 0.0, 'switches': 0,
         'browser_n': 0, 'page_changes': 0, 'page_kind_secs': {}, 'playing_secs': 0.0, 'split_secs': 0.0,
         'input_n': 0, 'input': None, 'files': None}
    s.update(kw)
    return s


def inp(**kw):
    d = {'seconds': 60.0, 'typing_keys': 0, 'backspaces': 0, 'mouse_px': 500, 'scroll_events': 0, 'notches_down': 0.0,
         'notches_up': 0.0, 'rage_clicks': 0, 'keys': {}, 'shortcuts': {}, 'clicks': {}}
    d.update(kw)
    return d


def by(recs):
    return {r['name']: r for r in recs}


def test_every_clue_is_recorded_even_when_silent_or_without_data():
    recs = sc.evaluate(slot())
    assert {r['name'] for r in recs} == set(sc.CLUES)
    r = by(recs)
    assert r['typing_share']['measure'] is None and r['typing_share']['strength'] == 0.0     # no input = no data
    assert r['idle_long']['measure'] == 0.0 and not r['idle_long']['fired']                  # data, but silent
    assert all(set(x['lean']) == set(sc.OPTIONS) for x in recs)


def test_no_data_adds_zero_and_gives_no_guess():
    res = sb.combine(sc.evaluate(slot(front_n=0, front_secs={})))
    assert res['has_data'] is False and res['top'] is None
    assert res['chances'] == res['base']


def test_typing_and_file_edit_lean_doing():
    s = slot(input_n=1, input=inp(typing_keys=40, backspaces=2), files={'acts': {'modify': 1}})
    res = sb.combine(sc.evaluate(s))
    assert res['top'] == 'doing' and res['chances']['doing'] > 0.6
    assert abs(sum(res['chances'].values()) - 1) < 1e-3


def test_pdf_with_slow_scroll_and_no_typing_leans_learning():
    s = slot(browser_n=2, page_kind_secs={'pdf': 55.0}, input_n=1, input=inp(scroll_events=12, notches_down=6.0))
    assert sb.combine(sc.evaluate(s))['top'] == 'learning'


def test_idle_leans_resting_strongly():
    res = sb.combine(sc.evaluate(slot(away_secs=50.0)))
    assert res['top'] == 'resting' and res['chances']['resting'] > 0.5


def test_family_counts_strongest_full_and_others_half():
    s = slot(input_n=1, input=inp(typing_keys=30, backspaces=10))      # typing_share + backspace_heavy: one family
    recs = sc.evaluate(s)
    res = sb.combine(recs)
    w = {u['name']: u['weight'] for u in res['used'] if u['family'] == 'Typing'}
    assert w == {'typing_share': 1.0, 'backspace_heavy': 0.5} and res['family_winner']['Typing'] == 'typing_share'


def test_thin_data_lowers_strength_and_pulls_to_base():
    full = by(sc.evaluate(slot(input_n=1, input=inp(typing_keys=40, seconds=60.0))))['typing_share']['strength']
    thin = by(sc.evaluate(slot(input_n=1, input=inp(typing_keys=40, seconds=9.0))))['typing_share']['strength']
    assert thin < full / 3
    only_front = sb.combine(sc.evaluate(slot(front_n=1, away_secs=50.0)))
    assert only_front['pull'] < 1.0 and only_front['chances']['resting'] < only_front['before_pull']['resting']


def test_app_label_needs_lists_and_browser_is_neutral():
    assert by(sc.evaluate(slot()))['app_label']['measure'] is None
    ctx = {'app_lists': {'doing': ['Code.exe'], 'learning': ['sumatrapdf.exe']}}
    assert by(sc.evaluate(slot(), ctx))['app_label']['lean']['doing'] == 1.0
    b = by(sc.evaluate(slot(front_secs={'chrome.exe': 60.0}), ctx))['app_label']
    assert b['measure'] == 'chrome.exe' and not b['fired']


def test_run_writes_one_receipt_per_row_and_explains(tmp_path):
    row = {'t': 600.0, 'slots': {'0': slot(input_n=1, input=inp(typing_keys=40), files={'acts': {'modify': 2}, 'front_file': 'p1:a.md'}),
                                 '1': slot(front_n=0, front_secs={})}}
    (tmp_path / 'time_table.jsonl').write_text(json.dumps(row) + '\n')
    receipts, out = sg.run(str(tmp_path))
    rc = json.loads(open(out, encoding='utf-8').read().splitlines()[0])
    assert len(receipts) == 1 and rc['guess'] == 'doing' and rc['slots_with_data'] == 1 and rc['file'] == 'p1:a.md'
    assert rc['shown'] is None and rc['answer'] is None
    assert len(rc['slots']['0']['clues']) == len(sc.CLUES)                  # silent and no-data clues are saved too
    text = sg.explain(rc)
    assert 'typing_share' in text and 'Minute 1: no data' in text and 'Row guess: doing' in text
