# Hardness gate: how much of the per-query cluster allocation is predictable at query time, and what a stop built on
# the prediction saves. IDEALISED READER (the cluster-law gate's): whole clusters read, exact scores inside a read
# cluster, exact mu_c = q.(cluster mean) and exact sigma_c(q), linear interpolation of a dial to a mean recall@10.
# Everything comes from the cluster-law gate's pass files (MU, SD, the 10 best scores of every (query, cluster) pair),
# so no row is re-read here. Every model is fitted and every dial chosen on TRAINING queries, except in mode "cv5"
# (5-fold cross-validation over the test queries, flagged as such).
#
#   python3 run.py <name> <seed> <kind> <variant: exact|muonly> <train: own|corpus|cv5> [pc]
#     -> out/stops_<...>.csv, out/pred_<...>.csv, out/feat_<...>.csv
# variant muonly: sigma_c(q) is replaced everywhere (order, plug-in tau, features) by a stored per-cluster constant,
# the mean of sigma_c over the training queries; the scores inside a read cluster stay exact.
import os, sys, csv, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cluster-law"))
from common import query_sets, found_matrix, part_path, PREP, gauss_tau  # noqa: E402
from scipy.special import ndtr, log_ndtr  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402
import lightgbm as lgb  # noqa: E402
from sklearn.linear_model import Ridge, PoissonRegressor  # noqa: E402
from sklearn.preprocessing import StandardScaler, FunctionTransformer  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402

WORKH = "/home/user/liminal-data/work/hardness"
CLW = "/home/user/liminal-data/work/cluster-law"
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
KAPPAS = [1, 4, 16]
RECALLS = [0.9, 0.95, 0.99]
JCAP = 400
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


# ------------------------------------------------------------------ data
def load(name, seed, pc=2000):
    p = f"{CLW}/{name}/pass_pc{pc}_s{seed}.npz" if pc == 2000 else f"{WORKH}/{name}/light_pc{pc}_s{seed}.npz"
    D = np.load(p)
    names = [str(x) for x in D["names"]]
    sid = D["sid"]; nc = D["nc"].astype(np.float64)
    MU, SD, TOP = D["MU"], D["SD"], D["top10"]
    qs = query_sets(name)
    assign = np.load(part_path(name, pc, seed))["assign"]
    K = len(nc)
    S = {}
    for i, nm in enumerate(names):
        m = sid == i
        S[nm] = dict(mu=MU[m].astype(np.float64), sg=np.maximum(SD[m].astype(np.float64), 1e-9), top=TOP[m],
                     Nc=found_matrix(assign, qs[nm][1], K), Q=qs[nm][0].astype(np.float64))
    return S, nc


def corpus_stats(name):
    p = f"{WORKH}/{name}_cstats.npz"
    if os.path.exists(p):
        z = np.load(p)
        return dict(mean=z["mean"], V=z["V"])
    mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    idx = np.sort(np.random.default_rng(0).choice(len(mm), 100_000, replace=False))
    X = np.asarray(mm[idx], dtype=np.float64)
    m = X.mean(0); Xc = X - m
    w, V = np.linalg.eigh(Xc.T @ Xc / len(Xc))
    V = V[:, ::-1][:, :50]
    np.savez(p, mean=m, V=V)
    return dict(mean=m, V=V)


# ------------------------------------------------------------------ curves
def interp_at(rows, cl, rec, r):
    """Rows and clusters at mean recall r along a curve sorted by rows (gate A's interpolation); index above."""
    o = np.argsort(rows, kind="stable")
    x, c, y = np.asarray(rows)[o], np.asarray(cl)[o], np.maximum.accumulate(np.asarray(rec)[o])
    if y[-1] < r - 1e-12:
        return np.nan, np.nan, None
    m = int(np.argmax(y >= r - 1e-12))
    if m == 0:
        return float(x[0]), float(c[0]), o[0]
    f = (r - y[m - 1]) / max(y[m] - y[m - 1], 1e-12)
    return float(x[m - 1] + f * (x[m] - x[m - 1])), float(c[m - 1] + f * (c[m] - c[m - 1])), o[m]


def choose_psi(mu, sg, Nc, nc):
    best = None
    for p in PSIS:
        order = np.argsort(-(mu + p * sg), 1, kind="stable")
        rows = np.r_[0, np.cumsum(nc[order], 1).mean(0)]
        rec = np.r_[0, np.cumsum(np.take_along_axis(Nc, order, 1), 1).mean(0) / 10]
        x = interp_at(rows, np.arange(len(rows)), rec, 0.95)[0]
        if best is None or x < best[0]:
            best = (x, p)
    return best[1]


def lp_alloc(found, cumrows, r):
    """Gate A's per-query oracle for a mean recall r (LP fill over each query's concave hull), with each query's
    allocation in clusters (hull vertices whose slope is above the cut; the one fractional query rounded)."""
    Q = found.shape[0]
    segs = []
    for q in range(Q):
        pos = np.nonzero(found[q])[0]
        R = cumrows[q, pos]; F = np.cumsum(found[q, pos]) / 10
        pts = [(0.0, 0.0, 0)] + [(R[j], F[j], pos[j] + 1) for j in range(len(pos))]
        hull = [pts[0]]
        for p in pts[1:]:
            while len(hull) >= 2:
                (x1, y1, _), (x2, y2, _) = hull[-2], hull[-1]
                if (y2 - y1) * (p[0] - x1) <= (p[1] - y1) * (x2 - x1):
                    hull.pop()
                else:
                    break
            hull.append(p)
        for a, b in zip(hull[:-1], hull[1:]):
            segs.append(((b[1] - a[1]) / max(b[0] - a[0], 1e-9), b[1] - a[1], b[0] - a[0], b[2] - a[2], q, b[2]))
    segs.sort(key=lambda s: -s[0])
    need = r * Q; got = rows = cl = 0.0
    alloc = np.zeros(Q, np.int64)
    for sl, dr, dx, dc, q, end in segs:
        if got + dr >= need:
            f = (need - got) / dr
            if f >= 0.5:
                alloc[q] = max(alloc[q], end)
            return alloc, (rows + f * dx) / Q, (cl + f * dc) / Q
        got += dr; rows += dx; cl += dc
        alloc[q] = max(alloc[q], end)
    return alloc, np.nan, np.nan


# ------------------------------------------------------------------ the reader's state, step by step
def build(S, nc, psi, J, sgu):
    mu, top, Nc = S["mu"], S["top"], S["Nc"]
    sg = sgu
    nq, K = mu.shape
    ar = np.arange(nq)
    key = mu + psi * sg
    order = np.argsort(-key, 1, kind="stable")
    st = dict(order=order, key=key, mu=mu, sg=sg)
    st["found"] = found = np.take_along_axis(Nc, order, 1)
    st["ncs"] = ncs = nc[order]
    st["cumrows"] = np.cumsum(ncs, 1); st["cumfound"] = np.cumsum(found, 1)
    st["mu_o"] = np.take_along_axis(mu, order, 1); st["sg_o"] = np.take_along_axis(sg, order, 1)
    st["key_o"] = np.take_along_axis(key, order, 1)
    that = np.empty((nq, J)); nlast = np.zeros((nq, J)); since = np.zeros((nq, J)); nfirst = np.zeros((nq, J))
    nsrc = np.zeros((nq, J)); Mh = np.empty((nq, J)); minz = np.empty((nq, J))
    T10 = np.full((nq, 10), -np.inf); SRC = np.full((nq, 10), -1)
    lastch = np.zeros(nq)
    rd = np.zeros((nq, K), bool)
    for j in range(J):
        new = top[ar, order[:, j]].astype(np.float64)
        aS = np.concatenate([T10, new], 1); aR = np.concatenate([SRC, np.full((nq, 10), j)], 1)
        idx = np.argpartition(-aS, 9, axis=1)[:, :10]
        T10 = np.take_along_axis(aS, idx, 1); SRC = np.take_along_axis(aR, idx, 1)
        that[:, j] = T10.min(1)
        nl = (SRC == j).sum(1)
        nlast[:, j] = nl
        lastch = np.where(nl > 0, j, lastch)
        since[:, j] = j - lastch
        nfirst[:, j] = (SRC == 0).sum(1)
        srt = np.sort(SRC, 1)
        nsrc[:, j] = 1 + (np.diff(srt, axis=1) != 0).sum(1)
        rd[ar, order[:, j]] = True
        z = (np.nan_to_num(that[:, j], neginf=-10)[:, None] - mu) / sg
        p = ndtr(-z) * nc[None, :]
        p[rd] = 0
        Mh[:, j] = p.sum(1)
        z[rd] = np.inf
        minz[:, j] = z.min(1)
    st.update(that=np.nan_to_num(that, neginf=-10), nlast=nlast, since=since, nfirst=nfirst, nsrc=nsrc, Mh=Mh, minz=minz)
    nzpos = np.where(found > 0, np.arange(K)[None, :] + 1, 0)
    st["m_all10"] = nzpos.max(1)
    return st


def entropy_soft(d):
    """d: (nq, K) non-positive log-weights; entropy of the softmax."""
    p = np.exp(d); p /= p.sum(1, keepdims=True)
    return -(p * np.log(np.maximum(p, 1e-300))).sum(1)


def preread(st, nc, Q, cst, opk, cuts):
    """Per-query features available before any row is read: centre-score profile, the same for the key, the normal
    plug-in tau and the expected-neighbour profile it implies, the one-price cut's clusters and rows, OOD indicators."""
    mu, sg, key = st["mu"], st["sg"], st["key"]
    nq = len(mu)
    ar = np.arange(nq)
    ms = -np.sort(-mu, 1); ks = -np.sort(-key, 1)
    sbar = np.median(sg, 1)
    f = {}
    f["mu1"] = ms[:, 0]
    for i in (1, 4, 9, 49):
        f[f"mu_gap{i + 1}"] = (ms[:, 0] - ms[:, i]) / sbar
    for d in (0.5, 1, 2, 4):
        f[f"mu_n{d}"] = (ms >= ms[:, :1] - d * sbar[:, None]).sum(1)
    for t in (0.5, 1, 2):
        f[f"mu_ent{t}"] = entropy_soft((ms - ms[:, :1]) / (t * sbar[:, None]))
    f["key1"] = ks[:, 0]
    for i in (1, 9):
        f[f"key_gap{i + 1}"] = (ks[:, 0] - ks[:, i]) / sbar
    for d in (1, 2):
        f[f"key_n{d}"] = (ks >= ks[:, :1] - d * sbar[:, None]).sum(1)
    f["key_ent1"] = entropy_soft((ks - ks[:, :1]) / sbar[:, None])
    f["sbar"] = sbar
    itop = np.argmax(mu, 1)
    f["sg_top"] = sg[ar, itop] / sbar
    t1 = gauss_tau(mu, sg, nc, 1); t4 = gauss_tau(mu, sg, nc, 4)
    f["tau1"] = t1
    f["tau1_mu1"] = (t1 - ms[:, 0]) / sbar
    f["tau4_mu1"] = (t4 - ms[:, 0]) / sbar
    f["tau1_key1"] = (t1 - ks[:, 0]) / sbar
    f["zeta_top"] = (t1 - mu[ar, itop]) / sg[ar, itop]
    E = nc[None, :] * ndtr(-(t1[:, None] - mu) / sg)
    Es = -np.sort(-E, 1); pE = Es / Es.sum(1, keepdims=True)
    f["E_top"] = pE[:, 0]; f["E_top3"] = pE[:, :3].sum(1)
    f["E_ent"] = -(pE * np.log(np.maximum(pE, 1e-300))).sum(1)
    cE = np.cumsum(pE, 1)
    f["E_n50"] = (cE < 0.5).sum(1) + 1; f["E_n90"] = (cE < 0.9).sum(1) + 1
    for r, c in cuts.items():
        sel = opk >= c
        f[f"op_n{r}"] = sel.sum(1)
        f[f"op_rows{r}"] = np.log1p((sel * nc[None, :]).sum(1))
    Qc = Q - cst["mean"][None, :]
    e = (Qc @ cst["V"]) ** 2
    tot = (Qc * Qc).sum(1)
    f["q_mean"] = Q @ cst["mean"]
    f["pc10"] = e[:, :10].sum(1) / tot
    f["pc50"] = e[:, :50].sum(1) / tot
    names = list(f)
    return names, np.stack([f[k] for k in names], 1).astype(np.float64)


PRE_SUB = ["mu_gap10", "key_gap10", "key_ent1", "tau1_mu1", "E_top", "E_n90", "op_n0.95", "pc10", "q_mean"]
CHEAP = ["logj", "that_mu1", "that_tau1", "zeta_next", "gapkey", "lphi_next", "mu_next", "sg_next", "lnc_next",
         "nlast", "since", "nfirst", "nsrc", "dthat"]
FULL = CHEAP + ["lMhat", "minz"]


def seqfeat(st, pre, prenames):
    """Features after s+1 clusters are read (s = 0..J-2), the next cluster being the (s+2)-th of the order."""
    that = st["that"]; nq, J = that.shape
    S1 = slice(1, J)
    sbar = pre[:, prenames.index("sbar")][:, None]
    mu1 = pre[:, prenames.index("mu1")][:, None]
    tau1 = pre[:, prenames.index("tau1")][:, None]
    th = that[:, :J - 1]
    f = {}
    f["logj"] = np.broadcast_to(np.log(np.arange(1, J)), th.shape)
    f["that_mu1"] = (th - mu1) / sbar
    f["that_tau1"] = (th - tau1) / sbar
    mun, sgn, kn = st["mu_o"][:, S1], st["sg_o"][:, S1], st["key_o"][:, S1]
    f["zeta_next"] = (th - mun) / sgn
    f["gapkey"] = (kn - th) / sgn
    f["lphi_next"] = log_ndtr(-f["zeta_next"])
    f["mu_next"] = (mun - mu1) / sbar
    f["sg_next"] = sgn / sbar
    f["lnc_next"] = np.log(st["ncs"][:, S1])
    for k in ("nlast", "since", "nfirst", "nsrc"):
        f[k] = st[k][:, :J - 1]
    f["dthat"] = np.c_[np.zeros(nq), np.diff(th, axis=1)] / sbar
    f["lMhat"] = np.log(st["Mh"][:, :J - 1] + 1e-12)
    f["minz"] = np.minimum(st["minz"][:, :J - 1], 50)
    for k in PRE_SUB:
        f[k] = np.broadcast_to(pre[:, prenames.index(k)][:, None], th.shape)
    return f


def stack(f, keys):
    X = np.stack([np.asarray(f[k], np.float32) for k in keys], -1)
    return np.clip(np.nan_to_num(X, nan=0.0, posinf=1e6, neginf=-1e6), -1e6, 1e6)


# ------------------------------------------------------------------ models
def make(kind, obj, small=False):
    if kind == "gbm":
        if small:
            return lgb.LGBMRegressor(objective=obj, n_estimators=200, num_leaves=7, learning_rate=0.05,
                                     min_child_samples=20, n_jobs=1, verbose=-1)
        return lgb.LGBMRegressor(objective=obj, n_estimators=100, num_leaves=15, learning_rate=0.1,
                                 min_child_samples=50, n_jobs=1, verbose=-1)
    # linear models: standardise, then clip at 5 sd (a few features have heavy tails on LAION, where an unclipped
    # Poisson GLM's exp overflows and lbfgs diverges)
    if obj == "poisson":
        return make_pipeline(StandardScaler(), FunctionTransformer(np.clip, kw_args=dict(a_min=-5, a_max=5)),
                             PoissonRegressor(alpha=1e-3, max_iter=1000))
    return make_pipeline(StandardScaler(), FunctionTransformer(np.clip, kw_args=dict(a_min=-5, a_max=5)), Ridge(alpha=1.0))


def folds(nq, k=5, seed=0):
    return np.random.default_rng(seed).permutation(nq) % k


def fit_predict(kind, obj, Xtr, ytr, qtr, Xte, small=False, oof=True):
    """Model on all training rows -> test predictions; 5-fold (by query) out-of-fold predictions on training rows
    (used to choose the dial on training without in-sample optimism)."""
    m = make(kind, obj, small); m.fit(Xtr, ytr)
    pte = m.predict(Xte)
    poof = None
    if oof:
        fo = folds(int(qtr.max()) + 1)[qtr]
        poof = np.empty(len(ytr))
        for k in range(5):
            a = fo != k
            mk = make(kind, obj, small); mk.fit(Xtr[a], ytr[a])
            poof[~a] = mk.predict(Xtr[~a])
    return pte, poof, m


def cv_predict(kind, obj, X, y, q, small=False):
    fo = folds(int(q.max()) + 1, seed=1)[q]
    p = np.empty(len(y))
    m = None
    for k in range(5):
        a = fo != k
        m = make(kind, obj, small); m.fit(X[a], y[a])
        p[~a] = m.predict(X[~a])
    return p, m


def r2(y, p):
    return float(1 - ((y - p) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12))


def top_imp(m, names, n=4):
    if hasattr(m, "booster_"):
        g = m.booster_.feature_importance("gain")
    else:
        g = np.abs(m[-1].coef_)
    o = np.argsort(-g)[:n]
    tot = g.sum()
    return ";".join(f"{names[i]}:{g[i] / tot:.2f}" for i in o)


# ------------------------------------------------------------------ stops
def first_below(v, grid, J):
    """Stop after s+1 clusters at the first s with v_s < lambda; js[g, q] for each lambda in grid (increasing ->
    more reading needs grid DEcreasing; we return in the order of grid)."""
    cm = np.minimum.accumulate(v, axis=1)
    return np.stack([1 + (cm >= lam).sum(1) for lam in grid]).clip(1, J)


def grid_of(v_tr, n=300):
    cm = np.minimum.accumulate(v_tr, axis=1).ravel()
    cm = cm[np.isfinite(cm)]
    g = np.unique(np.quantile(cm, np.linspace(0, 1, n)))
    return np.r_[g.max() + 1, g[::-1], g.min() - 1]       # decreasing lambda = increasing reading


def prefix_curve(js, st):
    nq = js.shape[1]
    ar = np.arange(nq)
    rows = st["cumrows"][ar[None, :], js - 1].mean(1)
    rec = st["cumfound"][ar[None, :], js - 1].mean(1) / 10
    return rows, js.mean(1), rec


def eval_prefix(js_te, st_te, js_tr=None, st_tr=None, evals=None):
    rows, cl, rec = prefix_curve(js_te, st_te)
    ar = np.arange(js_te.shape[1])
    out = {}
    if js_tr is not None:
        rows_tr, _, rec_tr = prefix_curve(js_tr, st_tr)
        rec_tr = np.maximum.accumulate(rec_tr)
    for r in RECALLS:
        x, c, g = interp_at(rows, cl, rec, r)
        d = dict(rows=x, clusters=c)
        if g is not None:
            pq = st_te["cumfound"][ar, js_te[g] - 1] / 10
            d.update(below_half=float((pq < 0.5).mean()), below_r=float((pq < r - 1e-9).mean()))
            if evals == "per_cluster":
                d["evals"] = c
        if js_tr is not None and rec_tr[-1] >= r - 1e-12:
            m = int(np.argmax(rec_tr >= r - 1e-12))
            f = 1.0 if m == 0 else (r - rec_tr[m - 1]) / max(rec_tr[m] - rec_tr[m - 1], 1e-12)
            m0 = max(m - 1, 0)
            d.update(carried_rows=(1 - f) * rows[m0] + f * rows[m], carried_clusters=(1 - f) * cl[m0] + f * cl[m],
                     carried_recall=(1 - f) * rec[m0] + f * rec[m])
        out[r] = d
    return out


def pair_curve(val, Nc, nc_b):
    nq = val.shape[0]
    v = val.ravel(); o = np.argsort(-v, kind="stable")
    cr = np.cumsum(nc_b.ravel()[o]) / nq
    cf = np.cumsum(Nc.ravel()[o]) / (nq * 10)
    return v[o], cr, cf, np.arange(1, len(v) + 1) / nq


def eval_pairs(val_te, Nc_te, nc_te, val_tr=None, Nc_tr=None, nc_tr=None):
    """A static cut over (query, cluster) pairs: read every pair whose value exceeds one threshold for all queries."""
    v, cr, cf, cc = pair_curve(val_te, Nc_te, nc_te)
    if val_tr is not None:
        vt, crt, cft, _ = pair_curve(val_tr, Nc_tr, nc_tr)
    out = {}
    for r in RECALLS:
        i = int(np.searchsorted(cf, r - 1e-12))
        d = {}
        if i < len(cf):
            f = 1.0 if i == 0 else (r - cf[i - 1]) / max(cf[i] - cf[i - 1], 1e-12)
            i0 = max(i - 1, 0)
            d = dict(rows=cr[i0] + f * (cr[i] - cr[i0]), clusters=cc[i0] + f * (cc[i] - cc[i0]))
            pq = ((val_te >= v[i]) * Nc_te).sum(1) / 10
            d.update(below_half=float((pq < 0.5).mean()), below_r=float((pq < r - 1e-9).mean()))
        else:
            d = dict(rows=np.nan, clusters=np.nan)
        if val_tr is not None:
            it = int(np.searchsorted(cft, r - 1e-12))
            if it < len(cft):
                thr = vt[it]
                sel = val_te >= thr
                d.update(carried_rows=float((sel * nc_te).sum(1).mean()), carried_clusters=float(sel.sum(1).mean()),
                         carried_recall=float((sel * Nc_te).sum(1).mean() / 10))
        out[r] = d
    return out


# ------------------------------------------------------------------ main
def main():
    name, seed, kind, variant, train = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
    pc = int(sys.argv[6]) if len(sys.argv) > 6 else 2000
    tag = f"{name}_{kind}_pc{pc}_s{seed}_{variant}_{train}"
    S, nc = load(name, seed, pc)
    K = len(nc)
    J = min(K, JCAP)
    cst = corpus_stats(name)
    te = S[f"test_{kind}"]
    if train == "own":
        tr = S[f"train_{kind}"]
    elif train == "corpus":
        tr = S[[k for k in S if k.startswith("train_") and k != f"train_{kind}"][0]]   # LAION text: corpus rows
        assert name == "laion" and kind == "text"
    elif train == "cv5":
        tr = te
    log(tag, "K", K, "J", J)
    # sigma used: exact, or a stored per-cluster constant (mean over the training queries)
    sbar_c = tr["sg"].mean(0)
    for s_ in (tr, te):
        s_["sgu"] = s_["sg"] if variant == "exact" else np.broadcast_to(sbar_c[None, :], s_["sg"].shape).copy()
    psi = choose_psi(tr["mu"], tr["sgu"], tr["Nc"], nc)
    log("psi", psi)
    stt = build(tr, nc, psi, J, tr["sgu"]) if train != "cv5" else None
    ste = build(te, nc, psi, J, te["sgu"])
    if stt is None:
        stt = ste
    log("states built")
    rowsout, predout, featout = [], [], []
    nqte = len(te["mu"])
    base = dict(dataset=name, kind=kind, pc=pc, seed=seed, variant=variant, train=train, K=K, psi=psi)

    def emit(stop, model, res, **extra):
        for r, d in res.items():
            rowsout.append({**base, "stop": stop, "model": model, "recall": r, "centres": K, **extra, **d})

    holdout = train != "cv5"
    # ---- static one-price (normal law), kappa per recall chosen on training
    nc_te = np.broadcast_to(nc[None, :], te["mu"].shape); nc_tr = np.broadcast_to(nc[None, :], tr["mu"].shape)
    opk_tr, opk_te, best = {}, {}, {}
    for kap in KAPPAS:
        ttr = gauss_tau(tr["mu"], tr["sgu"], nc, kap); tte = gauss_tau(te["mu"], te["sgu"], nc, kap)
        opk_tr[kap] = log_ndtr(-(ttr[:, None] - tr["mu"]) / tr["sgu"])
        opk_te[kap] = log_ndtr(-(tte[:, None] - te["mu"]) / te["sgu"])
        rtr = eval_pairs(opk_tr[kap], tr["Nc"], nc_tr)
        for r in RECALLS:
            if r not in best or rtr[r]["rows"] < best[r][0]:
                best[r] = (rtr[r]["rows"], kap)
    for r in RECALLS:
        kap = best[r][1]
        res = eval_pairs(opk_te[kap], te["Nc"], nc_te, opk_tr[kap] if holdout else None, tr["Nc"], nc_tr)
        emit("static one-price", f"normal k{kap}", {r: res[r]})
    kap95 = best[0.95][1]
    # cut thresholds on training for the features
    cuts = {}
    v, cr, cf, cc = pair_curve(opk_tr[kap95], tr["Nc"], nc_tr)
    for r in RECALLS:
        cuts[r] = v[min(int(np.searchsorted(cf, r - 1e-12)), len(v) - 1)]
    # ---- references: fixed count, LP oracle, each query >= r, all-ten
    fx = np.arange(1, J + 1)[:, None].repeat(nqte, 1)
    fxt = np.arange(1, J + 1)[:, None].repeat(len(stt["mu"]), 1)
    emit("fixed count", "", eval_prefix(fx, ste, fxt, stt))
    lpal_te, lpal_tr = {}, {}
    for r in RECALLS:
        a, x, c = lp_alloc(ste["found"], ste["cumrows"], r)
        lpal_te[r] = a
        cfq = ste["cumfound"] / 10
        m = np.argmax(cfq >= r - 1e-12, 1)
        each = np.take_along_axis(ste["cumrows"], m[:, None], 1)[:, 0]
        emit("LP oracle", "", {r: dict(rows=x, clusters=c, below_half=float((ste["cumfound"][np.arange(nqte), np.maximum(a - 1, 0)] * (a > 0) / 10 < 0.5).mean()))})
        emit("each query >= r", "", {r: dict(rows=float(each.mean()), clusters=float((m + 1).mean()), below_half=0.0)})
        lpal_tr[r] = lp_alloc(stt["found"], stt["cumrows"], r)[0]
    m10 = ste["m_all10"]
    emit("all-ten oracle", "", {1.0: dict(rows=float(ste["cumrows"][np.arange(nqte), m10 - 1].mean()),
                                          clusters=float(m10.mean()))})
    # ---- built stop idealised, normal M^ stop, patience, one-feature
    def prefix_rule(stop, vte, vtr, grid=None, evals=None, model=""):
        grid = grid_of(vtr) if grid is None else grid
        js_te = first_below(vte, grid, J)
        js_tr = first_below(vtr, grid, J) if holdout else None
        emit(stop, model, eval_prefix(js_te, ste, js_tr, stt if holdout else None, evals))
        return js_te

    prefix_rule("built_psi", -ste["minz"][:, :J - 1], -stt["minz"][:, :J - 1])
    prefix_rule("normal M^ (expected unread)", ste["Mh"][:, :J - 1], stt["Mh"][:, :J - 1])
    # stop once p clusters in a row have added nothing to the top 10: since >= p  <=>  -since < -(p - 0.5)
    prefix_rule("patience", -ste["since"][:, :J - 1], -stt["since"][:, :J - 1], grid=-(np.arange(1, 81) - 0.5))
    zn_te = (ste["that"][:, :J - 1] - ste["mu_o"][:, 1:J]) / ste["sg_o"][:, 1:J]
    zn_tr = (stt["that"][:, :J - 1] - stt["mu_o"][:, 1:J]) / stt["sg_o"][:, 1:J]
    prefix_rule("one-feature (zeta of next)", -zn_te, -zn_tr)
    log("references done")
    # ---- features
    pn, Pte = preread(ste, nc, te["Q"], cst, opk_te[kap95], cuts)
    _, Ptr = preread(stt, nc, tr["Q"], cst, opk_tr[kap95], cuts)
    Fte = seqfeat(ste, Pte, pn); Ftr = seqfeat(stt, Ptr, pn)
    # ---- 1. predictability of query-level targets
    targets_te = {"all10": np.log(ste["m_all10"])}
    targets_tr = {"all10": np.log(stt["m_all10"])}
    for r in RECALLS:
        targets_te[f"lp{r}"] = np.log1p(lpal_te[r]); targets_tr[f"lp{r}"] = np.log1p(lpal_tr[r])
    qid_tr = np.arange(len(Ptr)); qid_te = np.arange(nqte)
    fsets = {"pre": (pn, Ptr, Pte)}
    for j in (1, 2, 4):
        post = [k for k in FULL if k not in ("logj",)]
        fsets[f"pre+after{j}"] = (pn + [f"{k}@{j}" for k in post],
                                  np.c_[Ptr, stack(Ftr, post)[:, j - 1]], np.c_[Pte, stack(Fte, post)[:, j - 1]])
    for tname in targets_te:
        yte, ytr = targets_te[tname], targets_tr[tname]
        for fsn, (names_, Xtr, Xte) in fsets.items():
            for mk in ("ridge", "gbm"):
                kd = "lin" if mk == "ridge" else "gbm"
                if holdout:
                    p, _, m = fit_predict(kd, "regression", Xtr, ytr, qid_tr, Xte, small=True, oof=False)
                else:
                    p, m = cv_predict(kd, "regression", Xte, yte, qid_te, small=True)
                predout.append({**base, "target": tname, "features": fsn, "model": mk, "r2": r2(yte, p),
                                "spearman": float(spearmanr(yte, p)[0]), "top": top_imp(m, names_)})
        # single-feature rank correlations on the pre-read features (test)
        rho = [abs(np.nan_to_num(spearmanr(yte, Pte[:, i])[0])) for i in range(len(pn))]
        o = np.argsort(rho)[::-1][:5]
        predout.append({**base, "target": tname, "features": "pre:single", "model": "spearman",
                        "r2": np.nan, "spearman": float(rho[o[0]]),
                        "top": ";".join(f"{pn[i]}:{rho[i]:.2f}" for i in o)})
    log("query-level predictability done")
    # ---- 2. predict-then-read
    sgrid = np.exp(np.linspace(np.log(0.03), np.log(40), 300))
    for tname in ["all10"] + [f"lp{r}" for r in RECALLS]:
        for mk in ("ridge", "gbm"):
            kd = "lin" if mk == "ridge" else "gbm"
            if holdout:
                pte, poof, _ = fit_predict(kd, "regression", Ptr, targets_tr[tname], qid_tr, Pte, small=True)
            else:
                pte, _ = cv_predict(kd, "regression", Pte, targets_te[tname], qid_te, small=True)
                poof = None
            tf = np.exp if tname == "all10" else np.expm1
            js_te = np.clip(np.ceil(sgrid[:, None] * np.maximum(tf(pte), 0.5)[None, :]), 1, J).astype(np.int64)
            js_tr = (np.clip(np.ceil(sgrid[:, None] * np.maximum(tf(poof), 0.5)[None, :]), 1, J).astype(np.int64)
                     if holdout else None)
            res = eval_prefix(js_te, ste, js_tr, stt if holdout else None)
            if tname.startswith("lp"):
                rr = float(tname[2:])
                res = {rr: res[rr]}
            for d in res.values():
                d["evals"] = 1.0
            emit(f"predict-then-read ({tname})", mk, res)
    log("predict-then-read done")
    # ---- learned one-price over (query, position) pairs, pre-read features only
    P = J
    pos_tr = np.r_[np.arange(min(40, P)), np.arange(40, P, 4)]
    def pairfeat(st, Pm):
        nq = len(Pm)
        sbar = Pm[:, pn.index("sbar")][:, None]; mu1 = Pm[:, pn.index("mu1")][:, None]
        t1 = Pm[:, pn.index("tau1")][:, None]
        mu_o, sg_o, key_o = st["mu_o"][:, :P], st["sg_o"][:, :P], st["key_o"][:, :P]
        z1 = (t1 - mu_o) / sg_o
        f = {"logpos": np.broadcast_to(np.log(np.arange(1, P + 1)), mu_o.shape), "mu_rel": (mu_o - mu1) / sbar,
             "sg_rel": sg_o / sbar, "key_rel": (key_o - st["key_o"][:, :1]) / sbar, "z1": z1,
             "lphi1": log_ndtr(-z1), "lnc": np.log(st["ncs"][:, :P])}
        for k in PRE_SUB:
            f[k] = np.broadcast_to(Pm[:, pn.index(k)][:, None], mu_o.shape)
        return f
    pk = ["logpos", "mu_rel", "sg_rel", "key_rel", "z1", "lphi1", "lnc"] + PRE_SUB
    Xp_tr = stack(pairfeat(stt, Ptr), pk); Xp_te = stack(pairfeat(ste, Pte), pk)
    for mk in ("poisson-linear", "gbm"):
        kd = "lin" if mk == "poisson-linear" else "gbm"
        Xa = Xp_tr[:, pos_tr].reshape(-1, len(pk)); ya = stt["found"][:, pos_tr].ravel()
        qa = np.repeat(np.arange(len(Xp_tr)), len(pos_tr))
        if holdout:
            p_te, _, m = fit_predict(kd, "poisson", Xa, ya, qa, Xp_te.reshape(-1, len(pk)), oof=False)
            # out-of-fold over all training pairs for the dial
            fo = folds(len(Xp_tr))
            p_tr = np.empty(Xp_tr.shape[:2])
            for k in range(5):
                a = fo[qa] != k
                mk_ = make(kd, "poisson"); mk_.fit(Xa[a], ya[a])
                p_tr[fo == k] = mk_.predict(Xp_tr[fo == k].reshape(-1, len(pk))).reshape(-1, P)
        else:
            qa_all = np.repeat(np.arange(nqte), P)
            fo = folds(nqte, seed=1)
            p_te = np.empty(nqte * P)
            for k in range(5):
                a = fo[qa] != k
                m = make(kd, "poisson"); m.fit(Xa[a], ya[a])
                sel = fo[qa_all] == k
                p_te[sel] = m.predict(Xp_te.reshape(-1, len(pk))[sel])
            p_tr = None
        p_te = p_te.reshape(nqte, P)
        g = ste["found"][:, :P]
        predout.append({**base, "target": "gain(pair, pre-read)", "features": "pair", "model": mk,
                        "r2": r2(g[:, :50].ravel(), p_te[:, :50].ravel()),
                        "spearman": float(spearmanr(g[:, :50].ravel(), p_te[:, :50].ravel())[0]),
                        "top": top_imp(m, pk)})
        vte = np.log(np.maximum(p_te, 1e-12)) - np.log(ste["ncs"][:, :P])
        vtr = np.log(np.maximum(p_tr, 1e-12)) - np.log(stt["ncs"][:, :P]) if holdout else None
        res = eval_pairs(vte, ste["found"][:, :P], ste["ncs"][:, :P], vtr,
                         stt["found"][:, :P] if holdout else None, stt["ncs"][:, :P] if holdout else None)
        for d in res.values():
            d["evals"] = float(P)
        emit("learned one-price (pairs, pre-read)", mk, res)
    log("learned one-price done")
    # ---- sequential marginal gain and learned remaining
    s_tr = np.r_[np.arange(min(40, J - 1)), np.arange(40, J - 1, 4)]
    gain_tr = stt["found"][:, 1:J]; gain_te = ste["found"][:, 1:J]
    rem_tr = 10 - stt["cumfound"][:, :J - 1]
    for fsn, keys in (("full", FULL + PRE_SUB), ("cheap", CHEAP + PRE_SUB)):
        Xtr3 = stack(Ftr, keys); Xte3 = stack(Fte, keys)
        Xa = Xtr3[:, s_tr].reshape(-1, len(keys))
        qa = np.repeat(np.arange(len(Xtr3)), len(s_tr))
        for target in ("gain", "remaining"):
            ya = (gain_tr if target == "gain" else rem_tr)[:, s_tr].ravel()
            for mk in ("poisson-linear", "gbm"):
                if target == "remaining" and mk == "poisson-linear" and fsn == "cheap":
                    continue
                kd = "lin" if mk == "poisson-linear" else "gbm"
                if holdout:
                    m = make(kd, "poisson"); m.fit(Xa, ya)
                    p_te = m.predict(Xte3.reshape(-1, len(keys))).reshape(nqte, J - 1)
                    fo = folds(len(Xtr3))
                    p_tr = np.empty(Xtr3.shape[:2])
                    for k in range(5):
                        a = fo[qa] != k
                        mk_ = make(kd, "poisson"); mk_.fit(Xa[a], ya[a])
                        p_tr[fo == k] = mk_.predict(Xtr3[fo == k].reshape(-1, len(keys))).reshape(-1, J - 1)
                else:
                    Xb = Xte3[:, s_tr].reshape(-1, len(keys))
                    yb = (gain_te if target == "gain" else 10 - ste["cumfound"][:, :J - 1])[:, s_tr].ravel()
                    fo = folds(nqte, seed=1)
                    p_te = np.empty((nqte, J - 1))
                    for k in range(5):
                        a = fo[qa] != k
                        m = make(kd, "poisson"); m.fit(Xb[a], yb[a])
                        p_te[fo == k] = m.predict(Xte3[fo == k].reshape(-1, len(keys))).reshape(-1, J - 1)
                    p_tr = None
                if target == "gain":
                    yy = gain_te[:, :50].ravel(); pp = p_te[:, :50].ravel()
                    vte = np.log(np.maximum(p_te, 1e-12)) - np.log(ste["ncs"][:, 1:J])
                    vtr = np.log(np.maximum(p_tr, 1e-12)) - np.log(stt["ncs"][:, 1:J]) if holdout else None
                    stop = f"sequential marginal gain ({fsn})"
                else:
                    yy = (10 - ste["cumfound"][:, :50]).ravel(); pp = p_te[:, :50].ravel()
                    vte, vtr = p_te, p_tr
                    stop = f"sequential learned remaining ({fsn})"
                predout.append({**base, "target": f"{target}(step, {fsn})", "features": f"after-j {fsn}",
                                "model": mk, "r2": r2(yy, pp), "spearman": float(spearmanr(yy, pp)[0]),
                                "top": top_imp(m, keys)})
                grid = grid_of(vtr if holdout else vte)
                prefix_rule(stop, vte, vtr if holdout else vte, grid=grid, evals="per_cluster", model=mk)
            log(fsn, target, "done")
    # ---- query features out for the record (test)
    for q in range(nqte):
        featout.append({"q": q, "m_all10": int(ste["m_all10"][q]), **{k: float(Pte[q, i]) for i, k in enumerate(pn)}})
    for fn, rows_ in (("stops", rowsout), ("pred", predout)):
        keys = []
        for r_ in rows_:
            for k in r_:
                if k not in keys:
                    keys.append(k)
        with open(f"{HERE}/out/{fn}_{tag}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows_)
    if variant == "exact" and train in ("own",):
        with open(f"{WORKH}/feat_{tag}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, list(featout[0])); w.writeheader(); w.writerows(featout)
    log("written", tag)


if __name__ == "__main__":
    main()
