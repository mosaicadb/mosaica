# Flat against nested: shared paths and helpers. IDEALISED READER of the small-cells gate (whole cells read, exact
# scores inside a read cell, the same number of cells for every query, linear interpolation to a mean recall@10 over
# the test queries). `curves`/`at`/`neighbour_counts`/`kmeans`/`ekmeans`/`nearest` are copied from
# gates/small-cells/common.py and referee/small-cells/rcommon.py so that the counts join onto theirs.
import json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
GATE = "/home/user/liminal-data/work/small-cells"         # the small-cells gate's working files: read only
WORK = "/home/user/liminal-data/work/flat-vs-nested"      # this measurement's scratch
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
K_ANS = 10
RECALLS = (0.9, 0.95, 0.99)
FLAT_SIZES = (250, 500, 1000, 2000)
NEST_SIZES = (125, 31)
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def meta(name):
    return json.load(open(f"{PREP}/{name}/meta.json"))


def kinds(name):
    return list(meta(name)["kinds"])


def kind_slice(name, kind):
    o = 0
    for k in kinds(name):
        nq = len(np.load(f"{PREP}/{name}/q_{k}.npy", mmap_mode="r"))
        if k == kind:
            return slice(o, o + nq)
        o += nq
    raise KeyError(kind)


def corpus_chunks(name, chunk=10000):
    path = f"{PREP}/{name}/corpus.npy"
    mm = np.load(path, mmap_mode="r")
    N, n = mm.shape
    off = mm.offset
    del mm
    with open(path, "rb") as f:
        for s in range(0, N, chunk):
            e = min(N, s + chunk)
            f.seek(off + 4 * n * s)
            yield s, np.fromfile(f, dtype=np.float32, count=(e - s) * n).reshape(e - s, n)


# ----------------------------------------------------------------------------------------- partitions and statistics
def flat_part_path(name, size, seed):
    """flat partition file: prep's for 1,000 and 2,000 rows; the gate's fit for 250 and 500 if it exists, else ours"""
    if size >= 1000:
        return f"{PREP}/{name}/part_pc{size}_s{seed}.npz"
    g = f"{GATE}/{name}/flat_pc{size}_s{seed}.npz"
    return g if os.path.exists(g) else f"{WORK}/{name}/flat_pc{size}_s{seed}.npz"


def nest_part_path(name, size, seed):
    return f"{GATE}/{name}/nest_pc{size}_s{seed}.npz"


def acc_path(name, tag, seed):
    """per-cell statistics (accum.py's format): the gate's file if it exists, else ours"""
    g = f"{GATE}/{name}/acc_{tag}_s{seed}.npz"
    return g if os.path.exists(g) else f"{WORK}/{name}/acc_{tag}_s{seed}.npz"


def truth(name, kind):
    tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    return tr["ids"][:, :K_ANS], tr["scores"][:, :K_ANS].astype(np.float64)


def neighbour_counts(assign, T, K):
    L = assign[T[:, :K_ANS]]
    Nc = np.zeros((len(L), K), np.float32)
    np.add.at(Nc, (np.repeat(np.arange(len(L)), K_ANS), L.ravel()), 1)
    return Nc


def leaveout_stats(mu, sig, nc, assign, T, SC):
    """the gate's leaveout.py: each cell's mean and spread of q.x without the query's own answers in it.
    Returns (mu', sigma', n' = rows left, Nc)."""
    nq = len(mu)
    Nc = neighbour_counts(assign, T, len(nc))
    L = assign[T[:, :K_ANS]]; qi = np.repeat(np.arange(nq), K_ANS)
    S1 = np.zeros(mu.shape, np.float64); S2 = np.zeros(mu.shape, np.float64)
    np.add.at(S1, (qi, L.ravel()), SC[:, :K_ANS].ravel()); np.add.at(S2, (qi, L.ravel()), (SC[:, :K_ANS] ** 2).ravel())
    n_ = nc[None, :] - Nc
    safe = n_ > 0
    mu64 = mu.astype(np.float64); sig64 = sig.astype(np.float64)
    mu2 = np.where(safe, (nc[None, :] * mu64 - S1) / np.maximum(n_, 1), -1.0)
    m2 = np.where(safe, (nc[None, :] * (sig64 ** 2 + mu64 ** 2) - S2) / np.maximum(n_, 1), 0)
    sig2 = np.sqrt(np.maximum(m2 - mu2 ** 2, 0))
    return mu2.astype(np.float32), sig2.astype(np.float32), n_.astype(np.float32), Nc


# ------------------------------------------------------------------------------------------------- k-means helpers
def argmax_chunked(X, C, budget=50_000_000):
    step = max(256, budget // max(1, len(C)))
    return np.concatenate([(X[i:i + step] @ C.T).argmax(1) for i in range(0, len(X), step)])


def kmeans(S, K, rng, iters=12):
    """prep.py's spherical k-means (gates/small-cells/common.py)"""
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = argmax_chunked(S, C)
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


def nearest(X, C, budget=20_000_000):
    h = 0.5 * (C * C).sum(1)
    step = max(256, budget // max(1, len(C)))
    return np.concatenate([(X[i:i + step] @ C.T - h).argmax(1) for i in range(0, len(X), step)])


def ekmeans(X, K, rng, iters=15):
    """Euclidean k-means for the product quantiser's sub-vectors (referee's r3/r5/r7)"""
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        a = nearest(X, C)
        M = np.zeros_like(C); np.add.at(M, a, X)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[~empty] /= cnt[~empty, None]
        M[empty] = X[rng.choice(len(X), int(empty.sum()))]
        C = M
    return C


# ------------------------------------------------------------------------------------------------------ the reader
def at(rows, rec, r):
    """linear interpolation of a fixed-count curve to mean recall r: (rows, fractional step)"""
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan, np.nan
    if m == 0:
        return 0.0, 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows[m - 1] + f * (rows[m] - rows[m - 1]), m - 1 + f


def interp(series, step):
    """a per-step series (length K+1) at a fractional step"""
    if step != step:
        return np.nan
    i = int(np.floor(step)); f = step - i
    if i + 1 >= len(series):
        return float(series[-1])
    return float(series[i] + f * (series[i + 1] - series[i]))


def read_curve(order, elig, nc, Nc, parent=None, starts=None, par_ok=None, block=200):
    """Fixed-count reader over the eligible cells only, in the order `order` (nq x K, decreasing key over all cells).
    Returns per-step mean series: rows, recall, cells read and (if `parent` is given) distinct parents read.
    `elig` is None (every cell eligible) or an nq x K bool matrix. Ineligible cells are never read.
    Queries are taken in blocks (the series are means over queries), to bound memory."""
    nq = order.shape[0]
    acc = None
    for s in range(0, nq, block):
        e = min(nq, s + block)
        c = _read_curve(order[s:e], None if elig is None else elig[s:e], nc, Nc[s:e], parent, starts,
                        None if par_ok is None else par_ok[s:e])
        c = {k: v * (e - s) for k, v in c.items()}
        acc = c if acc is None else {k: acc[k] + c[k] for k in acc}
    return {k: v / nq for k, v in acc.items()}


def _read_curve(order, elig, nc, Nc, parent=None, starts=None, par_ok=None):
    nq, K = order.shape
    if elig is None:
        o2 = order; e2 = None
    else:
        eo = np.take_along_axis(elig, order, 1)
        perm = np.argsort(~eo, axis=1, kind="stable")
        o2 = np.take_along_axis(order, perm, 1)
        e2 = np.take_along_axis(eo, perm, 1)
    ncs = nc[o2].astype(np.float32)
    fnd = np.take_along_axis(Nc, o2, 1)
    if e2 is not None:
        ncs *= e2; fnd = fnd * e2
    rows = np.concatenate([[0], np.cumsum(ncs, 1, dtype=np.float64).mean(0)])
    rec = np.concatenate([[0], np.cumsum(fnd, 1, dtype=np.float64).mean(0) / K_ANS])
    cells = np.arange(K + 1, dtype=np.float64) if e2 is None else np.concatenate([[0], np.cumsum(e2, 1, dtype=np.float64).mean(0)])
    out = dict(rows=rows, rec=rec, cells=cells)
    if parent is not None:
        pos = np.empty_like(o2)
        np.put_along_axis(pos, o2, np.broadcast_to(np.arange(K), o2.shape), 1)
        first = np.minimum.reduceat(pos, starts, axis=1)          # nq x K1: first position of each parent's cells
        if par_ok is not None:
            first = np.where(par_ok, first, K)
        h = np.bincount(first.ravel(), minlength=K + 1)[:K] / nq
        out["parents"] = np.concatenate([[0], np.cumsum(h)])
    return out


def at_all(cur, r):
    """(rows, cells read, parents read) at mean recall r, or NaNs"""
    rw, st = at(cur["rows"], cur["rec"], r)
    if rw != rw:
        return np.nan, np.nan, np.nan
    return rw, interp(cur["cells"], st), (interp(cur["parents"], st) if "parents" in cur else np.nan)
