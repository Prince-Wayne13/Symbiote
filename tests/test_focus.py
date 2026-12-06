import os, sys, json, datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'learning'))
import symbiote_focus as sf


def slot(front=None, away=0.0, switches=0, browser=None, input=None, device=None, page_changes=0):
    front = front if front is not None else {'code.exe': 60.0}
    s = {'front_n': 1, 'front_secs': front, 'away_secs': away, 'switches': switches,
         'browser_n': 1 if browser else 0, 'page_kind_secs': browser or {}, 'page_changes': page_changes,
         'input': input, 'device': device}
    return s


def inp(**k):
    d = {'typing_keys': 0, 'notches_down': 0, 'notches_up': 0}
    d.update(k)
    return d


def test_plain_minute_is_focused():
    r = sf.focus_slot(slot(input=inp(typing_keys=40)))
    assert r['state'] == 'focused'


def test_away_and_partly_away():
    r = sf.focus_slot(slot(front={'code.exe': 20.0}, away=40.0))
    assert r['state'] == 'not_focused' and r['kind'] == 'away'
    r = sf.focus_slot(slot(front={'code.exe': 45.0}, away=20.0))
    assert r['state'] == 'not_focused' and r['kind'] == 'wandering'


def test_locked_counts_as_away():
    r = sf.focus_slot(slot(front={}, device={'locked_secs': 55.0}))
    assert r['state'] == 'not_focused' and r['kind'] == 'away'


def test_many_switches_and_split_minute_and_social_are_wandering():
    assert sf.focus_slot(slot(switches=4))['kind'] == 'wandering'
    assert sf.focus_slot(slot(front={'code.exe': 25.0, 'chrome.exe': 35.0}))['kind'] == 'wandering'
    r = sf.focus_slot(slot(front={'chrome.exe': 60.0}, browser={'social': 30.0}))
    assert r['state'] == 'not_focused' and r['kind'] == 'wandering' and 'social' in r['why']


def test_skimming_needs_no_typing():
    r = sf.focus_slot(slot(input=inp(notches_down=25)))
    assert r['state'] == 'not_focused' and r['kind'] == 'skimming'
    assert sf.focus_slot(slot(input=inp(notches_down=25, typing_keys=30)))['state'] == 'focused'
    assert sf.focus_slot(slot(front={'chrome.exe': 60.0}, browser={'other': 60.0}, page_changes=4))['kind'] == 'skimming'


def test_too_little_data_is_none_not_unfocused():
    r = sf.focus_slot(slot(front={'code.exe': 5.0}))
    assert r['state'] is None
    assert r['measures']['front_secs_total'] == 5.0     # the measures are still saved


def test_every_measure_is_saved_even_when_missing():
    m = sf.focus_slot(slot())['measures']
    assert m['wheel_notches'] is None and m['social_secs'] is None and m['page_changes'] is None


def _table(states, start=600.0):
    """states: list of slot kinds, one per minute, packed into 5-minute rows."""
    mk = {'f': slot(input=inp(typing_keys=30)), 'w': slot(switches=5), 'a': slot(front={}, away=60.0),
          's': slot(input=inp(notches_down=30)), 'n': slot(front={'x.exe': 2.0})}
    rows = []
    for i in range(0, len(states), 5):
        rows.append({'t': start + 60 * i, 'slots': {str(j): mk[c] for j, c in enumerate(states[i:i + 5])}})
    return rows


def test_summary_counts_longest_focus_and_drifts():
    focus = sf.focus_rows(_table('fffwffsaf'))
    s = sf.summarise(focus)['all']
    assert s['minutes'] == {'focused': 6, 'not_focused': 3}
    assert s['longest_focus'] == 3 and s['drifts'] == 2          # focus broke at w, and at s
    assert s['no_state'] == 0


def test_no_state_minutes_are_counted_apart_and_do_not_break_the_numbers():
    s = sf.summarise(sf.focus_rows(_table('ffnff')))['all']
    assert s['minutes']['focused'] == 4 and s['no_state'] == 1


def test_option_split_uses_the_guess():
    focus = sf.focus_rows(_table('fffff'))
    opts = {600.0 + 60 * i: ('learning' if i < 3 else 'resting') for i in range(5)}
    s = sf.summarise(focus, opts)
    assert s['learning']['minutes']['focused'] == 3 and s['resting']['minutes']['focused'] == 2


def test_day_filter():
    t0 = datetime.datetime(2026, 12, 6, 10, 0).timestamp()
    focus = sf.focus_rows(_table('fffff', start=t0))
    assert sf.summarise(focus, day='2026-12-06')['all']['minutes']['focused'] == 5
    assert sf.summarise(focus, day='2026-12-07').get('all', {'minutes': {'focused': 0}})['minutes']['focused'] == 0


def test_explain_in_plain_words():
    focus = sf.focus_rows(_table('f' * 40 + 'w' * 6 + 'a' * 4))
    txt = sf.explain(sf.summarise(focus, {600.0 + 60 * i: 'learning' for i in range(50)}))
    assert 'Learning: 50 min with data. Focused 40 min (80%), not focused 10 min.' in txt


def test_run_writes_focus_jsonl(tmp_path):
    with open(tmp_path / 'time_table.jsonl', 'w') as f:
        for r in _table('ffwff'):
            f.write(json.dumps(r) + '\n')
    focus, out = sf.run(str(tmp_path))
    lines = [json.loads(x) for x in open(out)]
    assert len(lines) == 1 and lines[0]['counts'] == {'focused': 4, 'not_focused': 1} and lines[0]['kinds'] == {'focused': 4, 'wandering': 1}
    assert lines[0]['slots']['2']['why'] == '5 program switches'
