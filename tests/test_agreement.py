import os, json, threading, urllib.request, pytest
import symbiote_watch as sw
import symbiote_paths
from test_api import call


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def raw_get(port, path):
    op = urllib.request.build_opener(NoRedirect)
    try:
        r = op.open('http://127.0.0.1:%d%s' % (port, path))
        return r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers)


@pytest.fixture
def fresh(home):
    """A person who has not agreed yet."""
    os.remove(symbiote_paths.agreement_file())
    started = []
    d = sw.Daemon()
    d.start_places = lambda: started.append('places')
    server = sw.make_server(d, 18900)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    d._started = started
    yield d
    server.shutdown()
    server.server_close()
    d.shutdown()


def token(port):
    return call(port, '/api/session')[1]['token']


def test_not_accepted_by_default(fresh):
    assert symbiote_paths.agreement_accepted() is False
    code, j = call(fresh.port, '/api/agreement', token=token(fresh.port))
    assert code == 200 and j['accepted'] is False


def test_nothing_starts_before_acceptance(fresh):
    fresh.start_recording()
    assert fresh.recording is False and fresh._started == []
    assert fresh.front is None and fresh.input is None and fresh.device is None and fresh.cycle is None


def test_pages_send_you_to_the_agreement(fresh):
    for path in ('/', '/setup'):
        code, headers = raw_get(fresh.port, path)
        assert code == 302 and headers['Location'] == '/agreement'
    code, raw = call(fresh.port, '/agreement')
    assert code == 200 and b'Until you agree below, Symbiote records nothing' in raw


def test_browser_tabs_and_folders_are_refused_before_acceptance(fresh, tmp_path):
    P, t = fresh.port, token(fresh.port)
    code, _ = call(P, '/api/browser/tab', 'POST', {'kind': 'docs', 'domain': 'example.com', 'title': 'x'}, token=t)
    assert code == 403
    code, _ = call(P, '/api/places', 'POST', {'path': str(tmp_path)}, token=t)
    assert code == 403
    assert not os.path.exists(os.path.join(symbiote_paths.data_dir(), 'browser_tabs.jsonl'))


def test_accepting_needs_a_clear_yes_and_the_right_version(fresh):
    P, t = fresh.port, token(fresh.port)
    assert call(P, '/api/agreement', 'POST', {}, token=t)[0] == 400
    assert call(P, '/api/agreement', 'POST', {'accept': 'yes', 'version': symbiote_paths.AGREEMENT_VERSION}, token=t)[0] == 400
    assert call(P, '/api/agreement', 'POST', {'accept': True, 'version': 'old'}, token=t)[0] == 400
    assert symbiote_paths.agreement_accepted() is False


def test_accepting_saves_the_version_and_starts_recording(fresh, monkeypatch):
    monkeypatch.setattr(sw.symbiote_front, 'start', lambda cfg: 'front')
    monkeypatch.setattr(sw.symbiote_input, 'start', lambda cfg: 'input')
    monkeypatch.setattr(sw.symbiote_device, 'start', lambda cfg: 'device')
    P, t = fresh.port, token(fresh.port)
    code, j = call(P, '/api/agreement', 'POST', {'accept': True, 'version': symbiote_paths.AGREEMENT_VERSION}, token=t)
    assert code == 200 and j['accepted'] is True
    saved = json.load(open(symbiote_paths.agreement_file()))
    assert saved['version'] == symbiote_paths.AGREEMENT_VERSION and saved['accepted_at'] > 0
    assert fresh.recording is True and fresh._started == ['places']
    assert (fresh.front, fresh.input, fresh.device) == ('front', 'input', 'device')
    assert raw_get(fresh.port, '/')[0] == 200


def test_an_older_agreement_is_asked_again(home):
    with open(symbiote_paths.agreement_file(), 'w') as f:
        json.dump({'version': 'older', 'accepted_at': 1}, f)
    assert symbiote_paths.agreement_accepted() is False


def test_a_damaged_agreement_file_counts_as_not_accepted(home):
    with open(symbiote_paths.agreement_file(), 'w') as f:
        f.write('{not json')
    assert symbiote_paths.agreement_accepted() is False


# ---- recording waits for the end of setup, not just the agreement
def test_recording_waits_for_setup(home):
    import symbiote_paths
    (home / 'setup_done.json').unlink()
    assert symbiote_paths.agreement_accepted() is True
    assert symbiote_paths.setup_done() is False
    assert symbiote_paths.recording_allowed() is False
    symbiote_paths.finish_setup()
    assert symbiote_paths.recording_allowed() is True


def test_older_install_counts_as_set_up(home):
    import symbiote_paths
    (home / 'setup_done.json').unlink()
    (home / 'answers.jsonl').write_text('{}\n')
    assert symbiote_paths.setup_done() is True


def test_first_question_waits_fifteen_minutes():
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
    import symbiote_checkin as K
    assert K.FIRST_ASK_AFTER == 15 * 60
    s = K.Scheduler({'last_asked': 1000.0, 'wait': K.FIRST_ASK_AFTER})
    assert s.due_in(1000.0 + 600) > 0          # still waiting after 10 minutes
    assert s.due_in(1000.0 + 901) < 0          # due after 15
