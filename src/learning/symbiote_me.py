"""symbiote_me: the part of Symbiote that LEARNS YOU.

It reads your events.jsonl (via symbiote_algos.TensorMemory) and trains small neural nets, in plain numpy,
on your own history only. Nothing leaves your machine, no language model is involved.

  Net          a tiny neural network (the engine all parts below use)
  Me.fit()     learns a short "fingerprint" for every file from how you use it (autoencoder)
  Me.groups()  habit groups found from the fingerprints, described with plain facts
  Me.label()   you tag a few files (study / work / other); the net labels the rest, or says "unsure"
  Me.unusual_days()   days that do not look like your normal days (reconstruction error)
  Me.routines()       what usually follows what, at group level (sequence net)
  Chooser      picks which file to spend slow model time on, learns from whether you open it after

Run:  python symbiote_me.py <events.jsonl>
"""
import math, json, datetime
import numpy as np
import symbiote_algos as A

DAY = 86400.0


# ───────────────────────── the engine ─────────────────────────
class Net:
    """Fully connected net, tanh hidden layers, momentum SGD, backprop written out by hand.
    out = 'linear' (rebuild numbers), 'softmax' (pick a label), 'sigmoid' (yes/no probability)."""

    def __init__(self, sizes, out='linear', seed=0, l2=1e-4):
        r = np.random.default_rng(seed)
        self.sizes, self.out, self.l2 = list(sizes), out, l2
        self.W = [r.normal(0, math.sqrt(1 / sizes[i]), (sizes[i], sizes[i + 1])) for i in range(len(sizes) - 1)]
        self.b = [np.zeros(s) for s in sizes[1:]]
        self.vW = [np.zeros_like(w) for w in self.W]
        self.vb = [np.zeros_like(b) for b in self.b]

    def forward(self, X):
        acts = [X]
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = acts[-1] @ W + b
            if i < len(self.W) - 1:
                z = np.tanh(z)
            elif self.out == 'softmax':
                z = np.exp(z - z.max(1, keepdims=True))
                z = z / z.sum(1, keepdims=True)
            elif self.out == 'sigmoid':
                z = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
            acts.append(z)
        return acts

    def predict(self, X):
        return self.forward(X)[-1]

    def step(self, X, Y, lr=0.05, mom=0.9):
        acts = self.forward(X)
        n = max(1, len(X))
        d = (acts[-1] - Y) / n        # same form for MSE+linear, CE+softmax, BCE+sigmoid
        for i in range(len(self.W) - 1, -1, -1):
            gW = acts[i].T @ d + self.l2 * self.W[i]
            gb = d.sum(0)
            if i > 0:
                d = (d @ self.W[i].T) * (1 - acts[i] ** 2)
            self.vW[i] = mom * self.vW[i] - lr * gW
            self.vb[i] = mom * self.vb[i] - lr * gb
            self.W[i] += self.vW[i]
            self.b[i] += self.vb[i]
        p = acts[-1]
        if self.out == 'linear':
            return float(((p - Y) ** 2).mean())
        return float(-(Y * np.log(p + 1e-9)).sum(1).mean()) if self.out == 'softmax' else \
            float(-(Y * np.log(p + 1e-9) + (1 - Y) * np.log(1 - p + 1e-9)).mean())

    def fit(self, X, Y, epochs=400, lr=0.05):
        loss = None
        for _ in range(epochs):
            loss = self.step(X, Y, lr)
        return loss


class Scaler:
    def fit(self, X):
        self.m, self.s = X.mean(0), np.maximum(X.std(0), 1e-6)
        return self

    def __call__(self, X):
        return (X - self.m) / self.s


def autoencoder(d, k=4, hidden=16, seed=0):
    return Net([d, hidden, k, hidden, d], 'linear', seed)


def encode(net, X):
    return net.forward(X)[2]      # activations after the narrow middle layer = the fingerprint


def recon_error(net, X):
    return ((net.predict(X) - X) ** 2).mean(1)


# ───────────────────────── learning you ─────────────────────────
DAY_DIMS = [f'hour_{h}' for h in range(24)] + ['events', 'files', 'sessions']


class Me:
    MIN_FILES, MIN_DAYS = 6, 14

    def __init__(self, mem, k=4, groups=4, seed=0):
        self.mem, self.k, self.ng, self.seed = mem, k, groups, seed
        self.fitted = False

    # 1. fingerprints --------------------------------------------------------------
    def fit(self, epochs=400):
        mem = self.mem
        if mem.n < self.MIN_FILES:
            return self
        V = A.behaviour_vectors(mem)
        self.sc = Scaler().fit(V)
        X = self.sc(V)
        self.ae = autoencoder(X.shape[1], self.k, seed=self.seed)
        self.loss = self.ae.fit(X, X, epochs)
        self.Z = encode(self.ae, X)
        self.err = recon_error(self.ae, X)
        lab, _ = A.kmeans(self.Z, self.ng, seed=self.seed)
        self.lab = lab
        self.fitted = True
        return self

    def near(self, path, k=5):
        """Files with the most similar learned fingerprint."""
        if not self.fitted:
            return []
        i = self.mem.idx[path]
        d = ((self.Z - self.Z[i]) ** 2).sum(1)
        d[i] = np.inf
        return [(self.mem.paths[j], round(float(d[j]), 3)) for j in np.argsort(d)[:k]]

    # 2. habit groups ---------------------------------------------------------------
    def groups(self):
        """Each learned group, described only with facts: size, peak hour, main folder, usual heat."""
        if not self.fitted:
            return {}
        mem, out = self.mem, {}
        heat = A.score(mem.view()[:, 0])
        for g in sorted(set(self.lab.tolist())):
            ix = np.where(self.lab == g)[0]
            tod = mem.TOD[ix].sum(0)
            tops = {}
            for i in ix:
                top = mem.paths[i].split('/')[0]
                tops[top] = tops.get(top, 0) + 1
            out[int(g)] = {'files': len(ix), 'peak_hour': int(tod.argmax()) if tod.sum() else None,
                           'main_folder': max(tops, key=tops.get), 'avg_heat': round(float(heat[ix].mean()), 2),
                           'examples': [mem.paths[i] for i in ix[:3]]}
        return out

    # 3. you tag a few, it labels the rest --------------------------------------------
    def label(self, tagged, min_conf=0.6):
        """tagged: {path: 'study'|'work'|'other'|...}. Trains a small softmax net on the fingerprints.
        Returns {path: (label, confidence)} for every file; below min_conf the label is 'unsure'."""
        if not self.fitted:
            return {}
        names = sorted(set(tagged.values()))
        rows = [(self.mem.idx[p], names.index(l)) for p, l in tagged.items() if p in self.mem.idx]
        if len(names) < 2 or len(rows) < 3:
            return {}
        ix = np.array([r[0] for r in rows])
        Y = np.eye(len(names))[[r[1] for r in rows]]
        clf = Net([self.k, 8, len(names)], 'softmax', self.seed)
        clf.fit(self.Z[ix], Y, 500, 0.1)
        P = clf.predict(self.Z)
        res = {}
        for i, p in enumerate(self.mem.paths):
            j = int(P[i].argmax())
            res[p] = (names[j] if P[i, j] >= min_conf else 'unsure', round(float(P[i, j]), 2))
        return res

    # 4. unusual days -------------------------------------------------------------------
    def day_matrix(self):
        by = {}
        for t, i, _ in self.mem.events:
            by.setdefault(datetime.date.fromtimestamp(t), []).append((t, i))
        days = sorted(by)
        rows = []
        for d in days:
            ev = by[d]
            h = np.zeros(24)
            for t, _ in ev:
                h[datetime.datetime.fromtimestamp(t).hour] += 1
            ss = A.sessions([t for t, _ in ev], 30)
            rows.append(np.r_[h / max(1, h.sum()), math.log1p(len(ev)), math.log1p(len({i for _, i in ev})), math.log1p(len(ss))])
        return days, np.array(rows)

    def unusual_days(self, mads=4.0, epochs=300, top=5, live=None):
        """Days the net cannot rebuild well compared with your own other days. Needs ~14 days.
        Returns [(date, score, what_differed)] where what_differed names the 2 most off dimensions."""
        if live is not None:                    # DC4: days from the live time table (symbiote_timetable.day_matrix), not file events
            days, M, dims = live
        else:
            (days, M), dims = self.day_matrix(), DAY_DIMS
        if len(days) < self.MIN_DAYS:
            return {'enough_data': False, 'days_seen': len(days), 'need': self.MIN_DAYS}
        X = Scaler().fit(M)(M)
        # With only a few weeks, a net can memorise every day, including the odd one. So each day is scored by a
        # net that was trained WITHOUT it (5-fold): a day it has never seen is rebuilt badly only if it is unusual.
        err, recon = np.zeros(len(X)), np.zeros_like(X)
        folds = np.arange(len(X)) % 5
        for f in range(5):
            tr, te = folds != f, folds == f
            ae = autoencoder(X.shape[1], 2, 6, self.seed)
            ae.l2 = 1e-2
            ae.fit(X[tr], X[tr], epochs)
            recon[te] = ae.predict(X[te])
            err[te] = recon_error(ae, X[te])
        med = np.median(err)
        mad = max(1.4826 * np.median(np.abs(err - med)), 1e-6)
        out = []
        for i in np.where((err - med) / mad >= mads)[0]:
            dev = np.abs(recon[i] - X[i])
            what = [dims[j] for j in np.argsort(-dev)[:2]]
            out.append((days[i].isoformat(), round(float((err[i] - med) / mad), 1), what))
        out.sort(key=lambda r: -r[1])
        return {'enough_data': True, 'days_seen': len(days), 'unusual': out[:top]}

    # 5. routines ---------------------------------------------------------------------------
    def routines(self, window=3, epochs=500):
        """Sequence net: from the groups of your last `window` opens, predict the group of the next one.
        Returns accuracy on your own history and a predictor for 'what group comes next'."""
        if not self.fitted:
            return None
        seq = [int(self.lab[i]) for t, i, kind in self.mem.events if kind == 'open']
        g = self.ng
        if len(seq) < window + 20:
            return {'enough_data': False, 'opens_seen': len(seq), 'need': window + 20}
        X = np.array([np.concatenate([np.eye(g)[s] for s in seq[i:i + window]]) for i in range(len(seq) - window)])
        Y = np.eye(g)[seq[window:]]
        cut = int(len(X) * 0.8)
        net = Net([g * window, 10, g], 'softmax', self.seed)
        net.fit(X[:cut], Y[:cut], epochs, 0.1)
        acc = float((net.predict(X[cut:]).argmax(1) == Y[cut:].argmax(1)).mean()) if cut < len(X) else None
        base = float(np.bincount(seq[window:], minlength=g).max() / len(seq[window:]))
        return {'enough_data': True, 'held_out_accuracy': None if acc is None else round(acc, 2),
                'just_guess_most_common': round(base, 2), 'net': net, 'window': window}

    def next_group(self, routines, last_groups):
        net, w = routines['net'], routines['window']
        x = np.concatenate([np.eye(self.ng)[s] for s in last_groups[-w:]])[None]
        p = net.predict(x)[0]
        return {int(j): round(float(p[j]), 2) for j in np.argsort(-p)}

    # 6. one plain readout --------------------------------------------------------------------
    def profile(self):
        if not self.fitted:
            return {'enough_data': False, 'files_seen': self.mem.n, 'need': self.MIN_FILES}
        r = self.routines()
        return {'enough_data': True, 'groups': self.groups(), 'unusual_days': self.unusual_days(),
                'routines': {k: v for k, v in (r or {}).items() if k != 'net'}}


# ───────────────────────── choosing where to spend slow model time ─────────────────────────
class Chooser:
    """Picks the file to summarise next. Learns from outcomes: if you open a file within `reward_h`
    hours of it being chosen, that choice was good. Starts from the existing ranking; explores a little
    (epsilon) so it can find out when it was wrong."""

    def __init__(self, eps=0.1, reward_h=48, seed=0):
        self.net = Net([len(A.OnlineModel.NAMES) + 1, 6, 1], 'sigmoid', seed)
        self.eps, self.reward_h = eps, reward_h
        self.rng = np.random.default_rng(seed)
        self.pending = {}        # path -> (time chosen, feature row)
        self.X, self.Y = [], []

    def _feats(self, mem, me=None):
        F = A.OnlineModel().features(mem)
        err = np.zeros(mem.n)
        if me is not None and me.fitted:
            err = me.err / (me.err.max() + 1e-9)
        return np.c_[F, err]

    def choose(self, mem, done=(), me=None, now=None, n=3):
        F = self._feats(mem, me)
        base = F[:, 1]                                  # heat score until the net has learned anything
        p = self.net.predict(F)[:, 0] if len(self.Y) >= 20 else base
        order = [i for i in np.argsort(-p) if mem.paths[i] not in done and mem.paths[i] not in self.pending]
        picks = []
        for i in order[:n]:
            if self.rng.random() < self.eps and len(order) > n:
                i = int(self.rng.choice(order[n:]))
            picks.append(i)
            self.pending[mem.paths[i]] = (now if now is not None else mem.now, F[i])
        return [mem.paths[i] for i in picks]

    def feedback(self, mem, now=None):
        """Call whenever; settles choices older than reward_h by checking whether the file was opened since."""
        now = mem.now if now is None else now
        last_use = {mem.paths[i]: mem.last_use[i] for i in range(mem.n)}
        for p, (t, f) in list(self.pending.items()):
            opened = last_use.get(p, 0) > t and last_use.get(p, 0) <= t + self.reward_h * 3600
            if opened or now >= t + self.reward_h * 3600:
                self.X.append(f)
                self.Y.append([1.0 if opened else 0.0])
                del self.pending[p]
        if len(self.Y) >= 20:
            self.net.fit(np.array(self.X), np.array(self.Y), 60, 0.05)
        return len(self.Y)


# ───────────────────────── command line ─────────────────────────
def describe(profile):
    if not profile.get('enough_data'):
        return f"Not enough yet: {profile.get('files_seen', 0)} files seen, need {profile.get('need')}."
    L = ['HABIT GROUPS (learned from how you use files, not from names):']
    for g, d in profile['groups'].items():
        L.append(f"  group {g}: {d['files']} files, mostly in '{d['main_folder']}', usually used around {d['peak_hour']}:00, "
                 f"average heat {d['avg_heat']}, e.g. {', '.join(d['examples'])}")
    u = profile['unusual_days']
    L.append('UNUSUAL DAYS:')
    if not u.get('enough_data'):
        L.append(f"  not enough yet: {u['days_seen']} days seen, need {u['need']}")
    elif not u['unusual']:
        L.append('  none: every day looks like your normal days')
    else:
        for d, s, w in u['unusual']:
            L.append(f"  {d}: {s} deviations from normal, most different: {', '.join(w)}")
    r = profile['routines']
    L.append('ROUTINES:')
    if not r.get('enough_data'):
        L.append(f"  not enough yet: {r.get('opens_seen', 0)} opens seen, need {r.get('need')}")
    else:
        L.append(f"  next-group guess is right {r['held_out_accuracy']} of the time on days it had not seen "
                 f"(always guessing the most common group would give {r['just_guess_most_common']})")
    return '\n'.join(L)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    evs = A.load_events(argv[1])
    mem = A.TensorMemory().load(evs)
    print(describe(Me(mem).fit().profile()))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main(sys.argv))
