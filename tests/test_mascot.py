"""Mascot logic (MC1). The window itself needs a display and tkinter, so it is checked by hand on Windows;
everything that can be tested without one is tested here."""
import os, sys, json, threading, http.server
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import symbiote_mascot as m


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / 'mhome'
    h.mkdir()
    monkeypatch.setenv('SYMBIOTE_HOME', str(h))
    return h


def test_settings_defaults_and_clamps(home):
    assert m.load_settings()['mascot_fps'] == 5
    (home / 'config.json').write_text(json.dumps({'mascot_fps': 99, 'mascot_poll_seconds': 1, 'mascot_always_on_top': False}))
    s = m.load_settings()
    assert s['mascot_fps'] == 15 and s['mascot_poll_seconds'] == 5 and s['mascot_always_on_top'] is False
    (home / 'config.json').write_text(json.dumps({'mascot_fps': 0}))
    assert m.load_settings()['mascot_fps'] == 0          # 0 = animation off


def test_settings_ignore_bad_values_and_bad_file(home):
    (home / 'config.json').write_text(json.dumps({'mascot_fps': 'fast', 'mascot_hello_on_start': 'yes'}))
    s = m.load_settings()
    assert s['mascot_fps'] == 5 and s['mascot_hello_on_start'] is True
    (home / 'config.json').write_text('{not json')
    assert m.load_settings()['mascot_fps'] == 5


def test_position_round_trip_and_clamp(home):
    assert m.load_position() is None
    m.save_position(120, 340)
    assert m.load_position() == (120, 340)
    (home / 'mascot.json').write_text(json.dumps({'x': 'a', 'y': 3}))
    assert m.load_position() is None
    assert m.clamp_position(5000, 5000, 96, 112, 1366, 768) == (1270, 656)    # saved on a monitor that is gone
    assert m.clamp_position(-30, -10, 96, 112, 1366, 768) == (0, 0)


def test_bubble_content_states():
    off = m.bubble_content(None)
    assert off['online'] is False and off['rows'] == [('STATUS', 'NOT RUNNING', m.C['bad'])]
    assert 'start Symbiote' in off['hint']
    on = m.bubble_content({'ok': True, 'places': 2})
    assert on['online'] is True and ('FOLDERS', '2', m.C['text']) in on['rows']
    assert on['rows'][0] == ('STATUS', 'RUNNING', m.C['ok'])
    assert 'open the brain' in on['hint'] and 'C-BOT' in on['hint']
    assert m.bubble_content({'ok': True})['rows'] == [('STATUS', 'RUNNING', m.C['ok'])]   # count unknown: no folders row
    hello = m.bubble_content(None, hello=True)
    assert hello['greeting'] == 'Hello.' and hello['title'] == 'HELLO'
    assert m.bubble_content(None)['greeting'] == '' and m.bubble_content(None)['title'] == 'REPORT'


def test_bot_shape_list_is_well_formed():
    kinds = {'oval', 'line', 'arc', 'rect'}
    for kind, coords, opts, tag in m.BOT:
        assert kind in kinds and len(coords) == 4 and all(isinstance(v, int) for v in coords)
        assert 0 <= min(coords) and max(coords[0], coords[2]) <= m.BOT_W and max(coords[1], coords[3]) <= m.BOT_H
        assert tag.split()[0] in ('bob', 'static')
    tags = {t for _k, _c, _o, tg in m.BOT for t in tg.split()}
    assert {'eye', 'lid', 'bob'} <= tags
    assert all(o.get('state') == 'hidden' for _k, _c, o, tg in m.BOT if 'lid' in tg.split())   # lids start open


def test_colours_are_hex():
    import re
    assert all(re.fullmatch(r'#[0-9a-f]{6}', v) for v in m.C.values())


def test_bob_stays_small_and_repeats():
    offs = [m.bob_offset(i) for i in range(16)]
    assert max(offs) <= 3 and min(offs) >= -3 and offs[:8] == offs[8:]
    assert offs[0] == 0


def test_click_versus_drag():
    assert m.is_click((100, 100), (102, 101))
    assert not m.is_click((100, 100), (110, 100))


def test_bubble_goes_left_near_the_right_edge():
    assert m.bubble_position(100, 100, 96, 200, 80, 1366, 768) == (202, 100)
    assert m.bubble_position(1200, 100, 96, 200, 80, 1366, 768)[0] == 1200 - 200 - 6
    assert m.bubble_position(100, 760, 96, 200, 80, 1366, 768)[1] == 688


def test_session_and_health_with_a_real_local_server(home):
    assert m.read_session() is None and m.get_health(None) is None

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            ok = self.headers.get('X-Symbiote-Token') == 'tok' and self.path == '/api/health'
            body = json.dumps({'ok': True, 'places': 3} if ok else {'error': 'no'}).encode()
            self.send_response(200 if ok else 401)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        port = srv.server_address[1]
        (home / 'session.json').write_text(json.dumps({'port': port, 'token': 'tok'}))
        sess = m.read_session()
        assert m.daemon_url(sess) == 'http://127.0.0.1:%d/' % port
        assert m.get_health(sess)['places'] == 3
        assert m.get_health({'port': port, 'token': 'wrong'}) is None
    finally:
        srv.shutdown()
    assert m.get_health(sess, timeout=0.5) is None        # server gone: no crash, just None


def test_main_says_so_when_tkinter_is_missing(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, 'tkinter', None)     # makes "import tkinter" raise ImportError
    assert m.main() == 1
    assert 'tkinter' in capsys.readouterr().out


def test_c_bot_pictures_are_there_and_match():
    a = m.png_size(os.path.join(m.ASSET_DIR, m.IMG_OPEN))
    b = m.png_size(os.path.join(m.ASSET_DIR, m.IMG_BLINK))
    assert a is not None and a == b                      # same size, so the blink does not jump
    assert a[2] == 6                                     # colour type 6 = RGBA, so the background is see-through
    assert 40 <= a[0] <= 120 and 60 <= a[1] <= 160       # small, as asked


def test_png_size_rejects_other_files(tmp_path):
    f = tmp_path / 'x.png'
    f.write_bytes(b'not a png at all, just text')
    assert m.png_size(str(f)) is None and m.png_size(str(tmp_path / 'missing.png')) is None


def test_symbiote_icon_files_are_there():
    for n in ('symbiote-icon.png', 'symbiote-icon-128.png', 'symbiote-icon-32.png', 'symbiote.ico'):
        assert os.path.getsize(os.path.join(m.ASSET_DIR, n)) > 0
    assert m.png_size(os.path.join(m.ASSET_DIR, m.ICON_FILE))[:2] == (128, 128)


def test_every_animation_picture_exists_and_matches():
    base = m.png_size(os.path.join(m.ASSET_DIR, m.IMG_OPEN))[:2]
    for name in m.FRAME_NAMES:
        got = m.png_size(os.path.join(m.ASSET_DIR, name + '.png'))
        assert got is not None and got[:2] == base, name


def test_there_are_at_least_four_animations_and_each_can_be_picked():
    assert len(m.ANIMATION_NAMES) >= 4
    picked = {m.pick_animation(i / 100) for i in range(100)}
    assert picked == set(m.ANIMATION_NAMES)
    for name in m.ANIMATION_NAMES:
        assert name == 'walk' or (m.ANIMATIONS[name]['frames'] and m.ANIMATIONS[name]['ms'] > 0)


def test_walk_goes_off_the_nearer_edge_and_comes_back_to_the_start():
    right = m.walk_path(1500, 100, 1920)
    assert right[0] == (1500, 1) and right[-1] == (1500, -1)
    assert max(x for x, _ in right if x is not None) == 1920          # fully off the right edge
    left = m.walk_path(100, 100, 1920)
    assert min(x for x, _ in left if x is not None) == -100 and left[-1] == (100, 1)
    assert any(x is None for x, _ in right)                            # it waits out of sight


def test_walk_between_ends_exactly_and_frames_alternate():
    assert m.walk_between(10, 25, 6) == [10, 16, 22, 25] and m.walk_between(25, 10, 6) == [25, 19, 13, 10]
    assert m.walk_between(5, 5) == [5]
    assert m.walk_frame(0, 1) == 'c-bot-walk-right-1' and m.walk_frame(3, -1) == 'c-bot-walk-left-2'


def test_walk_off_and_walk_on_are_mirror_images():
    off = m.walk_off_path(1500, 100, 1920)
    assert off[0] == (1500, 1) and off[-1][0] == 1920
    on = m.walk_on_path(1500, 100, 1920, left_by=1)
    assert on[0] == (1920, -1) and on[-1] == (1500, -1)              # comes back in from the right, facing left
    on_left = m.walk_on_path(100, 100, 1920, left_by=-1)
    assert on_left[0] == (-100, 1) and on_left[-1] == (100, 1)
    assert m.walk_path(1500, 100, 1920)[:len(off)] == off            # the full walk is off, a pause, then on


def test_command_file_is_read_once_and_bad_words_are_ignored(home):
    assert m.read_command() is None
    (home / 'mascot_command.txt').write_text('  Arrive \n', encoding='utf-8')
    assert m.read_command(remove=False) == 'arrive' and (home / 'mascot_command.txt').exists()
    assert m.read_command() == 'arrive' and not (home / 'mascot_command.txt').exists()
    (home / 'mascot_command.txt').write_text('dance wildly', encoding='utf-8')
    assert m.read_command() is None and not (home / 'mascot_command.txt').exists()
    for word in m.COMMANDS:
        (home / 'mascot_command.txt').write_text(word, encoding='utf-8')
        assert m.read_command() == word


def test_away_minutes_setting_has_a_floor(home):
    (home / 'config.json').write_text('{"mascot_away_minutes": 0}', encoding='utf-8')
    assert m.load_settings()['mascot_away_minutes'] == 1


def test_dpi_switch_is_a_setting_and_does_nothing_off_windows():
    import symbiote_mascot as m
    assert m.load_settings()['mascot_dpi_aware'] is True
    if not m.sys.platform.startswith('win'):
        assert m.make_dpi_aware() is False
