"""Per-partition statistics for the centre-code study: for every query and cluster the exact mean and standard
deviation of the query's scores over the cluster's rows, and how many of the query's true top 10 the cluster holds.
Counts only, nothing timed. The cluster order these feed is replay A's (`../visit-order/hierarchy/layered/scaling.py`):
key mu + 3 sigma, the same number of clusters for every query.

  laion965  the real fit of laion-9.65m (K = 3,107), streamed from the fit's Xs.npy (f16, ~10 GB) in row blocks,
            never loaded whole; 1,000 queries: the 100 test queries (50 image, 50 text) and 900 rows of the learn
            sample (450 image-like, 450 text-like by the modality gap), plus 4,000 other learn rows as a query sample.
  glove | yahoo | laion | sift
            replay A's partitions: faiss k-means as scaling.py runs it (its `kmeans`, imported), clusters of S = 250
            and 1,000 rows on the full set; 1,000 queries: glove the first 1,000 non-zero ANN-Benchmarks test queries
            (as scaling.py), laion the 100 test queries + 900 learn rows (text), yahoo and sift the 100 test queries +
            900 corpus rows held out of the corpus. A further 2,000 held-out rows (or test / learn rows) are the query
            sample. The suite's sift is unit-normalised, so sift runs as angular here (scaling.py ran it as L2).

Writes $CC_CACHE/<name>.npz per partition.   usage: python3 -I stats.py DATASET
"""
import os
import sys

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "4"
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "visit-order", "hierarchy", "layered"))
import scaling  # noqa: E402  (kmeans, curve, at_targets, PSI)

PREP = "/home/joe/code/vexact-data/suite/prep"
FIT = "/home/joe/code/vexact-data/suite/fit"
# per-partition caches (.npz, up to a few hundred MB each); $CC_CACHE, else a directory under $TMPDIR
CACHE = os.environ.get("CC_CACHE") or os.path.join(os.environ.get("TMPDIR", "/tmp"), "centre-codes-cache")
NAMES = dict(glove="glove-100-angular", yahoo="yahoo-minilm-384-normalized", laion="laion-clip-512-normalized",
             sift="sift-128-euclidean")
GLOVE_TEST = os.path.join(CACHE, "glove_test3000.npy")  # ANN-Benchmarks test[:3000], extracted once with h5py
KNN = 10
NQ = 1000
NPROF = 2000
log = scaling.log


def unit(a):
    a = np.asarray(a, dtype=np.float32)
    return a / np.linalg.norm(a, axis=1, keepdims=True)


def save(name, **kw):
    os.makedirs(CACHE, exist_ok=True)
    np.savez(os.path.join(CACHE, name + ".npz"), **kw)
    log("wrote", name)


# ---------------------------------------------------------------- replay A partitions (corpus in memory)

def load_small(ds):
    """X (N x d f32), eval queries Q (NQ x d), their kinds, the query sample Qs, the data sample Xd."""
    p = os.path.join(PREP, NAMES[ds])
    X = np.load(os.path.join(p, "corpus32.npy"))
    Qt = unit(np.load(os.path.join(p, "queries.npy")))
    rng = np.random.default_rng(20261129)
    if ds == "glove":
        T = np.load(GLOVE_TEST)
        T = T[np.linalg.norm(T, axis=1) > 0]
        Q, Qs = unit(T[:NQ]), unit(T[NQ:NQ + NPROF])
    elif ds == "laion":
        L = np.load(os.path.join(p, "learn.npy"), mmap_mode="r")
        Q = np.concatenate([Qt, unit(L[:NQ - len(Qt)])])
        Qs = unit(L[10_000:10_000 + NPROF])
    else:
        hold = rng.choice(len(X), NQ - len(Qt) + NPROF, replace=False)
        keep = np.ones(len(X), bool)
        keep[hold] = False
        Q = np.concatenate([Qt, unit(X[hold[:NQ - len(Qt)]])])
        Qs = unit(X[hold[NQ - len(Qt):]])
        X = np.ascontiguousarray(X[keep])
    Xd = X[rng.choice(len(X), 20_000, replace=False)].copy()
    kinds = np.array(["test"] * len(Qt) + ["extra"] * (len(Q) - len(Qt)))
    return X, Q, kinds, Qs, Xd


def small(ds):
    X, Q, kinds, Qs, Xd = load_small(ds)
    N, d = X.shape
    log(ds, "N", N, "d", d, "queries", len(Q))
    parts = []
    for S in (250, 1000):
        K = max(2, round(N / S))
        t = time.time()
        a = scaling.kmeans(X, K, "angular", 12)
        cnt = np.bincount(a, minlength=K)
        order = np.argsort(a, kind="stable")
        ne = np.flatnonzero(cnt)
        starts = (np.cumsum(cnt) - cnt)[ne]
        C = np.zeros((K, d))
        C[ne] = np.add.reduceat(X[order], starts, axis=0, dtype=np.float64) / cnt[ne, None]
        parts.append(dict(S=S, K=K, a=a, cnt=cnt, order=order, ne=ne, starts=starts, C=C,
                          mu=np.zeros((len(Q), K), np.float32), sd=np.zeros((len(Q), K), np.float32),
                          hits=np.zeros((len(Q), K), np.int16)))
        log(f"partition S={S} K={K} (empty {K - len(ne)}) {time.time() - t:.0f}s")
    top_all = np.zeros((len(Q), KNN), np.int64)
    for q0 in range(0, len(Q), 100):
        Sc = Q[q0:q0 + 100] @ X.T
        top = np.argpartition(-Sc, KNN, axis=1)[:, :KNN]
        top_all[q0:q0 + 100] = top
        for p in parts:
            Ss = Sc[:, p["order"]]
            s1 = np.add.reduceat(Ss, p["starts"], axis=1, dtype=np.float64)
            np.multiply(Ss, Ss, out=Ss)
            s2 = np.add.reduceat(Ss, p["starts"], axis=1, dtype=np.float64)
            n = p["cnt"][p["ne"]]
            mu = s1 / n
            p["mu"][q0:q0 + 100][:, p["ne"]] = mu
            p["sd"][q0:q0 + 100][:, p["ne"]] = np.sqrt(np.maximum(s2 / n - mu * mu, 0))
            h = p["hits"][q0:q0 + 100]
            np.add.at(h, (np.repeat(np.arange(len(top)), KNN), p["a"][top].ravel()), 1)
        log("queries", q0 + 100)
    if ds != "glove":  # the suite's ground truth for the test queries, as a check of the scoring
        order = np.load(os.path.join(PREP, NAMES[ds], "order.npy"), mmap_mode="r")
        if ds in ("yahoo", "sift"):
            log("(test queries' ground truth not checked: held-out rows renumber the corpus)")
        else:
            agree = np.mean([len(set(top_all[i]) & set(order[i, :KNN])) / KNN for i in range(100)])
            log(f"top-10 agreement with the suite's ground truth on the test queries: {agree:.4f}")
    for p in parts:
        save(f"{ds}-S{p['S']}", K=p["K"], cnt=p["cnt"], C=p["C"].astype(np.float32), mu=p["mu"], sd=p["sd"],
             hits=p["hits"], Q=Q, kinds=kinds, Qs=Qs, Xd=Xd, N=N, S=p["S"], fit=False)


# ---------------------------------------------------------------- laion-9.65m, the real fit, streamed

def laion965():
    fit, prep = os.path.join(FIT, "laion-9.65m"), os.path.join(PREP, "laion-9.65m")
    cstart = np.load(os.path.join(fit, "cstart.npy"))
    K = len(cstart) - 1
    cnt = np.diff(cstart)
    mq = np.load(os.path.join(fit, "mq8.npy")).astype(np.float64) * np.load(os.path.join(fit, "msc.npy"))[:, None]
    perm = np.load(os.path.join(fit, "perm.npy"))
    Qt = unit(np.load(os.path.join(prep, "queries.npy")))
    L = np.load(os.path.join(prep, "learn.npy"), mmap_mode="r")
    # the modality gap: learn rows nearer the image test queries' mean than the text ones' are images
    mi, mt = Qt[:50].mean(0), Qt[50:].mean(0)
    Lu = unit(L[:])
    img = (Lu @ mi) > (Lu @ mt)
    ii, tt = np.flatnonzero(img), np.flatnonzero(~img)
    rng = np.random.default_rng(20261129)
    ii, tt = rng.permutation(ii), rng.permutation(tt)
    Q = np.concatenate([Qt, Lu[ii[:450]], Lu[tt[:450]]]).astype(np.float32)
    Qs = np.concatenate([Lu[ii[450:2450]], Lu[tt[450:2450]]]).astype(np.float32)
    kinds = np.array(["image"] * 50 + ["text"] * 50 + ["image"] * 450 + ["text"] * 450)
    del Lu
    nq, n = len(Q), Q.shape[1]
    xs = np.load(os.path.join(fit, "Xs.npy"), mmap_mode="r")
    N, off = xs.shape[0], xs.offset
    assert xs.dtype == np.float16 and xs.shape[1] == n
    del xs
    log("laion-9.65m fit: N", N, "n", n, "K", K, "queries", nq, "(image", int((kinds == "image").sum()), ")")
    cl = np.repeat(np.arange(K), cnt)
    s1 = np.zeros((nq, K))
    s2 = np.zeros((nq, K))
    Csum = np.zeros((K, n))
    best_s = np.full((nq, KNN), -np.inf, np.float32)
    best_i = np.zeros((nq, KNN), np.int64)
    Xd = []
    B = 65536
    buf = bytearray(B * n * 2)
    fd = os.open(os.path.join(fit, "Xs.npy"), os.O_RDONLY)
    t0 = time.time()
    try:
        for r0 in range(0, N, B):
            r1 = min(N, r0 + B)
            nb = (r1 - r0) * n * 2
            pos = off + r0 * n * 2
            mv = memoryview(buf)[:nb]
            got = 0
            while got < nb:
                k = os.preadv(fd, [mv[got:]], pos + got)
                assert k > 0
                got += k
            os.posix_fadvise(fd, pos, nb, os.POSIX_FADV_DONTNEED)  # leave the page cache to the jobs running
            X = np.frombuffer(buf, np.float16, count=(r1 - r0) * n).reshape(r1 - r0, n).astype(np.float32)
            Xd.append(X[::500].copy())
            c = cl[r0:r1]
            idx = np.r_[0, np.flatnonzero(np.diff(c)) + 1]
            cids = c[idx]
            Csum[cids] += np.add.reduceat(X, idx, axis=0, dtype=np.float64)
            S = X @ Q.T  # rows x nq
            # top 10 per query: candidates above the running 10th best
            if r0 == 0:
                top = np.argpartition(-S, KNN, axis=0)[:KNN]
                best_i = top.T + r0
                best_s = np.take_along_axis(S, top, 0).T.copy()
                rr = ()
            else:
                rr, qq = np.nonzero(S > best_s.min(1)[None, :])
            if len(rr):
                cs = np.concatenate([best_s.ravel(), S[rr, qq]])
                ci = np.concatenate([best_i.ravel(), rr + r0])
                cq = np.concatenate([np.repeat(np.arange(nq), KNN), qq])
                o = np.lexsort((-cs, cq))
                cq, cs, ci = cq[o], cs[o], ci[o]
                first = np.searchsorted(cq, np.arange(nq))
                take = (first[:, None] + np.arange(KNN)[None, :]).ravel()
                best_s, best_i = cs[take].reshape(nq, KNN), ci[take].reshape(nq, KNN)
            s1[:, cids] += np.add.reduceat(S, idx, axis=0, dtype=np.float64).T
            np.multiply(S, S, out=S)
            s2[:, cids] += np.add.reduceat(S, idx, axis=0, dtype=np.float64).T
            if (r0 // B) % 16 == 0:
                log(f"rows {r1:,} of {N:,} ({time.time() - t0:.0f}s)")
    finally:
        os.close(fd)
    mu = s1 / cnt
    sd = np.sqrt(np.maximum(s2 / cnt - mu * mu, 0))
    C = Csum / cnt[:, None]
    hits = np.zeros((nq, K), np.int16)
    np.add.at(hits, (np.repeat(np.arange(nq), KNN), cl[best_i].ravel()), 1)
    order = np.load(os.path.join(prep, "order.npy"), mmap_mode="r")
    ent = perm[best_i[:100]]
    agree = np.mean([len(set(ent[i]) & set(order[i, :KNN])) / KNN for i in range(100)])
    log(f"top-10 agreement with the suite's ground truth on the test queries: {agree:.4f}")
    log(f"stored int8 centres against the exact means: max |q.(mq - m)| {np.abs(Q[:100] @ (mq - C).T).max():.2e}")
    save("laion965", K=K, cnt=cnt, C=C.astype(np.float32), Mq=mq.astype(np.float32), mu=mu.astype(np.float32),
         sd=sd.astype(np.float32), hits=hits, Q=Q, kinds=kinds, Qs=Qs, Xd=np.concatenate(Xd), N=N, S=0, fit=True)


if __name__ == "__main__":
    ds = sys.argv[1]
    if ds == "laion965":
        laion965()
    else:
        small(ds)
