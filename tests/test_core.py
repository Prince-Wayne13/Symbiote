import os, math, json, sys, time, shutil, datetime
import pytest
import symbiote_watch as sw
from conftest import freeze_to
import fixtures as fx

DAY = 86400


def fresh_node(cfg, t=1000.0):
    n = sw.new_node('x.md', 'f', 10, t, cfg)
    n['h'], n['ht'] = 0.0, t
    return n


def score_after(cfg, ops, t0=1000.0, later=0):
    n = fresh_node(cfg, t0)
    for t, amt in ops:
        sw.bump(n, amt, t, cfg)
    return sw.score_of(sw.heat_now(n, t0 + later, cfg), cfg)


# ── 8.2 heat table
def test_batch_weights(home):
    c = sw.CFG()
    assert [round(sw.batch_weight(n, c), 2) for n in (1, 5, 20, 400)] == [1.2, 0.47, 0.13, 0.01]


def test_heat_table(home):
    c = sw.CFG()
    t = 1000.0
    assert score_after(c, [(t, 0.5)]) == pytest.approx(0.15, abs=0.01)       # 1 search, top result
    assert score_after(c, [(t, 0.3)]) == pytest.approx(0.10, abs=0.01)       # second result
    assert score_after(c, [(t, 0.6)]) == pytest.approx(0.18, abs=0.01)       # 1 open
    assert score_after(c, [(t, 1.2)]) == pytest.approx(0.33, abs=0.01)       # 1 edit
    assert score_after(c, [(t, 0.6)] * 3) == pytest.approx(0.45, abs=0.01)   # 3 opens
    four = score_after(c, [(t, 0.6)] * 4)
    assert four == pytest.approx(0.55, abs=0.01) and four >= c['hot_score']  # 4 opens: working memory
    assert score_after(c, [(t, 1.2)] * 2) >= c['hot_score']                  # 2 edits
    spread = score_after(c, [(t + i * DAY, 0.6) for i in range(4)], later=3 * DAY)
    assert spread == pytest.approx(0.51, abs=0.01)                           # one a day for 4 days: just in
    assert score_after(c, [(t, sw.batch_weight(20, c))]) == pytest.approx(0.04, abs=0.01)
    one = score_after(c, [(t, 0.5)])
    assert one < c['hot_score']                                              # one search never reaches working memory


def test_one_year_is_cold(home):
    c = sw.CFG()
    n = fresh_node(c)
    sw.bump(n, 1.0, 1000.0, c)
    sw.Clock.offset = 0
    assert sw.heat_now(n, 1000.0 + 365 * DAY, c) < 0.001


def test_link_rules(home):
    c = sw.CFG()
    e = {'w': 0.5, 't': 0.0, 'on': True}
    sw.hebb(e, c['strengthen_rate'], 0.0, c)
    assert e['w'] == pytest.approx(0.55)
    assert sw.edge_w({'w': 1.0, 't': 0.0}, 21 * DAY, c) == pytest.approx(math.exp(-21 / 30), rel=1e-6)


# ── sensitive names
@pytest.mark.parametrize('name,expected', [
    ('National ID.pdf', True), ('my_id_card.jpg', True), ('NationalID.pdf', True), ('bank_statement_march.pdf', True),
    ('Receipt-2024.pdf', True), ('passport scan.jpg', True), ('Tax notes.md', True), ('invoices.xlsx', True),
    ('video.mp4', False), ('midterm.pdf', False), ('Valid.pdf', False), ('taxi.png', False), ('Identity politics.docx', False),
    ('lecture 5.pdf', False)])
def test_sensitive(home, name, expected):
    assert sw.is_sensitive(name) is expected


# ── 8.7 loops
def test_loops_vault(home):
    freeze_to(2026, 12, 2)
    vault = home.parent / 'Wayne'
    fx.make_vault(str(vault))
    pl = sw.Place({'id': 'v1', 'path': str(vault), 'name': 'Wayne', 'profile': 'generic'})
    pl.load()
    pl.reconcile()
    pl.index_pending(initial=True)
    lp = pl.loops()
    texts = {l['text']: l for l in lp}
    assert texts['Romberg']['days_overdue'] == 52
    assert texts['Units for every parameter must be checked']['days_overdue'] == 32
    assert texts['Know the parameters']['days_overdue'] == 32
    q = texts['Third taylor polynomial???']
    assert q['kind'] == 'question' and q['source']['name'] == 'Ask sir' and q['source']['line'] == 2
    # each once, even though the course folders exist twice, with a note on where else
    assert [l['text'] for l in lp].count('Romberg') == 1
    assert texts['Romberg']['also_in'] and texts['Romberg']['source']['line'] == 2
    assert 'Trapezoid done' not in texts                     # done items are closed
    assert 'inside a code fence is ignored' not in texts
    assert 'file taxes' not in texts                         # sensitive name: not read
    assert 'write the viewer' in texts                       # TODO marker
    # overdue first, most overdue first
    assert [l['text'] for l in lp[:3]] == ['Romberg', 'Know the parameters', 'Units for every parameter must be checked']
    assert not any(p == 'Tax notes.md' for _, p in sw.AUDIT)


def test_done_and_snooze(home):
    freeze_to(2026, 12, 2)
    vault = home.parent / 'V'
    fx.make_vault(str(vault))
    pl = sw.Place({'id': 'v2', 'path': str(vault), 'name': 'V', 'profile': 'generic'})
    pl.load(); pl.reconcile(); pl.index_pending(initial=True)
    key = next(l['key'] for l in pl.loops() if l['text'] == 'Romberg')
    pl.loop_action(key, 'done')
    assert 'Romberg' not in [l['text'] for l in pl.loops()]


def test_written_links_resolve(home):
    vault = home.parent / 'V2'
    fx.make_vault(str(vault))
    pl = sw.Place({'id': 'v3', 'path': str(vault), 'name': 'V', 'profile': 'generic'})
    pl.load(); pl.reconcile(); pl.index_pending(initial=True)
    g = pl.graph()
    wiki = [e for e in g['edges'] if e['t'] == 'wiki']
    byid = {n['id']: n['n'] for n in g['nodes']}
    pairs = {(byid[e['a']], byid[e['b']]) for e in wiki}
    assert ('Start here.md', 'What to check.md') in pairs
    assert ('Start here.md', 'Ask sir.md') in pairs
    assert len(wiki) == 2                                    # [[Missing note]] has no target


# ── 8.11 downloads, and the guard
def _install_audit():
    opened = []
    def hook(event, args):
        if event == 'open' and isinstance(args[0], str) and '/dl_fixture/' in args[0].replace('\\', '/'):
            opened.append(args[0])
    sys.addaudithook(hook)
    return opened

_OPENED = _install_audit()


def test_downloads_report_and_guard(home):
    root = home.parent / 'dl_fixture'
    fx.make_downloads(str(root))
    del _OPENED[:]
    cfg = sw.CFG()
    files, dirs, partials = sw.scan_tree(str(root), cfg)
    rep, sens = sw.analyze_downloads(str(root), files, dirs, partials, cfg, time.time(), {})
    ov = rep['overview']
    assert ov['files'] == len(files) and ov['files'] == 14   # 16 minus the two partials
    d = rep['duplicates']
    assert d['groups'] == 1 and d['copies'] == 2 and d['wasted'] == 2000
    assert rep['leftovers']['count'] == 1 and rep['leftovers']['names'] == ['movie.mp4.crdownload']   # fresh.crdownload is not old
    assert rep['installers']['count'] == 1
    assert rep['twins'] == [{'archive': 'old.zip', 'folder': 'old', 'bytes': 600, 'folder_files': 1}]
    assert rep['copy_pattern']['count'] == 1                  # report (1).docx; a (1).pdf is an exact duplicate instead
    assert rep['biggest'][0]['name'] == 'big.iso' and rep['biggest'][0]['size'] == 3 * 1024 * 1024
    assert rep['stale']['count'] == 1 and rep['stale']['top'][0]['name'] == 'ancient.txt'
    assert rep['sensitive']['count'] == 4
    assert sorted(os.path.basename(s) for s in sens) == ['National ID.pdf', 'Receipt-2024.pdf', 'bank_statement_march.pdf', 'passport scan.jpg']
    # proposals: each file once, sum computed by code
    assert sum(p['bytes'] for p in rep['proposals']) == rep['reclaimable']
    ids = [p['id'] for p in rep['proposals']]
    assert ids == ['partials', 'dups', 'twins', 'installers', 'copies']
    assert all(p['status'] == 'pending' for p in rep['proposals'])
    # nothing sensitive leaks into the report body
    body = json.dumps(rep).lower()
    for word in ('national', 'passport', 'receipt', 'bank_statement'):
        assert word not in body
    # guard: the only files ever opened are non-sensitive duplicate candidates, and only to hash their bytes
    opened = {os.path.basename(p) for p in _OPENED}
    # (report.docx and report (1).docx have the same size, so they are legitimate duplicate candidates too)
    assert opened and opened <= {'a.pdf', 'a (1).pdf', 'report.docx', 'report (1).docx'}, opened
    assert not any(sw.is_sensitive(os.path.basename(p)) for p in _OPENED)
    assert {p for k, p in sw.AUDIT} <= {'a.pdf', 'a (1).pdf', 'sub/a.pdf', 'report.docx', 'report (1).docx'}
    assert not {'passport scan.jpg', 'National ID.pdf', 'Receipt-2024.pdf', 'bank_statement_march.pdf', 'big.iso', 'setup.exe'} & {p for k, p in sw.AUDIT}
    assert all(k == 'hash' for k, _ in sw.AUDIT)


def test_hash_refuses_sensitive(home, tmp_path):
    f = tmp_path / 'my passport.jpg'
    f.write_bytes(b'x')
    with pytest.raises(PermissionError):
        sw.hash_file(str(f), 'my passport.jpg')
    assert sw.read_text(str(tmp_path), 'my passport.jpg', 'generic') is None
    (tmp_path / 'notes.md').write_text('hi')
    assert sw.read_text(str(tmp_path), 'notes.md', 'downloads') is None   # the Downloads profile has no readers
    assert sw.read_text(str(tmp_path), 'notes.md', 'generic') == 'hi'
