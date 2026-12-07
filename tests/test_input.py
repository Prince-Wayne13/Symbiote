import os, json, symbiote_input as si


def feed(a, vk, t=0.0):
    a.key(vk, True, t)
    a.key(vk, False, t)


def test_keys_are_kinds_only_and_shortcuts_counted():
    a = si.Aggregator()
    for vk in (0x41, 0x42, 0x20, 0x08, 0x22):
        feed(a, vk)
    a.key(0xA2, True, 0)
    feed(a, 0x43)
    a.key(0xA2, False, 0)
    a.key(0xA4, True, 0)
    feed(a, 0x09)
    a.key(0xA4, False, 0)
    r = a.flush(0, 60)
    assert r['keys'] == {'char': 2, 'space': 1, 'backspace': 1, 'pagedown': 1, 'shortcut': 2}
    assert r['shortcuts'] == {'ctrl+c': 1, 'alt+tab': 1}
    assert r['typing_keys'] == 4 and r['backspaces'] == 1
    assert 'A' not in json.dumps(r) and '0x41' not in json.dumps(r)


def test_auto_repeat_not_counted_as_keys():
    a = si.Aggregator()
    for _ in range(5):
        a.key(0x22, True, 0)
    a.key(0x22, False, 0)
    r = a.flush(0, 60)
    assert r['keys'] == {'pagedown': 1} and r['auto_repeat'] == 4


def test_clicks_double_rage_drag():
    a = si.Aggregator()
    a.button('left', True, 10, 10, 0.0); a.button('left', False, 10, 10, 0.05)
    a.button('left', True, 10, 10, 0.2); a.button('left', False, 10, 10, 0.25)
    a.button('left', True, 10, 10, 0.4); a.button('left', True, 10, 10, 0.6)
    a.button('left', True, 300, 300, 5.0); a.button('left', False, 400, 300, 5.5)
    a.button('right', True, 5, 5, 6.0)
    r = a.flush(0, 60)
    assert r['clicks'] == {'left': 5, 'right': 1}
    assert r['double_clicks'] >= 1 and r['rage_clicks'] == 1 and r['drags'] == 1


def test_wheel_and_move():
    a = si.Aggregator()
    a.wheel(-120, False, False, 1.0); a.wheel(-60, False, False, 1.1); a.wheel(120, False, True, 1.2)
    a.wheel(120, True, False, 1.3)
    a.move(0, 0); a.move(3, 4); a.move(3, 4)
    r = a.flush(0, 60)
    assert (r['scroll_events'], r['notches_down'], r['notches_up'], r['hscroll_events'], r['ctrl_wheel']) == (3, 1.5, 1.0, 1, 1)
    assert r['mouse_px'] == 5 and r['moves'] == 1
    assert a.flush(60, 60)['scroll_events'] == 0


def test_listener_writes_one_line_per_flush(tmp_path):
    t = [100.0]
    L = si.InputListener(now=lambda: t[0], out_dir=str(tmp_path))
    feed(L.agg, 0x41)
    t[0] = 160.0
    L.flush(); L.flush()
    lines = open(L.path(), encoding='utf-8').read().splitlines()
    assert len(lines) == 2 and json.loads(lines[0])['keys'] == {'char': 1} and json.loads(lines[0])['t'] == 100.0


def test_listener_flushes_when_clock_minute_changes(tmp_path):
    t = [119.5]
    L = si.InputListener(now=lambda: t[0], out_dir=str(tmp_path))
    L.t_start = t[0]
    assert int(t[0] // 60) == int(L.t_start // 60)
    t[0] = 120.2
    assert int(t[0] // 60) != int(L.t_start // 60)
    rec = L.flush()
    assert rec['t'] == 119.5 and rec['seconds'] == 0.7 and int(L.t_start // 60) == 2


def test_measure_puts_input_in_clock_minute_slots_and_marks_missing(tmp_path):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
    import symbiote_measure as sm
    a = si.Aggregator()
    feed(a, 0x41); feed(a, 0x08); a.wheel(-120, False, False, 1.0)
    line = a.flush(600.0, 60.0)
    front = [{'t': 600.0, 'type': 'front', 'exe': 'code.exe', 'title': 'x', 'idle': 0, 'away': False},
             {'t': 660.0, 'type': 'front', 'exe': 'code.exe', 'title': 'x', 'idle': 0, 'away': False}]
    table = sm.rows(sm.build(front, [], None, [line]))
    slots = table[0]['slots']
    assert slots['0']['input_n'] == 1 and slots['0']['input']['typing_keys'] == 2
    assert slots['0']['input']['backspaces'] == 1 and slots['0']['input']['notches_down'] == 1.0
    assert slots['1']['input'] is None and slots['1']['input_n'] == 0


def test_measure_joins_file_events_and_file_in_front(tmp_path):
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
    import symbiote_measure as sm
    d = tmp_path / 'places' / 'p1'
    d.mkdir(parents=True)
    ev = [{'t': 500.0, 'type': 'create', 'path': 'notes/invoice.md', 'k': 'f', 'src': 'scan', 'base': 1},
          {'t': 610.0, 'type': 'modify', 'path': 'notes/invoice.md', 'k': 'f', 'src': 'edit'},
          {'t': 620.0, 'type': 'open', 'path': 'notes/invoice.md'},
          {'t': 630.0, 'type': 'modify', 'path': 'big/export.csv', 'k': 'f', 'src': 'sync'},
          {'t': 640.0, 'type': 'co', 'paths': ['notes/invoice.md']}]
    (d / 'events.jsonl').write_text('\n'.join(json.dumps(x) for x in ev) + '\n')
    names, acts = sm.read_events([str(d / 'events.jsonl')])
    assert [a[2] for a in acts] == ['modify', 'open', 'modify']          # baseline scan and 'co' are not activity
    front = [{'t': 600.0, 'type': 'front', 'exe': 'code.exe', 'title': 'invoice.md - Visual Studio Code', 'idle': 0, 'away': False},
             {'t': 660.0, 'type': 'front', 'exe': 'chrome.exe', 'title': 'Inbox', 'idle': 0, 'away': False}]
    slots = sm.rows(sm.build(front, [], None, (), (names, acts)), files_read=True)[0]['slots']
    f0 = slots['0']['files']
    assert f0['acts'] == {'modify': 1, 'open': 1} and f0['other_source_events'] == 1
    assert f0['front_file'] == 'p1:notes/invoice.md' and f0['top_file'] == 'p1:notes/invoice.md'
    assert slots['1']['files']['front_file'] is None
    none = sm.rows(sm.build(front, [], None), files_read=False)[0]['slots']['0']
    assert none['files'] is None                                          # no events file read = no data, not zero
