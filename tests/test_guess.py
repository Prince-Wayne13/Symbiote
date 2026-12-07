import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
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
    assert len(receipts) == 1 and rc['guess'] is None and rc['thin'] and rc['slots_with_data'] == 1 and rc['file'] == 'p1:a.md'
    assert rc['shown'] is None and rc['answer'] is None
    assert len(rc['slots']['0']['clues']) == len(sc.CLUES)                  # silent and no-data clues are saved too
    text = sg.explain(rc)
    assert 'typing_share' in text and 'Minute 1: no data' in text and 'Row guess: none (too little data: 1 of 5 minutes, need 3)' in text and 'Order: doing' in text


# ───────────── GU1 second part: title words and sound (7 Dec) ─────────────
def tw(**lean):
    return {'list_version': 'title_words_v1', 'secs': {}, 'matched': {}, 'lean_secs': lean, 'silenced_secs': {}, 'video_no_match_secs': 0.0}


def test_title_strong_resting_fires_in_its_own_family():
    r = by(sc.evaluate(slot(browser_n=3, title_words=tw(resting=40.0))))
    assert r['page_title_resting']['fired'] and r['page_title_resting']['family'] == 'Title words'
    assert r['page_title_resting']['lean']['resting'] > 0 and not r['page_title_learning']['fired']


def test_weak_title_word_needs_a_second_clue():
    alone = by(sc.evaluate(slot(browser_n=3, title_words=tw(learning_needs_second_clue=40.0))))
    assert not alone['page_title_learning']['fired']
    with_sound = by(sc.evaluate(slot(browser_n=3, playing_secs=30.0, title_words=tw(learning_needs_second_clue=40.0))))
    assert with_sound['page_title_learning']['fired']


def test_no_title_match_is_silent_never_against_and_no_browser_is_no_data():
    r = by(sc.evaluate(slot(browser_n=3, title_words=tw())))
    assert r['page_title_resting']['measure'] == 0.0 and not r['page_title_resting']['fired']
    r = by(sc.evaluate(slot(browser_n=0, title_words=None)))
    assert r['page_title_resting']['measure'] is None and r['page_title_resting']['strength'] == 0.0


def test_sound_with_nobody_typing_leans_resting_and_missing_reader_is_no_data():
    dev = {'n': 1, 'seconds': 60.0, 'sound_secs': 55.0, 'sound_programs': {'chrome.exe': 55.0}}
    r = by(sc.evaluate(slot(device=dev, input=inp(typing_keys=0), input_n=1)))
    assert r['sound_on']['fired'] and r['sound_on']['lean']['resting'] > 0
    r = by(sc.evaluate(slot(device=dev, input=inp(typing_keys=40), input_n=1)))
    assert not r['sound_on']['fired']                                  # music while typing says nothing
    r = by(sc.evaluate(slot(device={'n': 1, 'seconds': 60.0, 'sound_secs': None})))
    assert r['sound_on']['measure'] is None                            # reader unavailable is not silence
    assert by(sc.evaluate(slot()))['sound_on']['measure'] is None


def test_a_tie_is_not_a_guess_but_keeps_its_order():
    rc = sg.guess_row({'t': 0, 'slots': {'0': slot()}})            # front data only, no clue fired: all four equal
    assert rc['guess'] is None and rc['margin'] < sg.TIE_MARGIN and len(rc['order']) == 4
    rc = sg.guess_row({'t': 0, 'slots': {str(i): slot(input=inp(typing_keys=40), input_n=1) for i in range(3)}})
    assert rc['guess'] == 'doing' and rc['margin'] >= sg.TIE_MARGIN and not rc['thin']


def test_video_counts_as_playing_when_a_browser_makes_sound_even_if_the_extension_says_not():
    dev = {'n': 1, 'seconds': 60.0, 'sound_secs': 50.0, 'sound_programs': {'chrome.exe': 50.0}}
    r = by(sc.evaluate(slot(browser_n=3, page_kind_secs={'video': 55.0}, playing_secs=0.0, device=dev)))
    assert r['page_video_sound']['fired']
    dev2 = {'n': 1, 'seconds': 60.0, 'sound_secs': 50.0, 'sound_programs': {'spotify.exe': 50.0}}
    r = by(sc.evaluate(slot(browser_n=3, page_kind_secs={'video': 55.0}, playing_secs=0.0, device=dev2)))
    assert not r['page_video_sound']['fired']              # sound from another program is not this page


def test_a_short_stretch_gives_an_order_but_no_verdict():
    one = sg.guess_row({'t': 0, 'slots': {'0': slot(input=inp(typing_keys=40), input_n=1)}})
    two = sg.guess_row({'t': 0, 'slots': {str(i): slot(input=inp(typing_keys=40), input_n=1) for i in range(2)}})
    three = sg.guess_row({'t': 0, 'slots': {str(i): slot(input=inp(typing_keys=40), input_n=1) for i in range(3)}})
    assert one['guess'] is None and two['guess'] is None and one['thin'] and one['order'][0] == 'doing'
    assert three['guess'] == 'doing'


def test_switching_means_working_between_two_programs_and_churn_among_many():
    two = by(sc.evaluate(slot(switches=6, front_secs={'chrome.exe': 30.0, 'code.exe': 30.0})))['switch_many']
    many = by(sc.evaluate(slot(switches=6, front_secs={'chrome.exe': 15.0, 'code.exe': 15.0, 'explorer.exe': 15.0, 'taskmgr.exe': 15.0})))['switch_many']
    assert two['measure'] == many['measure'] == 6                       # same signal
    assert two['lean']['stuck'] <= 0 and two['lean']['doing'] > 0       # different meaning
    assert many['lean']['stuck'] > 0 and many['lean']['learning'] < 0
