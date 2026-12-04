"""Symbiote algorithm layer (A-track, no LLM).

Reads the event log (events.jsonl lines: {type, t, path, ...}) and the folded Mem, and builds a
multi-dimensional BEHAVIOUR memory with numpy. "Proximity" here means closeness in how you USE
files (when, how often, with what), not closeness in meaning. Everything is deterministic and
replayable from the log. Four layers, each usable alone:

  1. TensorMemory   files x features matrix, plus a time-of-day / weekday cube, all vectorised
  2. Algorithms     decay, spreading activation, behaviour-proximity, clustering, next-file chain,
                    change detection
  3. HabitFacts     plain facts for the weekly block (H1/H2): the only thing the LLM ever words
  4. OnlineModel    tiny numpy logistic model: P(file is opened in the next N hours); learns from
                    the algorithms' outputs as features, so ML sits ON TOP of the algorithms

No dependency except numpy.
"""
import math, json, datetime
import numpy as np

DAY = 86400.0
# feature columns of the memory matrix (order is the contract)
FEATS = ['heat', 'edits', 'opens', 'searches', 'age_days', 'idle_days', 'size_log', 'co_degree']


# ───────────────────────── 1. tensor memory ─────────────────────────
class TensorMemory:
    """Rebuilt from events. paths -> row index. Axes:
       X   [N, F]      scalar features (FEATS)
       TOD [N, 24]     opens+edits by hour of day, decayed
       DOW [N, 7]      opens+edits by weekday, decayed
       A   [N, N]      symmetric co-use strength (co-edit, co-open sequence)
       T   [N, N]      open-transition counts (row = from, col = to) for next-file prediction
    """

    def __init__(self, tau_days=14.0, link_tau_days=30.0):
        self.tau, self.link_tau = tau_days, link_tau_days
        self.idx, self.paths = {}, []
        self._cap = 64
        self._alloc(self._cap)
        self.now = 0.0
        self.last_open = None
        self.events = []          # (t, path_idx, kind) for habit facts, kept compact
        self.last_edit_t = {}     # path -> time of last modify (to spot a save echoed as an 'open')
        self.save_echo_s = 8.0    # an 'open' this soon after a save of the same file is the save, not a new open
        self.echoes_dropped = 0

    # growth ---------------------------------------------------
    def _alloc(self, n):
        self.X = np.zeros((n, len(FEATS)))
        self.TOD, self.DOW = np.zeros((n, 24)), np.zeros((n, 7))
        self.A, self.T = np.zeros((n, n)), np.zeros((n, n))
        self.ht = np.zeros(n)     # time heat last updated
        self.born = np.zeros(n)
        self.last_use = np.zeros(n)

    def _grow(self):
        n = self._cap * 2
        old = (self.X, self.TOD, self.DOW, self.A, self.T, self.ht, self.born, self.last_use)
        self._alloc(n)
        k = self._cap
        self.X[:k], self.TOD[:k], self.DOW[:k] = old[0], old[1], old[2]
        self.A[:k, :k], self.T[:k, :k] = old[3], old[4]
        self.ht[:k], self.born[:k], self.last_use[:k] = old[5], old[6], old[7]
        self._cap = n

    def row(self, path, t=0.0, size=0):
        i = self.idx.get(path)
        if i is None:
            if len(self.paths) >= self._cap:
                self._grow()
            i = self.idx[path] = len(self.paths)
            self.paths.append(path)
            self.born[i] = self.ht[i] = self.last_use[i] = t
            self.X[i, FEATS.index('size_log')] = math.log1p(max(0, size))
        return i

    # one event -------------------------------------------------
    def apply(self, ev, open_heat=0.6, edit_heat=1.0, search_heat=(0.5, 0.3, 0.2), search_other=0.05):
        ty, t = ev.get('type'), float(ev.get('t', 0) or 0)
        self.now = max(self.now, t)
        p = ev.get('path')
        if ty == 'open' and p is not None and 0 <= t - self.last_edit_t.get(p, -1e18) <= self.save_echo_s:
            self.echoes_dropped += 1
            return
        if ty in ('create', 'modify') and p is not None:
            self.last_edit_t[p] = t
        if ty in ('create', 'modify', 'open') and p is not None:
            i = self.row(p, t, ev.get('size', 0))
            self._decay_row(i, t)
            kind = 'open' if ty == 'open' else 'edit'
            self.X[i, FEATS.index('opens' if kind == 'open' else 'edits')] += 1
            self.X[i, 0] += open_heat if kind == 'open' else edit_heat * min(1.2, 2 / max(1, ev.get('bn', 1)) ** 0.9)
            dt = datetime.datetime.fromtimestamp(t)
            self.TOD[i, dt.hour] += 1
            self.DOW[i, dt.weekday()] += 1
            self.last_use[i] = t
            self.events.append((t, i, kind))
            if kind == 'open':
                if self.last_open is not None and self.last_open != i:
                    self.T[self.last_open, i] += 1
                    self._link(self.last_open, i, 0.3, t)
                self.last_open = i
        elif ty == 'co':
            ids = [self.row(q, t) for q in ev.get('paths', []) if q in self.idx]
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    self._link(ids[a], ids[b], 0.4, t)
        elif ty == 'search':
            for k, q in enumerate(ev.get('results', [])):
                if q in self.idx:
                    i = self.idx[q]
                    self._decay_row(i, t)
                    self.X[i, FEATS.index('searches')] += 1
                    self.X[i, 0] += search_heat[k] if k < len(search_heat) else search_other
        elif ty == 'delete' and p in self.idx:
            i = self.idx[p]
            self.X[i], self.TOD[i], self.DOW[i] = 0, 0, 0
            self.A[i, :] = self.A[:, i] = 0
            self.T[i, :] = self.T[:, i] = 0

    def _decay_row(self, i, t):
        self.X[i, 0] *= math.exp(-max(0.0, t - self.ht[i]) / (self.tau * DAY))
        self.ht[i] = max(t, self.ht[i])

    def _link(self, a, b, x, t):
        w = self.A[a, b] * math.exp(-max(0.0, t - self._lt(a, b)) / (self.link_tau * DAY))
        w = w + x * (1 - w)      # same Hebbian rule as Mem.hebb
        self.A[a, b] = self.A[b, a] = w
        self._lts[(min(a, b), max(a, b))] = t

    @property
    def _lts(self):
        if not hasattr(self, '_lt_d'):
            self._lt_d = {}
        return self._lt_d

    def _lt(self, a, b):
        return self._lts.get((min(a, b), max(a, b)), self.now)

    def load(self, events, **kw):
        for ev in events:
            self.apply(ev, **kw)
        return self.refresh()

    # derived columns, vectorised ----------------------------------
    def refresh(self, t=None):
        t = self.now if t is None else t
        n = len(self.paths)
        X = self.X[:n]
        X[:, 0] *= np.exp(-np.maximum(0.0, t - self.ht[:n]) / (self.tau * DAY))
        self.ht[:n] = t
        X[:, FEATS.index('age_days')] = (t - self.born[:n]) / DAY
        X[:, FEATS.index('idle_days')] = (t - self.last_use[:n]) / DAY
        X[:, FEATS.index('co_degree')] = (self.A[:n, :n] > 0.05).sum(1)
        return self

    @property
    def n(self):
        return len(self.paths)

    def view(self):
        return self.X[:self.n]


# ───────────────────────── 2. algorithms that react to the multi-dim memory ─────────────────────────
def score(heat, k=3.0):
    return 1 - np.exp(-np.asarray(heat) / k)


def spread(mem, seeds, steps=2, decay=0.5, top=10):
    """Spreading activation over A. seeds: {path: strength}. Returns top related paths.
    Pure linear algebra: a = decay * A @ a, repeated; no meaning, only co-use."""
    n = mem.n
    a = np.zeros(n)
    for p, s in seeds.items():
        if p in mem.idx:
            a[mem.idx[p]] = s
    A = mem.A[:n, :n]
    tot, cur = a.copy(), a
    for _ in range(steps):
        cur = decay * (A @ cur)
        tot += cur
    tot[[mem.idx[p] for p in seeds if p in mem.idx]] = 0
    order = np.argsort(-tot)[:top]
    return [(mem.paths[i], float(tot[i])) for i in order if tot[i] > 0]


def behaviour_vectors(mem):
    """Each file's habit fingerprint: [time-of-day(24) | weekday(7) | scalar features], each block
    L2-normalised so no block dominates. Two files are 'near' if you use them the same way/times."""
    n = mem.n
    def nrm(M):
        d = np.linalg.norm(M, axis=1, keepdims=True)
        return np.divide(M, d, out=np.zeros_like(M), where=d > 0)
    X = mem.view()
    cols = [FEATS.index(c) for c in ('heat', 'edits', 'opens', 'idle_days', 'co_degree')]
    S = np.log1p(np.abs(X[:, cols]))
    S = (S - S.mean(0)) / (S.std(0) + 1e-9)
    return np.hstack([nrm(mem.TOD[:n]), nrm(mem.DOW[:n]), nrm(S)])


def nearest(mem, path, k=5):
    """Proximity in behaviour space (cosine). 'Files you treat like this one.'"""
    V = behaviour_vectors(mem)
    i = mem.idx[path]
    V = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
    sims = V @ V[i]
    sims[i] = -1
    order = np.argsort(-sims)[:k]
    return [(mem.paths[j], float(sims[j])) for j in order]


def kmeans(V, k=4, iters=25, seed=0):
    """Plain numpy k-means++ for habit clusters (e.g. 'morning study', 'late-night coding')."""
    rng = np.random.default_rng(seed)
    n = len(V)
    if n == 0:
        return np.zeros(0, int), np.zeros((0, V.shape[1] if V.ndim > 1 else 0))
    k = min(k, n)
    C = [V[rng.integers(n)]]
    for _ in range(1, k):
        d = np.min(((V[:, None, :] - np.array(C)[None]) ** 2).sum(2), axis=1)
        C.append(V[rng.choice(n, p=d / d.sum())] if d.sum() > 0 else V[rng.integers(n)])
    C = np.array(C)
    lab = np.zeros(n, int)
    for _ in range(iters):
        lab = ((V[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            if (lab == j).any():
                C[j] = V[lab == j].mean(0)
    return lab, C


def habit_clusters(mem, k=4):
    lab, C = kmeans(behaviour_vectors(mem), k)
    out = {}
    for j in range(len(C)):
        members = [mem.paths[i] for i in np.where(lab == j)[0]]
        if members:
            tod = mem.TOD[np.where(lab == j)[0]].sum(0)
            out[j] = {'size': len(members), 'peak_hour': int(tod.argmax()) if tod.sum() else None, 'sample': members[:3]}
    return out


def next_files(mem, current, top=5):
    """First-order Markov chain on open transitions, with add-one smoothing toward heat."""
    if current not in mem.idx:
        return []
    n = mem.n
    row = mem.T[mem.idx[current], :n].copy()
    prior = score(mem.view()[:, 0])
    p = row + 0.1 * prior
    p[mem.idx[current]] = 0
    if p.sum() == 0:
        return []
    p /= p.sum()
    order = np.argsort(-p)[:top]
    return [(mem.paths[i], float(p[i])) for i in order if p[i] > 0]


def changed_pattern(daily, z=2.0, window=14):
    """Change detection on a daily series (minutes studied, opens...). Flags days beyond z sigma of the
    trailing window. Returns indices. Facts only: 'day 12 was 2.3 sigma above your last 14 days'."""
    s = np.asarray(daily, float)
    out = []
    for i in range(window, len(s)):
        w = s[i - window:i]
        sd = max(w.std(), 0.15 * abs(w.mean()) + 1.0)   # floor: a tiny wobble is not a change
        if abs(s[i] - w.mean()) / sd >= z:
            out.append((i, float((s[i] - w.mean()) / sd)))
    return out


# ───────────────────────── 3. habit facts (H1/H2) ─────────────────────────
def sessions(times, gap_min=30):
    """Group sorted timestamps into sessions separated by > gap_min minutes."""
    ts = np.sort(np.asarray(times, float))
    if len(ts) == 0:
        return []
    cut = np.where(np.diff(ts) > gap_min * 60)[0]
    starts = np.r_[0, cut + 1]
    ends = np.r_[cut, len(ts) - 1]
    return [(ts[a], ts[b]) for a, b in zip(starts, ends)]


def suggest_gap(times, lo_min=5, hi_min=120):
    """Pick the session gap from YOUR data instead of guessing. Gaps between events are two crowds:
    short ones (inside a session) and long ones (between sessions). Look for the biggest jump in the
    sorted log-gaps between lo_min and hi_min. Returns minutes, or 30 if there is too little data."""
    ts = np.sort(np.asarray(times, float))
    g = np.diff(ts) / 60.0
    g = g[(g >= 1 / 6) & (g <= 24 * 60)]
    if len(g) < 30:
        return 30
    lg = np.sort(np.log(g))
    jumps = np.diff(lg)
    ok = (np.exp(lg[:-1]) >= lo_min) & (np.exp(lg[1:]) <= hi_min * 4)
    if not ok.any():
        return 30
    k = np.argmax(np.where(ok, jumps, -1))
    return int(min(hi_min, max(lo_min, round(math.sqrt(math.exp(lg[k]) * math.exp(lg[k + 1]))))))


def gap_sensitivity(times, gaps=(10, 20, 30, 45, 60, 90)):
    """How much does the answer depend on the gap? If session count barely moves, the choice is safe."""
    out = {}
    for g in gaps:
        ss = sessions(times, g)
        out[g] = {'sessions': len(ss), 'avg_min': round(float(np.mean([(b - a) / 60 for a, b in ss])), 1) if ss else 0}
    return out


def session_minutes(ss, tail_min=5):
    """Length of each session = first to last activity + a short tail (we never see the file CLOSE, so the
    last event is a floor, not the end). tail_min is the stated allowance; the facts say so."""
    return [(b - a) / 60 + tail_min for a, b in ss]


def habit_facts(mem, week_end=None, cold_days=10, study_prefixes=None, gap_min=None, tail_min=5):
    """One fixed, small, deterministic dict of plain facts. Every number the LLM may later write
    must be found in this dict (ASK-2 check). study_prefixes: only count files under these folders."""
    end = mem.now if week_end is None else week_end
    start = end - 7 * DAY
    ev = [(t, i, k) for (t, i, k) in mem.events
          if start <= t <= end and (not study_prefixes or mem.paths[i].startswith(tuple(study_prefixes)))]
    times = [t for t, _, _ in ev]
    days = sorted({datetime.date.fromtimestamp(t) for t in times})
    gap = gap_min or suggest_gap([t for t, _, _ in mem.events])
    ss = sessions(times, gap)
    mins = session_minutes(ss, tail_min)
    hours = np.zeros(24)
    for t in times:
        hours[datetime.datetime.fromtimestamp(t).hour] += 1
    X = mem.view()
    idle = X[:, FEATS.index('idle_days')]
    heat = X[:, 0]
    cold = [(mem.paths[i], round(float(idle[i]), 1)) for i in np.argsort(-idle)
            if idle[i] >= cold_days and X[i, FEATS.index('opens')] + X[i, FEATS.index('edits')] >= 2][:5]
    together = []
    A = mem.A[:mem.n, :mem.n]
    if mem.n:
        iu = np.triu_indices(mem.n, 1)
        w = A[iu]
        for k in np.argsort(-w)[:3]:
            if w[k] > 0.1:
                together.append((mem.paths[iu[0][k]], mem.paths[iu[1][k]], round(float(w[k]), 2)))
    return {
        'week_end': datetime.date.fromtimestamp(end).isoformat(),
        'active_days': len(days),
        'events': len(ev),
        'sessions': len(ss),
        'session_gap_min': gap,
        'session_tail_min': tail_min,
        'avg_session_min': round(float(np.mean(mins)), 1) if mins else 0,
        'longest_session_min': round(float(max(mins or [0])), 1),
        'echoed_saves_ignored': mem.echoes_dropped,
        'peak_hour': int(hours.argmax()) if hours.sum() else None,
        'hottest': [(mem.paths[i], round(float(heat[i]), 2)) for i in np.argsort(-heat)[:5] if heat[i] > 0],
        'went_cold': cold,
        'used_together': together,
    }


# ───────────────────────── 4. online ML on top of the algorithms ─────────────────────────
class OnlineModel:
    """Logistic regression trained by SGD, one example at a time. Predicts 'will this file be touched in the
    next `horizon_h` hours'. Inputs are the algorithms' outputs (heat, idle, hour-fit, chain probability,
    neighbour heat), so the ML refines the algorithms instead of replacing them. Starts at the plain
    heat-score rule, so with no training it is exactly the old behaviour."""
    NAMES = ['bias', 'score', 'idle_log', 'hour_fit', 'chain_p', 'neighbour_heat', 'recency_edits']

    def __init__(self, lr=0.05, l2=1e-3):
        self.w = np.array([-1.5, 3.0, -0.3, 1.0, 1.0, 0.5, 0.2])   # sensible prior = heat rule
        self.lr, self.l2 = lr, l2
        self.seen = 0

    def features(self, mem, current=None, hour=None, cache=None):
        n = mem.n
        X = mem.view()
        hour = datetime.datetime.fromtimestamp(mem.now).hour if hour is None else hour
        tod = mem.TOD[:n]
        tod_n = tod / (tod.sum(1, keepdims=True) + 1e-9)
        hour_fit = tod_n[:, hour] * 24 / 1.0
        chain = np.zeros(n)
        if current in mem.idx:
            row = mem.T[mem.idx[current], :n]
            chain = row / (row.sum() + 1e-9)
        A = mem.A[:n, :n]
        neigh = A @ score(X[:, 0]) / (A.sum(1) + 1e-9)
        F = np.stack([np.ones(n), score(X[:, 0]), np.log1p(X[:, FEATS.index('idle_days')]),
                      np.minimum(hour_fit, 3), chain, neigh,
                      np.log1p(X[:, FEATS.index('edits')])], axis=1)
        return F

    @staticmethod
    def _sig(z):
        return 1 / (1 + np.exp(-np.clip(z, -30, 30)))

    def predict(self, F):
        return self._sig(F @ self.w)

    def update(self, F, y):
        """F: [m, d] features, y: [m] 0/1 outcomes (was it touched within horizon)."""
        p = self.predict(F)
        g = F.T @ (p - y) / max(1, len(y)) + self.l2 * self.w
        self.w -= self.lr * g
        self.seen += len(y)
        return float(-np.mean(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9)))

    def explain(self, F_row):
        """Why this score: contribution of each feature (weight x value). Keeps ML auditable."""
        return {k: round(float(w * v), 3) for k, w, v in zip(self.NAMES, self.w, F_row)}

    def save(self):
        return json.dumps({'w': self.w.tolist(), 'seen': self.seen})

    @classmethod
    def load(cls, s):
        o = cls()
        d = json.loads(s)
        o.w, o.seen = np.array(d['w']), d['seen']
        return o


class OnlineMLP(OnlineModel):
    """The 'decision box': a small neural net (inputs -> 8 hidden tanh units -> 1 probability), plain numpy,
    trained one batch at a time. Same inputs and same predict/update/save as OnlineModel, so it drops in.
    A skip connection keeps the heat-rule behaviour at the start: with no training it equals OnlineModel,
    and the hidden layer only adds what the data teaches it. explain() reports the straight-through part
    and the hidden part separately, so it stays auditable."""

    def __init__(self, hidden=8, lr=0.03, l2=1e-3, seed=0):
        super().__init__(lr, l2)
        r = np.random.default_rng(seed)
        d = len(self.NAMES)
        self.W1 = r.normal(0, 0.3, (d, hidden))
        self.b1 = np.zeros(hidden)
        self.w2 = np.zeros(hidden)          # hidden layer contributes nothing until it learns something

    def _forward(self, F):
        H = np.tanh(F @ self.W1 + self.b1)
        return H, F @ self.w + H @ self.w2

    def predict(self, F):
        return self._sig(self._forward(F)[1])

    def update(self, F, y):
        H, z = self._forward(F)
        p = self._sig(z)
        e = (p - y) / max(1, len(y))
        self.w -= self.lr * (F.T @ e + self.l2 * self.w)
        gH = np.outer(e, self.w2) * (1 - H ** 2)
        self.w2 -= self.lr * (H.T @ e + self.l2 * self.w2)
        self.W1 -= self.lr * (F.T @ gH + self.l2 * self.W1)
        self.b1 -= self.lr * gH.sum(0)
        self.seen += len(y)
        return float(-np.mean(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9)))

    def explain(self, F_row):
        H = np.tanh(F_row @ self.W1 + self.b1)
        d = super().explain(F_row)
        d['hidden_layer'] = round(float(H @ self.w2), 3)
        return d

    def save(self):
        return json.dumps({'w': self.w.tolist(), 'W1': self.W1.tolist(), 'b1': self.b1.tolist(),
                           'w2': self.w2.tolist(), 'seen': self.seen})

    @classmethod
    def load(cls, s):
        d = json.loads(s)
        o = cls(hidden=len(d['b1']))
        o.w, o.W1, o.b1, o.w2, o.seen = (np.array(d['w']), np.array(d['W1']), np.array(d['b1']),
                                         np.array(d['w2']), d['seen'])
        return o


def backtest(mem_events, horizon_h=24, step_h=12, epochs=3, models=None):
    """Walk through history: at each step build features from the past only, label with the next
    horizon_h, train online. Reports hit rate of 'top 5 predicted' vs the plain heat rule. This is
    how we KNOW whether the ML layer beats the algorithms on your data (no guessing)."""
    evs = sorted(mem_events, key=lambda e: e.get('t', 0))
    if not evs:
        return None
    t0, t1 = evs[0]['t'], evs[-1]['t']
    models = models or {'logistic': OnlineModel(), 'mlp': OnlineMLP()}
    hits, base_hits, trials = {k: 0 for k in models}, 0, 0
    steps = np.arange(t0 + 3 * DAY, t1 - horizon_h * 3600, step_h * 3600)
    for ep in range(epochs):
        for ts in steps:
            past = [e for e in evs if e['t'] <= ts]
            fut = {e['path'] for e in evs if ts < e['t'] <= ts + horizon_h * 3600 and e['type'] in ('open', 'modify')}
            m = TensorMemory().load(past)
            if m.n == 0:
                continue
            F = next(iter(models.values())).features(m, hour=datetime.datetime.fromtimestamp(ts).hour)
            y = np.array([1.0 if p in fut else 0.0 for p in m.paths])
            if ep == epochs - 1 and fut:
                k = min(5, m.n)
                base_hits += int(y[np.argsort(-F[:, 1])[:k]].sum())
                for name, mdl in models.items():
                    hits[name] += int(y[np.argsort(-mdl.predict(F))[:k]].sum())
                trials += k
            for mdl in models.values():
                mdl.update(F, y)
    return {'trials_top5': trials, 'heat_rule_hits': base_hits, 'model_hits': hits, 'models': models}


# ───────────────────────── 5. the ranking: "files most likely to be touched next" ─────────────────────────
def rank_next(mem, current=None, model=None, top=8):
    """Sort files by the chance you touch them in the next ~24 h.
    model=None  -> plain heat score (the old behaviour, ML off).
    model=...   -> the trained net's probability. Returns [(path, prob, why)], why = per-feature contributions."""
    if mem.n == 0:
        return []
    probe = model or OnlineModel()
    F = probe.features(mem, current=current)
    p = model.predict(F) if model else F[:, 1]
    return [(mem.paths[i], round(float(p[i]), 3), (model.explain(F[i]) if model else {'heat_score': round(float(F[i, 1]), 3)}))
            for i in np.argsort(-p)[:top]]


def load_events(path, skip_sensitive=True):
    """Read a Symbiote events.jsonl. Sensitive-named files are dropped here too (belt and braces)."""
    evs = []
    try:
        import symbiote_watch as W
    except Exception:
        W = None
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            p = e.get('path') or ''
            if skip_sensitive and W and p and W.is_sensitive(p.rsplit('/', 1)[-1]):
                continue
            evs.append(e)
    return sorted(evs, key=lambda e: e.get('t', 0))


def main(argv):
    """python symbiote_algos.py predict <events.jsonl> [--ml] [--model qwen-free net file]"""
    if len(argv) < 3 or argv[1] != 'predict':
        print(main.__doc__)
        return 1
    evs = load_events(argv[2])
    mem = TensorMemory().load(evs)
    if not mem.n:
        print('No file events yet: nothing to rank.')
        return 0
    use_ml = '--ml' in argv
    model, note = None, 'ML off: ranked by heat score alone.'
    if use_ml:
        span_days = (mem.now - evs[0]['t']) / DAY
        if span_days < 14:
            note = f'ML on, but only {span_days:.0f} days of history (need ~14): ranked by heat score alone.'
        else:
            bt = backtest(evs, epochs=3, models={'mlp': OnlineMLP()})
            model, hits, rule = bt['models']['mlp'], bt['model_hits']['mlp'], bt['heat_rule_hits']
            if hits > rule:
                note = f'ML on: net got {hits} of {bt["trials_top5"]} top-5 right in backtest vs {rule} for the heat rule.'
            else:
                model, note = None, f'ML on, but backtest says it is no better ({hits} vs {rule}): ranked by heat score alone.'
    print(note)
    cur = mem.paths[mem.events[-1][1]] if mem.events else None
    for p, pr, why in rank_next(mem, current=cur, model=model):
        print(f'{pr:5.2f}  {p}   {why}')
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main(sys.argv))
