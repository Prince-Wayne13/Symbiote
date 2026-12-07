import json, threading, pytest
import symbiote_watch as sw
from test_api import call


@pytest.fixture
def srv2(home, monkeypatch, tmp_path):
    monkeypatch.setattr(sw, 'SETUP_FILE', str(tmp_path / 'setup.json'))
    d = sw.Daemon()
    server = sw.make_server(d, 18800)       # picks a free port near this one and sets d.port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield d
    server.shutdown()
    server.server_close()
    d.shutdown()


def token(port):
    return call(port, '/api/session')[1]['token']


def test_page_is_served(srv2):
    P = srv2.port
    code, raw = call(P, '/setup')
    assert code == 200 and b'What the four choices mean' in raw


def test_setup_needs_the_token(srv2):
    P = srv2.port
    assert call(P, '/api/setup')[0] in (401, 403)


def test_setup_starts_empty_and_explains_the_four_kinds(srv2):
    P = srv2.port
    t = token(P)
    code, j = call(P, '/api/setup', token=t)
    assert code == 200 and j['setup'] == {'labels': []}
    assert j['kinds'] == ['learning', 'doing', 'resting', 'stuck']
    assert all(j['explain'][k] for k in j['kinds'])


def test_labels_are_saved_cleaned_and_kept(srv2, tmp_path):
    P = srv2.port
    t = token(P)
    body = {'setup': {'labels': [
        {'name': '  logo   design ', 'kind': 'doing', 'apps': ['Photoshop.exe', 'notes.txt']},
        {'name': 'logo design', 'kind': 'learning'},          # same name again: dropped
        {'name': 'Other', 'kind': 'doing'},                    # reserved word: dropped
        {'name': 'revision', 'kind': 'nonsense'},              # unknown kind: dropped
        {'name': 'revision', 'kind': 'learning'}]}}
    code, j = call(P, '/api/setup', 'POST', body, token=t)
    assert code == 200
    assert [(l['name'], l['kind']) for l in j['setup']['labels']] == [('logo design', 'doing'), ('revision', 'learning')]
    assert j['setup']['labels'][0]['apps'] == ['photoshop.exe']      # only programs are kept
    assert json.load(open(tmp_path / 'setup.json'))['labels'][1]['name'] == 'revision'
    assert call(P, '/api/setup', token=t)[1]['setup'] == j['setup']   # reads back the same


def test_favicon_is_served_without_login_and_every_page_links_it(srv2):
    P = srv2.port
    code, raw = call(P, '/favicon.ico')
    assert code == 200 and raw[:4] == b'\x00\x00\x01\x00'          # a real .ico file
    for page in ('/setup', '/habits', '/agreement', '/'):
        assert b'rel="icon"' in call(P, page)[1]
