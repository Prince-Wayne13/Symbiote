"""One heat, one link rule: Algos copies both from the watcher's Mem (the master), never recomputes them."""
import os, time, math
import numpy as np
import symbiote_watch as sw
import symbiote_algos as A

DAY = 86400.0


def events(t0):
    ev = []
    for p in ('a.md', 'b.md', 'c.md'):
        ev.append({'type': 'create', 'path': p, 'k': 'f', 'size': 10, 't': t0, 'mt': t0, 'base': True})
    ev += [{'type': 'modify', 'path': 'a.md', 'k': 'f', 'size': 11, 't': t0 + 100, 'mt': t0 + 100, 'bn': 1},
           {'type': 'open', 'path': 'a.md', 't': t0 + 3 * 3600},          # a real open, hours after the save
           {'type': 'open', 'path': 'b.md', 't': t0 + 3 * 3600 + 60},
           {'type': 'co', 'paths': ['a.md', 'c.md'], 't': t0 + DAY},
           {'type': 'search', 'q': 'x', 'results': ['b.md', 'c.md'], 'terms': ['x'], 't': t0 + 2 * DAY},
           {'type': 'open', 'path': 'c.md', 't': t0 + 3 * DAY}]
    return ev


def test_algos_heat_and_links_equal_the_watchers(home):
    t0 = 1_800_000_000.0
    ev = events(t0)
    master = sw.Mem()
    cfg = sw.CFG()
    for e in ev:
        master.apply(e, cfg)
    m = A.TensorMemory().load(ev)
    t = m.now
    for p in m.paths:
        assert math.isclose(m.X[m.idx[p], 0], sw.heat_now(master.nodes[p], t, cfg), rel_tol=1e-9, abs_tol=1e-12)
    for k, e in master.edges.items():
        a, b = k.split('\t')[:2]
        assert math.isclose(m.A[m.idx[a], m.idx[b]], sw.edge_w(e, t, cfg), rel_tol=1e-9)
        assert m.A[m.idx[a], m.idx[b]] == m.A[m.idx[b], m.idx[a]]
    assert len(master.edges) > 0 and m.A.max() > 0


def test_algos_follows_a_changed_setting(home):
    """Change heat_open in the config and Algos follows: it has no heat number of its own."""
    ev = events(1_800_000_000.0)
    m1 = A.TensorMemory().load(ev)
    sw.CFG()['heat_open'] = 1.2          # the live config object the watcher reads
    try:
        m2 = A.TensorMemory().load(ev)
    finally:
        sw.CFG()['heat_open'] = 0.6
    i = m1.idx['b.md']
    assert m2.X[m2.idx['b.md'], 0] > m1.X[i, 0]


def test_save_echo_is_dropped_by_the_watcher_and_algos(home):
    t0 = 1_800_000_000.0
    ev = [{'type': 'create', 'path': 'n.md', 'k': 'f', 'size': 1, 't': t0, 'mt': t0, 'base': True},
          {'type': 'modify', 'path': 'n.md', 'k': 'f', 'size': 2, 't': t0 + 10, 'mt': t0 + 10, 'bn': 1},
          {'type': 'open', 'path': 'n.md', 't': t0 + 14},                 # 4 s after the save: the save echoed back
          {'type': 'open', 'path': 'n.md', 't': t0 + 600}]                # a real open
    master = sw.Mem()
    for e in ev:
        master.apply(e, sw.CFG())
    assert master.nodes['n.md']['op'] == 1
    m = A.TensorMemory().load(ev)
    assert m.echoes_dropped == 1 and m.X[m.idx['n.md'], A.FEATS.index('opens')] == 1


def test_rename_and_delete_keep_algos_in_step(home):
    t0 = 1_800_000_000.0
    ev = events(t0) + [{'type': 'rename', 'path': 'z.md', 'from': 'a.md', 't': t0 + 4 * DAY, 'mt': t0 + 4 * DAY},
                       {'type': 'delete', 'path': 'c.md', 't': t0 + 4 * DAY}]
    master = sw.Mem()
    for e in ev:
        master.apply(e, sw.CFG())
    m = A.TensorMemory().load(ev)
    assert 'z.md' in m.idx and 'a.md' not in m.idx
    assert math.isclose(m.X[m.idx['z.md'], 0], sw.heat_now(master.nodes['z.md'], m.now, sw.CFG()), rel_tol=1e-9)
    assert m.X[m.idx['c.md'], 0] == 0 and m.A[m.idx['c.md']].sum() == 0


def test_an_open_you_do_yourself_is_never_an_echo(home):
    t0 = 1_800_000_000.0
    m = sw.Mem()
    for e in [{'type': 'create', 'path': 'n.md', 'k': 'f', 'size': 1, 't': t0, 'mt': t0},
              {'type': 'open', 'path': 'n.md', 't': t0 + 2},                  # seen by the OS 2 s after the save: echo
              {'type': 'open', 'path': 'n.md', 't': t0 + 3, 'x': 1}]:         # you pressed Open: counts
        m.apply(e, sw.CFG())
    assert m.nodes['n.md']['op'] == 1
