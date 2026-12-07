import os, json, threading, zipfile, pytest
import symbiote_watch as sw
import symbiote_export as ex
import symbiote_paths
from test_api import call

pyzipper = pytest.importorskip('pyzipper')


def fill(h):
    (h / 'front.jsonl').write_text('{"t":1,"title":"secret plan.docx"}\n')
    (h / 'symbiote_data.log').write_text('log line\n')
    (h / 'answers.jsonl').write_text('{"pick":"doing"}\n')
    (h / 'setup.json').write_text('{"labels":[]}')
    (h / 'session.json').write_text('{"token":"LIVE-TOKEN"}')
    (h / 'half.tmp').write_text('x')
    (h / 'places' / 'abc').mkdir(parents=True)
    (h / 'places' / 'abc' / 'events.jsonl').write_text('{"type":"open"}\n')
    (h / 'weights_history').mkdir()
    (h / 'weights_history' / 'weights_2026-12-07.json').write_text('{}')


class Contents(dict):
    def read(self, name):
        return self[name]


def names_in(path, pw):
    with pyzipper.AESZipFile(path) as z:
        z.setpassword(pw.encode())
        data = Contents((n, z.read(n)) for n in z.namelist())
    return set(data), data


def test_password_looks_right_and_is_different_each_time():
    p = ex.make_password()
    assert len(p) == 19 and p.count('-') == 3 and set(p.replace('-', '')) <= set(ex.ALPHABET)
    assert len({ex.make_password() for _ in range(50)}) == 50


def test_everything_is_collected_except_the_token_temp_files_and_old_exports(home):
    fill(home)
    (home / 'exports').mkdir()
    (home / 'exports' / 'old.zip').write_text('z')
    got = {name for _, name in ex.collect(str(home))}
    assert {'front.jsonl', 'symbiote_data.log', 'answers.jsonl', 'setup.json', 'config.json',
            'places/abc/events.jsonl', 'weights_history/weights_2026-12-07.json'} <= got
    assert 'session.json' not in got and 'half.tmp' not in got and 'exports/old.zip' not in got


def test_zip_opens_with_the_password_holds_the_data_and_refuses_a_wrong_one(home):
    fill(home)
    r = ex.make_export(str(home))
    assert r['path'].startswith(str(home / 'exports')) and r['files'] >= 6 and r['bytes'] > 0
    names, z = names_in(r['path'], r['password'])
    assert 'front.jsonl' in names and 'README.txt' in names and 'session.json' not in names
    assert b'secret plan.docx' in z.read('front.jsonl')
    with pyzipper.AESZipFile(r['path']) as bad:
        bad.setpassword(b'WRONG-WRONG-WRONG-1')
        with pytest.raises(RuntimeError):
            bad.read('front.jsonl')
    with pyzipper.AESZipFile(r['path']) as nopw:
        with pytest.raises(RuntimeError):
            nopw.read('front.jsonl')


def test_the_zip_is_really_encrypted_not_just_labelled(home):
    fill(home)
    r = ex.make_export(str(home))
    assert b'secret plan.docx' not in open(r['path'], 'rb').read()
    with pytest.raises(Exception):
        zipfile.ZipFile(r['path']).read('front.jsonl')      # the standard tool cannot read AES data


def test_the_password_is_not_stored_anywhere(home):
    fill(home)
    r = ex.make_export(str(home))
    for root, _, files in os.walk(str(home)):
        for f in files:
            if f.endswith('.zip'):
                continue
            assert r['password'].encode() not in open(os.path.join(root, f), 'rb').read()


def test_a_second_export_does_not_contain_the_first(home):
    fill(home)
    a = ex.make_export(str(home), now=1_700_000_000)
    b = ex.make_export(str(home), now=1_700_000_100)
    assert a['path'] != b['path']
    names, _ = names_in(b['path'], b['password'])
    assert not any(n.startswith('exports/') for n in names)


def test_no_zip_without_encryption(home, monkeypatch):
    monkeypatch.setattr(ex, 'pyzipper', None)
    with pytest.raises(RuntimeError):
        ex.make_export(str(home))
    assert not (home / 'exports').exists() or not list((home / 'exports').glob('*.zip'))


@pytest.fixture
def srv(home):
    d = sw.Daemon()
    server = sw.make_server(d, 19000)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield d
    server.shutdown(); server.server_close(); d.shutdown()


def test_the_api_needs_the_token_and_returns_a_working_zip(srv, home):
    fill(home)
    P = srv.port
    assert call(P, '/api/export', 'POST', {})[0] in (401, 403)
    t = call(P, '/api/session')[1]['token']
    code, j = call(P, '/api/export', 'POST', {}, token=t)
    assert code == 200 and os.path.exists(j['path'])
    names, z = names_in(j['path'], j['password'])
    assert 'front.jsonl' in names


def test_setup_page_has_the_button_and_the_two_ways_warning(srv):
    code, raw = call(srv.port, '/setup')
    assert code == 200 and b'id="exportGo"' in raw and b'two different ways' in raw and b'Nothing is hidden or filtered' in raw
