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


def test_bubble_text_states():
    assert 'isn\'t running' in m.bubble_text(None)
    assert m.bubble_text({'ok': True, 'places': 2}).count('watching 2 folders') == 1
    assert 'watching 1 folder.' in m.bubble_text({'ok': True, 'places': 1})
    assert m.bubble_text(None, hello=True).startswith('Hello.')
    assert m.bubble_text({'ok': True}).endswith('Symbiote is running.')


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
