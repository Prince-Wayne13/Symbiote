import os, json, threading, pytest
import symbiote_watch as sw
import symbiote_browser as sb
from test_api import call

EXT = 'chrome-extension://' + sb.EXTENSION_ID


@pytest.fixture
def srv(home, monkeypatch):
    monkeypatch.setattr(sb, 'LOG_DIR', str(home))
    d = sw.Daemon()
    server = sw.make_server(d, 18701)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield d
    server.shutdown()
    server.server_close()      # free the port, or later tests run out of ports
    d.shutdown()


def lines(home):
    p = sb.log_path()
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []


# ---- clean(): what may be kept
def test_clean_keeps_known_fields_and_drops_unknown_ones():
    r = sb.clean({'kind': 'video', 'tag': 'learning', 'playing': True, 'browser': 'edge',
                  'title': 'Lecture 3', 'url': 'https://x.test/a?b=1', 'text': 'page words', 'extra': 1}, 100.0)
    assert set(r) == {'t', 'kind', 'tag', 'playing', 'browser', 'title', 'url', 'split', 'layout'} and r['split'] is False
    assert r['t'] == 100.0 and r['playing'] is True and r['browser'] == 'edge'
    assert r['title'] == 'Lecture 3' and r['url'] == 'https://x.test/a?b=1'


def test_clean_rejects_unknown_kind():
    assert sb.clean({'kind': 'banking'}, 1.0) is None
    assert sb.clean('nope', 1.0) is None


def test_clean_title_and_url_are_capped_and_cleaned():
    r = sb.clean({'kind': 'other', 'title': 'a\nb' + 'x' * 500, 'url': 'u' * 5000}, 1.0)
    assert '\n' not in r['title'] and len(r['title']) == 300 and len(r['url']) == 2000
    assert 'title' not in sb.clean({'kind': 'other', 'title': ''}, 1.0)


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
    assert len(rows) == 1 and rows[0]['kind'] == 'pdf' and rows[0]['title'] == 'secret'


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


def test_default_folder_is_the_data_folder_not_the_program_folder():
    # SH8: browser_tabs.jsonl sits in the user's data folder, beside front.jsonl
    import symbiote_paths
    assert os.path.dirname(sb.log_path()) == symbiote_paths.data_dir()
    assert os.path.dirname(sb.log_path()) != os.path.dirname(os.path.abspath(sw.__file__))
    assert os.path.basename(sb.log_path()) == 'browser_tabs.jsonl'


def test_split_view_keeps_the_other_pages_too():
    r = sb.clean({'kind': 'pdf', 'title': 'notes.pdf', 'url': 'file:///C:/s/notes.pdf', 'split': True,
                  'others': [{'kind': 'ai_chat', 'domain': 'gemini.google.com', 'title': 'Gemini', 'extra': 1},
                             {'kind': 'bogus'}, 'junk']}, 5.0)
    assert r['split'] is True and len(r['others']) == 1
    assert r['others'][0]['kind'] == 'ai_chat' and r['others'][0]['domain'] == 'gemini.google.com'
    assert 'extra' not in r['others'][0]


def test_split_must_be_true_and_others_are_capped():
    r = sb.clean({'kind': 'other', 'split': 'yes', 'others': [{'kind': 'other'}] * 9}, 1.0)
    assert r['split'] is False and len(r['others']) == 3


def test_layout_is_split_single_or_unknown():
    assert sb.clean({'kind': 'pdf', 'split': True, 'layout': 'split'}, 1.0)['layout'] == 'split'
    assert sb.clean({'kind': 'pdf', 'layout': 'unknown'}, 1.0)['layout'] == 'unknown'      # old Chrome: not the same as "not split"
    assert sb.clean({'kind': 'pdf', 'layout': 'weird'}, 1.0)['layout'] == 'single'
    assert sb.clean({'kind': 'pdf', 'split': True}, 1.0)['layout'] == 'split'              # extension from before layout existed


def test_blob_and_viewer_urls_are_kept():
    r = sb.clean({'kind': 'pdf', 'domain': 'web.whatsapp.com', 'url': 'blob:https://web.whatsapp.com/1234-abcd', 'title': 'Lecture.pdf'}, 1.0)
    assert r['url'].startswith('blob:') and r['domain'] == 'web.whatsapp.com'
