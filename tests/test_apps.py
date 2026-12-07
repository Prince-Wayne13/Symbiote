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
