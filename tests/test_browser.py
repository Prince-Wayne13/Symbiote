import os, json, threading, pytest
import symbiote_watch as sw
import symbiote_browser as sb
from test_api import call

EXT = 'chrome-extension://' + sb.EXTENSION_ID


@pytest.fixture
def srv(home):
    d = sw.Daemon()
    server = sw.make_server(d, 18701)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield d
    server.shutdown()
    d.shutdown()


def lines(home):
    p = sb.log_path(str(home))
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []


# ---- clean(): what may be kept
def test_clean_keeps_only_allowed_fields():
    r = sb.clean({'kind': 'video', 'tag': 'learning', 'playing': True, 'browser': 'edge',
                  'title': 'My secret page', 'url': 'https://x.test/a?b=1', 'text': 'page words'}, 100.0)
    assert set(r) == {'t', 'kind', 'tag', 'playing', 'browser'}
    assert r['t'] == 100.0 and r['playing'] is True and r['browser'] == 'edge'


def test_clean_rejects_unknown_kind():
    assert sb.clean({'kind': 'banking'}, 1.0) is None
    assert sb.clean('nope', 1.0) is None


def test_clean_domain_only_when_plain_site_name():
    assert sb.clean({'kind': 'pdf', 'domain': 'youtube.com'}, 1.0)['domain'] == 'youtube.com'
    assert 'domain' not in sb.clean({'kind': 'pdf', 'domain': 'https://x.test/page?q=1'}, 1.0)
    assert 'domain' not in sb.clean({'kind': 'pdf'}, 1.0)


def test_clean_tag_is_trimmed_and_stripped():
    r = sb.clean({'kind': 'other', 'tag': ' ' + 'a' * 100 + '\n'}, 1.0)
    assert len(r['tag']) == 40 and '\n' not in r['tag']
    assert sb.clean({'kind': 'other', 'tag': 5}, 1.0)['tag'] == ''


def test_clean_playing_must_be_true_not_just_truthy():
    assert sb.clean({'kind': 'other', 'playing': 'yes'}, 1.0)['playing'] is False


# ---- the server door
def test_extension_can_get_session_and_post_tab(srv, home):
    st, body = call(srv.port, '/api/session', headers={'Origin': EXT})
    assert st == 200
    st, _ = call(srv.port, '/api/browser/tab', 'POST', {'kind': 'pdf', 'tag': 'reading', 'title': 'secret'},
                 token=body['token'], headers={'Origin': EXT})
    assert st == 200
    rows = lines(home)
    assert len(rows) == 1 and rows[0]['kind'] == 'pdf' and 'title' not in rows[0]
    assert 'secret' not in open(sb.log_path(str(home))).read()


def test_other_origins_still_refused(srv):
    for origin in ('https://evil.test', 'chrome-extension://abcdefghijklmnopabcdefghijklmnop'):
        st, _ = call(srv.port, '/api/session', headers={'Origin': origin})
        assert st == 403


def test_extension_origin_cannot_reach_other_routes(srv):
    _, body = call(srv.port, '/api/session', headers={'Origin': EXT})
    for path, method in (('/api/config', 'GET'), ('/api/places', 'GET'), ('/api/shutdown', 'POST')):
        st, _ = call(srv.port, path, method, {} if method == 'POST' else None, token=body['token'], headers={'Origin': EXT})
        assert st == 403


def test_tab_post_needs_token(srv, home):
    st, _ = call(srv.port, '/api/browser/tab', 'POST', {'kind': 'pdf'}, headers={'Origin': EXT})
    assert st == 401 and lines(home) == []
    st, _ = call(srv.port, '/api/browser/tab', 'POST', {'kind': 'pdf'}, token='wrong', headers={'Origin': EXT})
    assert st == 401


def test_bad_kind_gets_400(srv, home):
    _, body = call(srv.port, '/api/session', headers={'Origin': EXT})
    st, _ = call(srv.port, '/api/browser/tab', 'POST', {'kind': 'x'}, token=body['token'], headers={'Origin': EXT})
    assert st == 400 and lines(home) == []


def test_preflight_only_for_our_extension(srv):
    import urllib.request, urllib.error
    def opt(origin, path):
        req = urllib.request.Request('http://127.0.0.1:%d%s' % (srv.port, path), method='OPTIONS', headers={'Origin': origin})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.headers.get('Access-Control-Allow-Origin')
        except urllib.error.HTTPError as e:
            return e.code, None
    assert opt(EXT, '/api/browser/tab') == (204, EXT)
    assert opt('https://evil.test', '/api/browser/tab')[0] == 403
    assert opt(EXT, '/api/config')[0] == 403
