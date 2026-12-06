import os, sys, json
import symbiote_device as sd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'learning'))
import symbiote_measure as sm


def S(audio=None, locked=None, **b):
    d = {'audio': audio, 'locked': locked}
    d.update(b)
    return d


def test_sound_seconds_and_programs_counted():
    a = sd.Aggregator()
    a.sample(S(['chrome.exe']), 5); a.sample(S([]), 5); a.sample(S(['chrome.exe', 'spotify.exe']), 5)
    r = a.flush(600.0, 15)
    assert r['sound_known'] and r['sound_secs'] == 10.0
    assert r['sound_programs'] == {'chrome.exe': 10.0, 'spotify.exe': 5.0}


def test_unreadable_sound_is_null_not_zero():
    a = sd.Aggregator()
    a.sample(S(None), 5); a.sample(S(None), 5)
    r = a.flush(0, 10)
    assert r['sound_known'] is False and r['sound_secs'] is None and r['sound_programs'] == {}
    a.sample(S([]), 5)
    assert a.flush(60, 5)['sound_secs'] == 0.0          # read fine and silent: zero, not null


def test_lock_seconds_and_unknown():
    a = sd.Aggregator()
    a.sample(S(locked=True), 5); a.sample(S(locked=False), 5); a.sample(S(locked=None), 5)
    r = a.flush(0, 15)
    assert r['lock_known'] and r['locked_secs'] == 5.0
    a.sample(S(locked=None), 5)
    r = a.flush(60, 5)
    assert r['lock_known'] is False and r['locked_secs'] is None


def test_battery_last_value_and_plug_changes_survive_the_minute_edge():
    a = sd.Aggregator()
    a.sample(S(has_battery=True, battery_percent=80, plugged_in=False), 5)
    a.sample(S(has_battery=True, battery_percent=79, plugged_in=True), 5)
    r = a.flush(0, 10)
    assert r['battery_percent'] == 79 and r['plugged_in'] is True and r['plug_changes'] == 1
    a.sample(S(has_battery=True, battery_percent=79, plugged_in=False), 5)   # change right after the boundary
    r = a.flush(60, 5)
    assert r['plug_changes'] == 1
    a.sample(S(), 5)                                                        # no battery data this minute
    r = a.flush(120, 5)
    assert r['battery_percent'] is None and r['plug_changes'] == 0


def test_desktop_without_battery():
    a = sd.Aggregator()
    a.sample(S(has_battery=False, battery_percent=None, plugged_in=True), 5)
    r = a.flush(0, 5)
    assert r['has_battery'] is False and r['battery_percent'] is None


def test_reader_writes_one_line_per_clock_minute_and_caps_long_gaps(tmp_path):
    t = [60.0]
    rd = {'locked': lambda: False, 'audio': lambda: ['chrome.exe'],
          'battery': lambda: {'has_battery': True, 'battery_percent': 50, 'plugged_in': True}}
    L = sd.DeviceReader(now=lambda: t[0], out_dir=str(tmp_path), readers=rd)
    for x in (65.0, 70.0, 125.0):         # last tick is after sleep: a 55 s gap counts as at most 30 s
        t[0] = x
        L.tick()
    lines = [json.loads(l) for l in open(L.path())]
    assert len(lines) == 1 and lines[0]['t'] == 60.0
    assert lines[0]['sound_secs'] == 40.0 and lines[0]['sound_programs'] == {'chrome.exe': 40.0}   # 5 + 5 + 30
    assert lines[0]['battery_percent'] == 50 and 'title' not in json.dumps(lines[0])


def test_measure_puts_device_in_slots_and_marks_missing():
    front = [{'t': 600.0, 'type': 'front', 'exe': 'code.exe', 'title': 'x', 'idle': 0, 'away': False},
             {'t': 660.0, 'type': 'front', 'exe': 'code.exe', 'title': 'x', 'idle': 0, 'away': False}]
    a = sd.Aggregator()
    a.sample(S(['spotify.exe'], False, has_battery=True, battery_percent=60, plugged_in=False), 10)
    line = a.flush(600.0, 60.0)
    slots = sm.rows(sm.build(front, [], None, [], None, [line]))[0]['slots']
    d = slots['0']['device']
    assert slots['0']['device_n'] == 1 and d['sound_secs'] == 10.0 and d['sound_programs'] == {'spotify.exe': 10.0}
    assert d['locked_secs'] == 0.0 and d['battery_percent'] == 60 and d['plugged_in'] is False
    assert slots['1']['device'] is None and slots['1']['device_n'] == 0


def test_not_windows_start_does_nothing(tmp_path):
    if os.name == 'nt':
        return
    L = sd.DeviceReader(out_dir=str(tmp_path))
    assert L.start() is False and not os.path.exists(L.path())
