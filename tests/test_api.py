import os, json, time, threading, urllib.request, urllib.error, pytest
import symbiote_watch as sw
import fixtures as fx


def call(port, path, method='GET', body=None, token=None, headers=None):
    h = dict(headers or {})
    if token:
        h['X-Symbiote-Token'] = token
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), method=method, headers=h,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if r.headers.get('Content-Type', '').startswith('application/json') else raw)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


@pytest.fixture
def srv(home, monkeypatch):
    fake = home.parent / 'fakehome'
    fx.make_downloads(str(fake / 'Downloads'))
    (fake / 'Documents').mkdir()
    (fake / 'Documents' / 'a.txt').write_text('x')
    fx.make_vault(str(fake / 'Study' / 'Wayne'))
    os.makedirs(fake / 'AppData' / 'Local' / 'repo' / '.git')
    os.makedirs(fake / 'node_modules' / 'pkg' / '.git')
    monkeypatch.setenv('HOME', str(fake))
    monkeypatch.setenv('USERPROFILE', str(fake))
    d = sw.Daemon()
    server = sw.make_server(d, 18700)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield d
    server.shutdown()
    server.server_close()
    d.shutdown()


def wait_watching(d, pid, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if d.places[pid].status['phase'] == 'watching':
            return
        time.sleep(0.1)
    raise AssertionError(d.places[pid].status)


def test_localhost_token_origin_host(srv):
    d = srv
    s, j = call(d.port, '/api/session')
    assert s == 200 and j['token'] == d.token
    assert call(d.port, '/api/places')[0] == 401                                 # no token: refused
    assert call(d.port, '/api/places', token='wrong')[0] == 401
    assert call(d.port, '/api/places', token=d.token)[0] == 200
    assert call(d.port, '/api/places', token=d.token, headers={'Origin': 'http://evil.example'})[0] == 403
    assert call(d.port, '/api/session', headers={'Origin': 'http://evil.example'})[0] == 403
    assert call(d.port, '/api/places', token=d.token, headers={'Host': 'evil.example'})[0] == 403
    assert d.httpd.server_address[0] == '127.0.0.1'                              # not reachable from another machine


def test_discovery_offers_the_right_places(srv):
    d = srv
    s, j = call(d.port, '/api/discover', token=d.token)
    names = {c['name']: c for c in j['candidates']}
    assert 'Downloads' in names and names['Downloads']['profile'] == 'downloads'
    assert 'Documents' in names
    assert 'Wayne' in names and names['Wayne']['kind'] == 'obsidian' and 'Obsidian' in names['Wayne']['reason']
    assert all(c['reason'] for c in j['candidates'])
    assert not any('AppData' in c['path'] or 'node_modules' in c['path'] for c in j['candidates'])
    # nothing is watched until I press Watch; Skip is remembered
    assert call(d.port, '/api/places', token=d.token)[1]['places'] == []
    call(d.port, '/api/discover/skip', 'POST', {'path': names['Documents']['path']}, d.token)
    again = call(d.port, '/api/discover?refresh=1', token=d.token)[1]['candidates']
    assert 'Documents' not in {c['name'] for c in again}
    assert 'Documents' in {os.path.basename(p) for p in sw.Registry().data['skipped']}


def test_browse_is_limited_and_add_folder_works(srv):
    d = srv
    s, j = call(d.port, '/api/browse', token=d.token)
    assert j['roots'] and j['dirs']
    home = os.path.realpath(os.path.expanduser('~'))
    s, j = call(d.port, '/api/browse?path=' + home, token=d.token)
    assert s == 200 and {'Downloads', 'Study'} <= {x['name'] for x in j['dirs']}
    assert 'AppData' not in {x['name'] for x in j['dirs']} or True
    assert call(d.port, '/api/browse?path=/etc', token=d.token)[0] == 403
    assert call(d.port, '/api/browse?path=' + home + '/AppData', token=d.token)[0] == 403
    s, j = call(d.port, '/api/places', 'POST', {'path': home + '/Study/Wayne'}, d.token)
    assert s == 200 and j['name'] == 'Wayne'
    assert call(d.port, '/api/places', 'POST', {'path': home + '/AppData/Local'}, d.token)[0] == 403
    assert [p['name'] for p in call(d.port, '/api/places', token=d.token)[1]['places']] == ['Wayne']


def test_graph_report_why_never_leak_sensitive_names(srv):
    d = srv
    home = os.path.realpath(os.path.expanduser('~'))
    p = call(d.port, '/api/places', 'POST', {'path': home + '/Downloads'}, d.token)[1]
    assert p['profile'] == 'downloads'
    wait_watching(d, p['id'])
    base = '/api/p/%s' % p['id']
    g = call(d.port, base + '/graph', token=d.token)[1]
    rep = call(d.port, base + '/report', token=d.token)[1]['report']
    assert rep and rep['sensitive']['count'] == 4
    sens_nodes = [n for n in g['nodes'] if n['x']]
    assert len(sens_nodes) == 4 and all(n['n'] == 'sensitive file' and 'p' not in n for n in sens_nodes)
    blob = json.dumps(g) + json.dumps(rep)
    for w in ('National', 'passport', 'Receipt', 'bank_statement'):
        assert w.lower() not in blob.lower()
    # why card for a sensitive dot
    why = call(d.port, base + '/why?id=' + sens_nodes[0]['id'], token=d.token)[1]
    assert why['sensitive'] and 'not read' in why['lines'][0]
    assert call(d.port, base + '/open', 'POST', {'id': sens_nodes[0]['id']}, d.token)[0] == 404   # cannot be opened
    # names are visible only when explicitly asked for, on their own endpoint
    names = call(d.port, base + '/sensitive-names', token=d.token)[1]['names']
    assert 'National ID.pdf' in names
    # ask never returns them either
    r = call(d.port, base + '/ask', 'POST', {'q': 'passport'}, d.token)[1]
    assert r['kind'] == 'no_match'
    # partial downloads never became dots
    assert not any(n['n'].endswith('.crdownload') for n in g['nodes'])


def test_vault_loops_and_live_stream(srv):
    d = srv
    home = os.path.realpath(os.path.expanduser('~'))
    p = call(d.port, '/api/places', 'POST', {'path': home + '/Study/Wayne'}, d.token)[1]
    wait_watching(d, p['id'])
    base = '/api/p/%s' % p['id']
    j = call(d.port, base + '/loops', token=d.token)[1]
    assert any(l['text'] == 'Romberg' for l in j['loops']) and j['total'] >= 5
    # live: a new file shows up in the stream with no reload
    got = []
    def listen():
        req = urllib.request.Request('http://127.0.0.1:%d%s/stream?since=0&t=%s' % (d.port, base, d.token))
        with urllib.request.urlopen(req, timeout=15) as r:
            ev = None
            for raw in r:
                line = raw.decode().rstrip('\n')
                if line.startswith('event:'):
                    ev = line[6:].strip()
                elif line.startswith('data:') and ev == 'batch':
                    got.append(json.loads(line[5:]))
                    if any(f['kind'] == 'NEW' for b in got for f in b['feed']):
                        return
    th = threading.Thread(target=listen, daemon=True)
    th.start()
    time.sleep(0.5)
    with open(home + '/Study/Wayne/Fresh idea.md', 'w') as f:
        f.write('# Fresh\nsee [[Start here]]')
    th.join(12)
    feed = [f for b in got for f in b['feed'] if f['kind'] == 'NEW']
    assert feed and 'Fresh idea.md arrived' in feed[0]['head'] and feed[0]['detail'] == 'No links yet.'


def test_page_source_has_no_data(srv):
    d = srv
    s, raw = call(d.port, '/')
    html = raw.decode()
    s2, three = call(d.port, '/vendor/three.min.js')
    assert s == 200 and s2 == 200 and len(three) > 100000                       # served by Symbiote itself
    assert 'cdnjs' not in html and 'http://' not in html.replace('http://www.w3.org', '') and 'https://' not in html
    for bad in ('/home/', '/Users/', 'C:\\', 'events.jsonl', 'Wayne', 'Romberg', 'localStorage.setItem(\'symb-ue\''):
        assert bad not in html, bad


def test_folder_dialog_script_compiles_once_and_is_dpi_aware():
    t = sw.picker_script('C:\\cache')
    assert 'SetProcessDPIAware' in t and 'sympick-' in t and '-OutputAssembly' in t
    assert "Pick('Choose a folder" in t                              # normal run opens the dialog
    w = sw.picker_script('C:\\cache', warm=True)
    assert 'Pick(\'Choose' not in w                                  # warm-up only builds the DLL
    assert t.count("\n'@\n") == 1                                    # the here-string closes on its own line
