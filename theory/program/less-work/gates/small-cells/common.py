# Small-cells gate: shared paths and helpers. IDEALISED READER (whole cells, exact scores inside a read cell, the same
# number of cells for every query), not the library's. Definitions copied from gate A (A-static-floor/analyse.py
# `curves`, `at`; prep.py `kmeans`) so that the tables join onto gate A's.
import json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
WORK = "/home/user/liminal-data/work/small-cells"
HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = [31, 62, 125, 250, 500, 1000, 2000]          # rows a cell, nominal
SEEDS = [0, 1, 2]
K_ANS = 10
RECALLS = [0.9, 0.95, 0.99]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6]
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def meta(name):
    return json.load(open(f"{PREP}/{name}/meta.json"))


def corpus_mm(name):
    return np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")


def corpus_chunks(name, chunk=10000, start=0, stop=None):
    """Yield (start, rows) by plain file reads, so the corpus is never resident as a whole."""
    path = f"{PREP}/{name}/corpus.npy"
    mm = np.load(path, mmap_mode="r")
    N, n = mm.shape
    off = mm.offset
    del mm
    stop = N if stop is None else stop
    with open(path, "rb") as f:
        for s in range(start, stop, chunk):
            e = min(stop, s + chunk)
            f.seek(off + 4 * n * s)
            yield s, np.fromfile(f, dtype=np.float32, count=(e - s) * n).reshape(e - s, n)


def test_sets(name):
    """{kind: (Q, truth ids (nq, 100))}"""
    out = {}
    for kind in meta(name)["kinds"]:
        out[kind] = (np.load(f"{PREP}/{name}/q_{kind}.npy"), np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["ids"])
    return out


def argmax_chunked(X, C, budget=50_000_000):
    """Row-wise argmax of X @ C.T in chunks of at most `budget` products' worth of memory."""
    step = max(256, budget // max(1, len(C)))
    return np.concatenate([(X[i:i + step] @ C.T).argmax(1) for i in range(0, len(X), step)])


def kmeans(S, K, rng, iters=12):
    """prep.py / crates/liminal/tools/core.py `kmeans` (spherical), unchanged except that the assignment is computed
    in chunks sized to the number of centres (the original uses 50,000-row chunks, too large at K = N / 31)."""
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = argmax_chunked(S, C)
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


def assign_corpus(name, C, chunk=10000):
    return np.concatenate([argmax_chunked(X, C) for _, X in corpus_chunks(name, chunk)]).astype(np.int32)


def compact(assign, K):
    keep = np.unique(assign)
    remap = -np.ones(K, np.int64); remap[keep] = np.arange(len(keep))
    return remap[assign].astype(np.int32), keep


# ---------------------------------------------------------------------------------------------- reader curves (gate A)
def curves(key, nc, Nc):
    """Fixed count: mean rows and mean recall after m = 0..K cells, in decreasing key."""
    order = np.argsort(-key, axis=1, kind="stable")
    rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    found = np.take_along_axis(Nc, order, 1)
    rec = np.concatenate([[0], np.cumsum(found, 1).mean(0) / K_ANS])
    return rows, rec, order


def at(rows, rec, r):
    """Linear interpolation of a curve to mean recall r: (rows, cells)."""
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan, np.nan
    if m == 0:
        return 0.0, 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows[m - 1] + f * (rows[m] - rows[m - 1]), m - 1 + f


def at_series(series, rec, r):
    """Interpolate any per-step mean series (length K+1, aligned with rec) to recall r."""
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan
    if m == 0:
        return series[0]
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return series[m - 1] + f * (series[m] - series[m - 1])


def neighbour_counts(assign, T, K):
    L = assign[T[:, :K_ANS]]
    Nc = np.zeros((len(L), K), np.float32)
    np.add.at(Nc, (np.repeat(np.arange(len(L)), K_ANS), L.ravel()), 1)
    return Nc


def clair_key(Nc, nc, tie):
    """Gate A's clairvoyant order: true neighbours per row, ties by a static key."""
    return Nc.astype(np.float64) / nc[None, :] * 1e3 + tie * 1e-3
