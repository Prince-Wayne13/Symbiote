import os, json, threading, pytest
import symbiote_apps as ap
import symbiote_watch as sw
from test_api import call
from test_opens import make_lnk


def front(path, rows):
    with open(path, 'w') as f:
        for t, exe, away in rows:
            f.write(json.dumps({'t': t, 'type': 'front', 'exe': exe, 'title': 'x', 'idle': 0, 'away': away}) + '\n')


def test_seen_credits_time_until_the_next_line_and_caps_it(tmp_path):
    p = str(tmp_path / 'front.jsonl')
    front(p, [(0, 'code.exe', False), (60, 'WINWORD.EXE', False), (100, 'code.exe', True),
              (160, 'excel.exe', False), (10000, 'code.exe', False)])
    s = ap.seen_from_front(p)
    assert s['code.exe'] == 60 and s['winword.exe'] == 40       # code: 0-60; the away line earns nothing
    assert s['excel.exe'] == ap.SEEN_CAP_SECS                   # a long gap is capped
    assert 'code.exe' in s and ap.seen_from_front(str(tmp_path / 'none.jsonl')) == {}


def test_shortcuts_give_names_and_skip_uninstallers(tmp_path):
    top = tmp_path / 'Programs'
    (top / 'Adobe').mkdir(parents=True)
    make_lnk(str(top / 'Adobe' / 'Photoshop.lnk'), r'C:\Program Files\Adobe\Photoshop.exe')
    make_lnk(str(top / 'Uninstall Foo.lnk'), r'C:\Foo\unins000.exe')
    make_lnk(str(top / 'Docs.lnk'), r'C:\Foo\readme.txt')
    got = ap.scan_shortcuts([str(top)], sw.parse_lnk_target)
    assert got == {'photoshop.exe': 'Photoshop'}


def test_merge_puts_used_first_drops_browsers_and_names_unknowns():
    out = ap.merge({'photoshop.exe': 'Photoshop', 'chrome.exe': 'Google Chrome', 'zed.exe': 'Zed'},
                   {'code.exe': 500.0, 'zed.exe': 10.0}, skip=ap.browsers())
    assert [a['exe'] for a in out] == ['code.exe', 'zed.exe', 'photoshop.exe']
    assert out[0]['name'] == 'Code' and out[0]['installed'] is False and out[2]['installed'] is True


def test_program_list_off_windows_says_so_and_still_lists_seen(tmp_path):
    p = str(tmp_path / 'front.jsonl')
    front(p, [(0, 'code.exe', False), (30, 'chrome.exe', False), (60, 'code.exe', False)])
    r = ap.program_list(p, sw.parse_lnk_target, on_windows=False)
    assert [a['exe'] for a in r['apps']] == ['code.exe'] and r['counts'] == {'installed': 0, 'seen': 1, 'total': 1}
    assert any('only works on Windows' in n for n in r['notes'])


def test_program_list_on_windows_reads_start_menu(tmp_path):
    top = tmp_path / 'PD' / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs'
    top.mkdir(parents=True)
    make_lnk(str(top / 'Notepad++.lnk'), r'C:\Program Files\Notepad++\notepad++.exe')
    r = ap.program_list(str(tmp_path / 'none.jsonl'), sw.parse_lnk_target, on_windows=True, env={'ProgramData': str(tmp_path / 'PD')})
    assert [a['name'] for a in r['apps']] == ['Notepad++'] and r['counts']['installed'] == 1


def test_api_apps_needs_token_and_returns_the_list(home, monkeypatch, tmp_path):
    monkeypatch.setattr(sw.symbiote_front, 'LOG_DIR', str(tmp_path))
    front(str(tmp_path / 'front.jsonl'), [(0, 'code.exe', False), (30, 'code.exe', False)])
    d = sw.Daemon()
    server = sw.make_server(d, 18800)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert call(d.port, '/api/apps')[0] in (401, 403)
        t = call(d.port, '/api/session')[1]['token']
        code, j = call(d.port, '/api/apps', token=t)
        assert code == 200 and j['apps'][0]['exe'] == 'code.exe' and j['counts']['seen'] == 1
    finally:
        server.shutdown(); server.server_close(); d.shutdown()


def test_icons_only_for_known_programs_and_never_a_path(tmp_path):
    import symbiote_icons as ic
    top = tmp_path / 'Programs'
    top.mkdir()
    make_lnk(str(top / 'Photoshop.lnk'), r'C:\Program Files\Adobe\Photoshop.exe')
    seen_paths = []
    reader = lambda path: (seen_paths.append(path) or (2, 1, bytes([255, 0, 0, 255, 0, 255, 0, 255])))
    icons = ic.Icons(sw.parse_lnk_target, lambda: [str(top)], reader=reader, path_values=lambda: {'notepad.exe': r'C:\Windows\notepad.exe'})
    assert icons.path_for('Photoshop.exe') == r'C:\Program Files\Adobe\Photoshop.exe'
    assert icons.path_for('notepad.exe') == r'C:\Windows\notepad.exe'
    assert icons.path_for('..\\..\\secret.exe') is None and icons.path_for('/etc/passwd') is None and icons.path_for('x.txt') is None
    png = icons.png('photoshop.exe')
    assert png[:8] == b'\x89PNG\r\n\x1a\n' and icons.png('photoshop.exe') is png and seen_paths == [r'C:\Program Files\Adobe\Photoshop.exe']
    assert icons.png('unknown.exe') is None and icons.png('../x.exe') is None


def test_old_icons_without_alpha_use_the_mask():
    import symbiote_icons as ic
    colour = bytes([10, 20, 30, 0, 40, 50, 60, 0])           # blue, green, red, no alpha
    mask = bytes([0, 0, 0, 0, 255, 255, 255, 0])             # first pixel solid, second see-through
    assert ic.bgra_to_rgba(colour, mask) == bytes([30, 20, 10, 255, 60, 50, 40, 0])
    assert ic.bgra_to_rgba(bytes([1, 2, 3, 200]), None) == bytes([3, 2, 1, 200])


def test_api_app_icon_needs_token_and_is_404_when_there_is_none(home, monkeypatch, tmp_path):
    d = sw.Daemon()
    server = sw.make_server(d, 18900)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        P = d.port
        assert call(P, '/api/app-icon?exe=code.exe')[0] in (401, 403)
        t = call(P, '/api/session')[1]['token']
        assert call(P, '/api/app-icon?exe=code.exe', token=t)[0] == 404
        assert call(P, '/api/app-icon?exe=..%5C..%5Cx.exe', token=t)[0] == 404
        assert 'icons' in call(P, '/api/apps', token=t)[1]
    finally:
        server.shutdown(); server.server_close(); d.shutdown()
