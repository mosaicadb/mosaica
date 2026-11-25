# Referee, small cells: shared helpers. `curves`, `at`, `neighbour_counts`, `clair_key`, `kmeans` are copied from the
# gate's common.py (gates/small-cells/common.py) so that the referee's counts are of the same idealised reader:
# whole cells, exact scores inside a read cell, the same number of cells for every query, linear interpolation to a
# mean recall@10. Nothing here writes outside the referee's scratch directory.
import json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
GATE = "/home/user/liminal-data/work/small-cells"          # the gate's working files, read-only
OUT = "/home/user/liminal-data/work/referee-small-cells"   # scratch
K_ANS = 10
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def meta(name):
    return json.load(open(f"{PREP}/{name}/meta.json"))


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


def kind_slice(name, kind):
    """rows of the gate's per-query arrays (queries of all kinds concatenated in meta order) for one kind"""
    o = 0
    for k in meta(name)["kinds"]:
        nq = len(np.load(f"{PREP}/{name}/q_{k}.npy", mmap_mode="r"))
        if k == kind:
            return slice(o, o + nq)
        o += nq
    raise KeyError(kind)


def argmax_chunked(X, C, budget=50_000_000):
    step = max(256, budget // max(1, len(C)))
    return np.concatenate([(X[i:i + step] @ C.T).argmax(1) for i in range(0, len(X), step)])


def kmeans(S, K, rng, iters=12):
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


def ekmeans(X, K, rng, iters=12):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        a = nearest(X, C)
        M = np.zeros_like(C); np.add.at(M, a, X)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[~empty] /= cnt[~empty, None]
        M[empty] = X[rng.choice(len(X), int(empty.sum()))]
        C = M
    return C


def curves(key, nc, Nc):
    order = np.argsort(-key, axis=1, kind="stable")
    rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    found = np.take_along_axis(Nc, order, 1)
    rec = np.concatenate([[0], np.cumsum(found, 1).mean(0) / K_ANS])
    return rows, rec, order


def at(rows, rec, r):
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan, np.nan
    if m == 0:
        return 0.0, 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows[m - 1] + f * (rows[m] - rows[m - 1]), m - 1 + f


def rows_at(key, nc, Nc, r=0.9):
    return at(*curves(key, nc, Nc)[:2], r)


def neighbour_counts(assign, T, K):
    L = assign[T[:, :K_ANS]]
    Nc = np.zeros((len(L), K), np.float32)
    np.add.at(Nc, (np.repeat(np.arange(len(L)), K_ANS), L.ravel()), 1)
    return Nc


def clair_key(Nc, nc, tie):
    return Nc.astype(np.float64) / nc[None, :] * 1e3 + tie * 1e-3


def leaveout_mu(mu, nc, assign, T, SC):
    """the gate's leave-out mean (leaveout.py): each cell's mean score without the query's own answers in it"""
    nq = len(mu)
    Nc = neighbour_counts(assign, T, len(nc))
    L = assign[T[:, :K_ANS]]; qi = np.repeat(np.arange(nq), K_ANS)
    S1 = np.zeros_like(mu); np.add.at(S1, (qi, L.ravel()), SC[:, :K_ANS].ravel())
    n_ = nc[None, :].astype(np.float32) - Nc
    return np.where(n_ > 0, (nc[None, :] * mu - S1) / np.maximum(n_, 1), -1.0).astype(np.float32)
