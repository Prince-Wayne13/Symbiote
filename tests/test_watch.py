import os, time, json, shutil
import symbiote_watch as sw
import fixtures as fx


def mk(home, name='W', profile='generic', build=fx.make_vault):
    root = home.parent / name
    build(str(root))
    pl = sw.Place({'id': 'p' + name, 'path': str(root), 'name': name, 'profile': profile})
    pl.load(); pl.reconcile(); pl.index_pending(initial=True)
    return root, pl


def settle(pl, n=3):
    for _ in range(n):
        pl.poll(sw.CFG())


def batches(pl):
    return pl.mem.last_batch


def test_baseline_counts_and_ignores(home):
    root, pl = mk(home)
    files = [r for r, n in pl.mem.nodes.items() if n['k'] == 'f']
    rels = [os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/') for d, _, fs in os.walk(root) for f in fs]
    on_disk = [r for r in rels if not r.startswith('.obsidian/') and '_symbiote/' not in r]
    assert sorted(files) == sorted(on_disk)                  # every file recorded, hidden and _symbiote skipped
    assert all(n['c'] is None for n in pl.mem.nodes.values())  # nothing from the baseline is "new"
    assert batches(pl) == 0


def test_save_one_note_is_one_batch_and_red(home):
    root, pl = mk(home)
    p = root / 'Start here.md'
    time.sleep(0.01)
    p.write_text(p.read_text() + '\nmore\n')
    os.utime(p, (time.time() + 5, time.time() + 5))
    settle(pl)
    assert batches(pl) == 1
    n = pl.mem.nodes['Start here.md']
    assert n['ed'] == 1 and n['h'] > 1.0                      # one edit, weight 1.2
    new = root / 'Brand new.md'
    new.write_text('# new\nlinks to [[Start here]]\n')
    settle(pl)
    n = pl.mem.nodes['Brand new.md']
    assert n['c'] is not None and n['idx'] is True            # created after the baseline: new; indexed by the job
    assert n['links'] == ['Start here']
    v = pl.node_view('Brand new.md', sw.Clock.now())
    assert v['c'] is not None and v['i'] == 1 and v['s'] > 0


def test_twenty_files_one_batch_small_heat(home):
    root, pl = mk(home)
    before = batches(pl)
    for i in range(20):
        (root / 'bulk' / f'n{i}.md').parent.mkdir(exist_ok=True)
        (root / 'bulk' / f'n{i}.md').write_text('x')
    settle(pl)
    assert batches(pl) == before + 1
    heats = [pl.mem.nodes[f'bulk/n{i}.md']['h'] for i in range(20)]
    assert max(heats) < 0.1                                    # 0.5 * 0.13
    evs = [json.loads(l) for l in open(pl.log_path())]
    assert {e['batch'] for e in evs if e['type'] == 'create' and e['path'].startswith('bulk/n')} == {before + 1}
    assert not any(e['type'] == 'co' and e['batch'] == before + 1 for e in evs)   # >12 files: no co-change links


def test_partial_download_is_silent_until_complete(home):
    root, pl = mk(home, 'D', 'downloads', fx.make_downloads)
    last = pl.mem.last_event_id
    part = root / 'big.zip.crdownload'
    for size in (100, 2000, 30000):                            # growing
        part.write_bytes(b'x' * size)
        settle(pl, 2)
    assert pl.mem.last_event_id == last                        # no noise at all
    part.write_bytes(b'x' * 30000)
    os.rename(part, root / 'big.zip')
    settle(pl)
    evs = [json.loads(l) for l in open(pl.log_path())]
    created = [e for e in evs if e['id'] > last and e['type'] == 'create']
    assert [e['path'] for e in created] == ['big.zip']         # one red dot, once
    assert evs[-1]['src'] in ('download', 'index') or any(e.get('src') == 'download' for e in created)


def test_growing_file_waits(home):
    root, pl = mk(home)
    f = root / 'growing.md'
    f.write_text('a')
    pl.poll(sw.CFG())                                          # first sighting
    f.write_text('ab')
    pl.poll(sw.CFG())                                          # changed again: not stable yet
    assert 'growing.md' not in pl.mem.nodes
    settle(pl, 2)
    assert 'growing.md' in pl.mem.nodes


def test_rename_keeps_history(home):
    root, pl = mk(home)
    n = pl.mem.nodes['Start here.md']
    sw.bump(n, 2.0, sw.Clock.now(), sw.CFG())
    heat_before, edits = n['h'], n['ed']
    os.rename(root / 'Start here.md', root / 'Home.md')
    settle(pl)
    assert 'Start here.md' not in pl.mem.nodes and 'Home.md' in pl.mem.nodes
    assert pl.mem.nodes['Home.md']['h'] == heat_before and pl.mem.nodes['Home.md']['ed'] == edits
    assert pl.mem.nodes['Home.md']['c'] is None                # a rename is not a new file


def test_delete(home):
    root, pl = mk(home)
    os.remove(root / 'Ask sir.md') if (root / 'Ask sir.md').exists() else os.remove(root / '05 School/Num/Ask sir.md')
    settle(pl)
    assert '05 School/Num/Ask sir.md' not in pl.mem.nodes


def test_killed_mid_batch_loses_nothing(home):
    root, pl = mk(home)
    pl.snapshot(True)
    snap = batches(pl)
    # the program logs the batch and then dies before it can write its snapshot
    (root / 'late.md').write_text('# late\n[[Start here]]\n')
    files, dirs, partials = sw.scan_tree(str(root), sw.CFG())
    with pl.lock:
        changes = pl.compute_changes(files, dirs)
    pl.flush(changes, 'edit')
    pl.logf.flush()
    stale_state = json.load(open(os.path.join(pl.dir, 'state.json')))
    assert 'late.md' not in stale_state['nodes']               # the snapshot on disk is behind the log
    pl2 = sw.Place({'id': pl.id, 'path': str(root), 'name': 'W', 'profile': 'generic'})
    replayed = pl2.load()
    assert replayed > 0 and 'late.md' in pl2.mem.nodes and pl2.mem.last_batch == snap + 1
    # ...and a half-written last line is tolerated
    with open(pl.log_path(), 'a') as f:
        f.write('{"id": 9999, "type": "cre')
    pl3 = sw.Place({'id': pl.id, 'path': str(root), 'name': 'W', 'profile': 'generic'})
    pl3.load()
    assert 'late.md' in pl3.mem.nodes


def test_changes_made_while_off_catch_up(home):
    root, pl = mk(home)
    pl.snapshot(True)
    (root / 'while off.md').write_text('# hi')
    os.remove(root / 'Tax notes.md')
    pl2 = sw.Place({'id': pl.id, 'path': str(root), 'name': 'W', 'profile': 'generic'})
    pl2.load()
    pl2.reconcile()
    assert 'while off.md' in pl2.mem.nodes and 'Tax notes.md' not in pl2.mem.nodes
    assert pl2.mem.nodes['while off.md']['c'] is not None


def test_open_search_heat_rules(home):
    root, pl = mk(home)
    nodes = [r for r in pl.mem.nodes if r.endswith('.md') and not pl.mem.nodes[r]['s']]
    a, b, c, d = nodes[:4]
    pl.ask('Romberg')                                          # (matches 'What to check'? names only; use a name that matches)
    target = 'Start here.md'
    pl.append([{'type': 'search', 'q': 'start', 'results': [target], 'terms': ['start']}])
    s = sw.score_of(sw.heat_now(pl.mem.nodes[target], sw.Clock.now(), sw.CFG()), sw.CFG())
    assert sw.CFG()['scored_score'] < s < sw.CFG()['hot_score']          # lit faintly, never working memory
    for _ in range(4):
        pl.append([{'type': 'open', 'path': a}])
    assert sw.score_of(sw.heat_now(pl.mem.nodes[a], sw.Clock.now(), sw.CFG()), sw.CFG()) >= sw.CFG()['hot_score']
    for _ in range(2):
        pl.append([{'type': 'modify', 'path': b, 'k': 'f', 'size': 1, 'mt': time.time(), 'bn': 1}])
    assert sw.score_of(sw.heat_now(pl.mem.nodes[b], sw.Clock.now(), sw.CFG()), sw.CFG()) >= sw.CFG()['hot_score']
    sw.Clock.offset += 365 * 86400
    assert sw.score_of(sw.heat_now(pl.mem.nodes[a], sw.Clock.now(), sw.CFG()), sw.CFG()) < 0.001   # a year later: cold


def test_forget_removes_activity_only(home):
    root, pl = mk(home)
    a = 'Start here.md'
    pl.append([{'type': 'modify', 'path': a, 'k': 'f', 'size': 5, 'mt': time.time(), 'bn': 1}])
    sw.Clock.offset += 20                       # a real open comes later than the save, not as its echo
    pl.append([{'type': 'open', 'path': a}] * 1)
    h_edit_open = pl.mem.nodes[a]['h']
    pl.forget()
    n = pl.mem.nodes[a]
    assert n['op'] == 0 and n['ha'] == 0 and 0 < n['h'] < h_edit_open     # the edit's heat stays, the open's goes


def test_truth_guard_grade(home):
    root, pl = mk(home)
    r = pl.ask('what is my predicted grade for numerical methods?')
    assert r['kind'] == 'not_enough_evidence' and 'marks' in r['missing'].lower()


def test_never_writes_inside_watched_folder(home):
    def snap(root):
        return sorted((os.path.relpath(os.path.join(d, f), root), os.stat(os.path.join(d, f)).st_mtime_ns, os.path.getsize(os.path.join(d, f)))
                      for d, ds, fs in os.walk(root) for f in fs) + sorted(os.path.relpath(os.path.join(d, x), root) for d, ds, fs in os.walk(root) for x in ds)
    root = home.parent / 'RO'
    fx.make_vault(str(root))
    before = snap(str(root))
    pl = sw.Place({'id': 'ro', 'path': str(root), 'name': 'RO', 'profile': 'generic'})
    pl.load(); pl.reconcile(); pl.index_pending(initial=True); pl.snapshot(True)
    pl.ask('check'); pl.open_node(sw.nid('Start here.md')); settle(pl)
    assert snap(str(root)) == before


# ── search: names, folders and inside notes, recent edits first, open links
def _docx(path, text, mtime):
    import zipfile
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('word/document.xml', '<w:document><w:body><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:body></w:document>' % text)
    os.utime(path, (mtime, mtime))


def _search_place(home):
    root, pl = mk(home)
    now = time.time()
    fx.w(str(root / 'Biology' / 'lecture 4.md'), '# Lecture 4\nEnzymes lower the activation energy of a reaction.\n', now - 3600)
    fx.w(str(root / 'Biology' / 'old summary.md'), '# Old\nEnzymes were covered in first year.\n', now - 60 * 86400)
    _docx(str(root / 'Biology' / 'essay draft.docx'), 'My essay on enzyme kinetics &amp; inhibitors', now - 2 * 86400)
    fx.w(str(root / 'Tax notes.md'), 'enzymes secret', now)   # sensitive name: never read, never returned
    pl.reconcile(); pl.index_pending(initial=True)
    return root, pl


def test_search_finds_text_inside_notes_and_word_docs(home):
    root, pl = _search_place(home)
    r = pl.ask('enzyme')
    names = [x['name'] for x in r['results']]
    assert r['kind'] == 'matches'
    assert 'lecture 4.md' in names and 'essay draft.docx' in names          # the word is only inside these
    hit = next(x for x in r['results'] if x['name'] == 'lecture 4.md')
    assert 'inside' in hit['where'] and 'activation energy' in hit['snippet']
    docx = next(x for x in r['results'] if x['name'] == 'essay draft.docx')
    assert 'kinetics & inhibitors' in docx['snippet']
    assert 'sensitive file' not in names and 'Tax notes.md' not in names


def test_search_recent_edit_comes_first(home):
    root, pl = _search_place(home)
    r = pl.ask('the file I was editing about enzymes lately')
    names = [x['name'] for x in r['results']]
    assert names.index('lecture 4.md') < names.index('old summary.md')
    assert r['results'][0]['name'] == 'lecture 4.md'
    assert 'Recent edits first' in r['detail']


def test_search_by_time_alone_lists_recent_files(home):
    root, pl = _search_place(home)
    r = pl.ask('what was I editing today')
    assert r['kind'] == 'matches' and r['results'][0]['name'] == 'lecture 4.md'


def test_search_never_reads_sensitive_or_downloads(home):
    root, pl = _search_place(home)
    pl.ask('enzymes')
    assert not any(rel == 'Tax notes.md' for kind, rel in sw.AUDIT)
    droot, dl = mk(home, 'D', 'downloads', fx.make_downloads)
    before = len(sw.AUDIT)
    dl.ask('report')
    assert not any(kind == 'read' for kind, rel in sw.AUDIT[before:])      # a Downloads place is matched by name only


def test_search_cache_rereads_only_changed_files(home):
    root, pl = _search_place(home)
    pl.ask('enzymes')
    n1 = sum(1 for k, r in sw.AUDIT if k == 'read' and r == 'Biology/lecture 4.md')
    pl.ask('activation')
    assert sum(1 for k, r in sw.AUDIT if k == 'read' and r == 'Biology/lecture 4.md') == n1


def test_launch_opens_only_safe_files_and_counts_as_open(home, monkeypatch):
    root, pl = _search_place(home)
    seen = []
    monkeypatch.setattr(sw, 'launch_path', lambda full: seen.append(full))
    assert pl.launch_node(sw.nid('Biology/lecture 4.md'))['ok']
    assert seen == [os.path.realpath(str(root / 'Biology' / 'lecture 4.md'))]
    assert pl.mem.nodes['Biology/lecture 4.md']['op'] == 1
    assert pl.launch_node(sw.nid('Tax notes.md')) is None                  # sensitive
    assert pl.launch_node(sw.nid('Biology')) is None                       # a folder
    assert pl.launch_node('nope') is None and len(seen) == 1
