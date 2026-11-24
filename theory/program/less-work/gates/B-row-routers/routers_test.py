#!/usr/bin/env python3
"""routers_test.py: a portable test of "rows as routers" (less-work proposal 05, Direction 1) on any corpus.

WHAT IT TESTS
  A partition index splits the rows into k-means clusters and reads whole clusters in an order computed from the
  centres alone (the static order). The proposal: each row also stores a short list naming the clusters that hold its
  own J nearest rows; when the reader holds good rows, it reads the clusters their lists name next. This script
  measures, at k = 10:
    1. the coverage test (proposal 05, section 1.7, item 1): for the first true answer row x the static order reaches,
       the share of the answer's rows outside x's cluster whose cluster is named by x's list, against the share in the
       same number of further static clusters. Bar: list/static >= 1.3 at J = 8 and J = 32 (in-distribution queries
       of two of three datasets).
    2. replays: rows read, clusters read, centres scored and list lookups to mean recall 0.90 / 0.95 / 0.99 for
         static  clusters by mu_c (= q . mean of the cluster) and by mu_c + psi sigma_c(q), psi in a grid;
                 "static best" is the best psi at each target;
         oracle  the list policy below, following only rows of the running best 10 that are true answers;
         list    the causal list policy (below), with the running best 10 as the followed rows;
         clair   clairvoyant: clusters by N_c / n_c (N_c the count of true answers in c).
       Bar: static best / list >= 1.25 in rows at recall 0.95 on each of three k-means seeds (1,000 queries).
    3. a reference-reader timing of each arm (see TIMING).

  THE CAUSAL LIST POLICY ("list", default parameters J = 32, m = 10, vmin = 1, E = all):
    The reader keeps the running best k rows R of the clusters read so far (exact scores). Each row among the best m
    of R is "followed": its stored list is looked up once (one lookup, counted) and casts, for every unread cluster c,
    a vote equal to the number of its J nearest rows that lie in c (only clusters other than its own; with E set, only
    its E most-named clusters). When a row leaves the best m its votes are withdrawn. Next read: the unread cluster
    with most votes if that is >= vmin (ties broken by static rank), else the next unread cluster of the static order
    (mu_c + psi* sigma_c, psi* the best static psi at recall 0.95 on the same partition).

  AN IDEALISED READER: whole clusters are read with exact float32 scores; sigma_c(q) is the exact spread of the
  cluster's scores; recall is read off the curve "the same number of clusters for every query" (mean recall and mean
  rows after j clusters, interpolated). It is not the library's reader: no codes, no levels, no stop rule. After a
  query's recall reaches 1 its remaining reads are taken in static order (only the row count after that point is
  affected).

  NEIGHBOUR LISTS AT SCALE: an exact list for every row costs N^2 n. The script computes lists only for the rows the
  readers actually follow, lazily and cached: it replays with the lists it has, collects the rows whose list was
  missing, computes them in one batch, and replays the affected queries again until no list is missing (the final
  replay is exact). --list-source local:P instead searches only the row's own and its P-1 nearest clusters (by centre)
  of the partition, the cheap build of proposal 05 section 1.4.

  TIMING: for each partition of seed 0 the script builds a cluster-contiguous copy of the corpus and runs a reference
  reader (python + numpy, one thread): score all centres, then read clusters (rows @ q, merge the best k) in each arm's
  order for the number of clusters that arm needs for each recall target, list arms looking up and voting live.
  Arms interleaved, >= 3 passes; it reports each arm's time over the static-best arm's, median and spread over passes.
  This is a reference reader, NOT the library: python overhead per cluster is comparable to a cluster's arithmetic.

COST (measured here on one 2.1 GHz core, yahoo 677k x 384, 1,000 queries, 3 seeds at 2,000 rows a cluster: 13 min
  wall on a shared core, under 2 GB resident with --mem-gb 1.5). The terms: k-means about 45 s a seed at 1M x 384;
  the scoring pass about 1 min per 1,000 queries per 1M rows; exact lists about 20 ms a row at 677k x 384 (40 ms at
  1M x 512), for about 10k rows (the answers) plus 2k to 6k rows a seed and query kind; replays 1 to 6 min a seed.
  At 1M x 512 with two query kinds: about 1 to 1.5 hours. At 10M x 512: k-means about 10 min a seed, scoring about
  10 min per 1,000 queries, exact lists about 0.4 s a row, so 6 to 8 hours for two kinds and three seeds
  (--list-source local:8 cuts that to minutes but changes the lists: see the gate's RESULTS.md, item 6); disk
  per partition and kind 1,000 x K x 10 x 8 bytes (400 MB at K = 5,000) plus a normalised copy of the corpus;
  RAM about --mem-gb plus, for the timing, one cluster-contiguous float32 copy of the corpus (skip with --no-timing).
  A --work directory belongs to one set of queries per label: do not reuse it with other queries.

EXAMPLE (the bench suite's prep layout: corpus32.npy, queries.npy, order*.npy holding entity ids by similarity)
  python3 routers_test.py --corpus DATA/prep/laion/corpus32.npy \\
      --queries text=DATA/prep/laion/queries.npy --truth text=DATA/prep/laion/order.npy \\
      --queries image=qi.npy --per-cluster 2000 --seeds 3 --out out_laion --threads 1 --mem-gb 8
  (--truth is used only without --rows; with --rows the truth is recomputed on the subsample.)

numpy required. faiss is not needed: truth and lists are computed with numpy matrix products in chunks. Written for the LIMINAL theory
program, gate B, 24 November 2026.
"""
import argparse, csv, json, math, os, sys, time


def _threads_arg():
    for i, a in enumerate(sys.argv):
        if a == "--threads" and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
        if a.startswith("--threads="):
            return a.split("=", 1)[1]
    return "1"


if __name__ == "__main__":  # BLAS reads these when numpy is imported
    for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(_v, _threads_arg())
import numpy as np

try:
    import faiss  # noqa: F401
except Exception:
    faiss = None

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:8.1f}s]", *a, flush=True)


# ----------------------------------------------------------------------------------------------------------------
# the library's k-means (crates/liminal/tools/core.py `kmeans`, verbatim), fitted on a 200,000-row sample as fit.py
def kmeans(S, K, rng, iters=12):
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = np.concatenate([(S[i:i + 50_000] @ C.T).argmax(1) for i in range(0, len(S), 50_000)])
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


def erfc_np(x):
    try:
        from scipy.special import erfc
        return erfc(x)
    except Exception:  # Abramowitz and Stegun 7.1.26
        x = np.asarray(x, dtype=np.float64); s = np.sign(x); z = np.abs(x)
        t = 1.0 / (1.0 + 0.3275911 * z)
        y = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))))
        e = y * np.exp(-z * z)
        return np.where(s >= 0, e, 2.0 - e)


# ----------------------------------------------------------------------------------------------------------------
class Corpus:
    """Unit rows, memory-mapped; chunk(i0, i1) returns float32."""

    def __init__(self, X, mem_gb=4.0):
        self.X = X
        self.N, self.n = X.shape
        self.mem = mem_gb * 2 ** 30
        self.crow = max(10_000, int(self.mem / 8 / (self.n * 4)))

    def chunk(self, i0, i1):
        return np.asarray(self.X[i0:i1], dtype=np.float32)

    def rows(self, ids):
        ids = np.asarray(ids)
        o = np.argsort(ids)
        out = np.empty((len(ids), self.n), np.float32)
        out[o] = np.asarray(self.X[ids[o]], dtype=np.float32)
        return out


def prepare_corpus(path, rows, seed, out, mem_gb):
    X0 = np.load(path, mmap_mode="r")
    N0, n = X0.shape
    if rows and rows < N0:
        if seed is None or seed < 0:
            sel = np.arange(rows)
        else:
            # nested: the first `rows` of one seeded permutation, so smaller N are subsets of larger
            sel = np.sort(np.random.default_rng(seed).permutation(N0)[:rows])
    else:
        sel = None
    N = len(sel) if sel is not None else N0
    dt = np.float16 if X0.dtype == np.float16 else np.float32
    fn = os.path.join(out, "corpus_unit.npy")
    if os.path.exists(fn) and os.path.exists(fn + ".done"):
        return Corpus(np.load(fn, mmap_mode="r"), mem_gb), sel
    Y = np.lib.format.open_memmap(fn, mode="w+", dtype=dt, shape=(N, n))
    step = max(10_000, int(mem_gb * 2 ** 30 / 8 / (n * 4)))
    for i in range(0, N, step):
        ids = sel[i:i + step] if sel is not None else slice(i, min(N, i + step))
        a = np.asarray(X0[ids], dtype=np.float64)
        nr = np.linalg.norm(a, axis=1, keepdims=True)
        Y[i:i + a.shape[0]] = (a / np.where(nr == 0, 1, nr)).astype(dt)
    Y.flush(); del Y
    open(fn + ".done", "w").close()
    log("corpus", N, "x", n, "normalised to", fn)
    return Corpus(np.load(fn, mmap_mode="r"), mem_gb), sel


# ----------------------------------------------------------------------------------------------------------------
class Partition:
    def __init__(self, C, assign, name):
        self.name = name
        self.C = np.ascontiguousarray(C, dtype=np.float32)
        self.assign = np.asarray(assign, dtype=np.int32)
        self.K = len(self.C)
        self.n_c = np.bincount(self.assign, minlength=self.K)
        self.perm = np.argsort(self.assign, kind="stable").astype(np.int64)
        self.start = np.concatenate([[0], np.cumsum(self.n_c)])
        W = max(16, int(1.5 * len(self.assign) / self.K))
        self.W = W
        pidx, pcl = [], []
        for c in range(self.K):
            for s in range(self.start[c], self.start[c + 1], W):
                e = min(s + W, self.start[c + 1])
                row = np.full(W, -1, np.int64); row[:e - s] = np.arange(s, e)
                pidx.append(row); pcl.append(c)
        self.pidx = np.array(pidx)
        self.pcl = np.array(pcl)
        mp = np.bincount(self.pcl, minlength=self.K).max()
        kp = np.full((self.K, mp), len(self.pidx), np.int64)  # index of a dummy piece
        first = np.searchsorted(self.pcl, np.arange(self.K))
        for c in range(self.K):
            cnt = (self.pcl == c).sum()
            kp[c, :cnt] = first[c] + np.arange(cnt)
        self.kp = kp

    def cluster_top(self, s, m):
        """Per cluster: the m best rows (ids, scores) of score vector s; ids -1 and scores -inf where fewer."""
        N = len(s)
        ss = np.empty(N + 1, np.float32); ss[:N] = s[self.perm]; ss[N] = -np.inf
        V = ss[self.pidx]                                   # pieces x W (pad -> -inf via index -1 = N)
        mm = min(m, self.W)
        part = np.argpartition(-V, mm - 1, axis=1)[:, :mm]
        pv = np.take_along_axis(V, part, 1)
        pp = np.take_along_axis(self.pidx, part, 1)
        pv = np.vstack([pv, np.full((1, mm), -np.inf, np.float32)])
        pp = np.vstack([pp, np.full((1, mm), -1, np.int64)])
        cv = pv[self.kp].reshape(self.K, -1)
        cp = pp[self.kp].reshape(self.K, -1)
        if cv.shape[1] > m:
            o = np.argpartition(-cv, m - 1, axis=1)[:, :m]
            cv = np.take_along_axis(cv, o, 1); cp = np.take_along_axis(cp, o, 1)
        o = np.argsort(-cv, axis=1)
        cv = np.take_along_axis(cv, o, 1); cp = np.take_along_axis(cp, o, 1)
        ids = np.where(cp >= 0, self.perm[np.maximum(cp, 0)], -1).astype(np.int32)
        if ids.shape[1] < m:
            ids = np.hstack([ids, np.full((self.K, m - ids.shape[1]), -1, np.int32)])
            cv = np.hstack([cv, np.full((self.K, m - cv.shape[1]), -np.inf, np.float32)])
        return ids, cv.astype(np.float32)


def fit_partition(corpus, pc, seed, threads=1):
    """As the build (fit.py): K = round(N / pc), k-means on a 200,000-row sample, rng seeded 1000 pc + seed."""
    N = corpus.N
    rng = np.random.default_rng(1000 * pc + seed)
    K = max(1, round(N / pc))
    pick = rng.choice(N, min(N, 200_000), replace=False)
    sub = corpus.rows(pick)
    C = kmeans(sub, K, rng)
    assign = np.empty(N, np.int32)
    for i in range(0, N, corpus.crow):
        assign[i:i + corpus.crow] = (corpus.chunk(i, min(N, i + corpus.crow)) @ C.T).argmax(1)
    keep = np.unique(assign)
    remap = -np.ones(K, np.int64); remap[keep] = np.arange(len(keep))
    return C[keep], remap[assign].astype(np.int32)


# ----------------------------------------------------------------------------------------------------------------
def scoring_pass(corpus, Q, parts, work, tag, m=10, truth_depth=100, mem_gb=4.0):
    """One pass over the corpus per query batch. Writes, per partition, mu, sd (Q x K) and the m best rows of every
    cluster (Q x K x m ids and scores); returns the truth (Q x truth_depth ids, scores)."""
    nq, N = len(Q), corpus.N
    files = {}
    for p in parts:
        base = os.path.join(work, f"{tag}_{p.name}")
        if os.path.exists(base + ".done"):
            files[p.name] = None
            continue
        files[p.name] = dict(
            mu=np.lib.format.open_memmap(base + "_mu.npy", "w+", np.float32, (nq, p.K)),
            sd=np.lib.format.open_memmap(base + "_sd.npy", "w+", np.float32, (nq, p.K)),
            tid=np.lib.format.open_memmap(base + "_tid.npy", "w+", np.int32, (nq, p.K, m)),
            tsc=np.lib.format.open_memmap(base + "_tsc.npy", "w+", np.float32, (nq, p.K, m)))
    tfile = os.path.join(work, f"{tag}_truth.npz")
    if all(v is None for v in files.values()) and os.path.exists(tfile):
        t = np.load(tfile)
        return t["ids"], t["scores"]
    B = max(1, min(nq, int(mem_gb * 2 ** 30 / 3 / (N * 4))))
    tids = np.empty((nq, truth_depth), np.int32); tscs = np.empty((nq, truth_depth), np.float32)
    S = np.empty((B, N), np.float32)
    for b0 in range(0, nq, B):
        Qb = np.ascontiguousarray(Q[b0:b0 + B], dtype=np.float32)
        nb = len(Qb)
        for i in range(0, N, corpus.crow):
            i1 = min(N, i + corpus.crow)
            S[:nb, i:i1] = Qb @ corpus.chunk(i, i1).T
        for j in range(nb):
            s = S[j]
            t = np.argpartition(-s, truth_depth)[:truth_depth]
            t = t[np.argsort(-s[t])]
            tids[b0 + j] = t; tscs[b0 + j] = s[t]
            for p in parts:
                f = files[p.name]
                if f is None:
                    continue
                cnt = p.n_c
                su = np.bincount(p.assign, weights=s, minlength=p.K)
                sq = np.bincount(p.assign, weights=s.astype(np.float64) ** 2, minlength=p.K)
                mu = su / np.maximum(cnt, 1)
                f["mu"][b0 + j] = mu
                f["sd"][b0 + j] = np.sqrt(np.maximum(sq / np.maximum(cnt, 1) - mu * mu, 1e-12))
                ids, sc = p.cluster_top(s, m)
                f["tid"][b0 + j] = ids; f["tsc"][b0 + j] = sc
        log(f"scoring {tag}: {min(nq, b0 + B)}/{nq} queries")
    for p in parts:
        f = files[p.name]
        if f is not None:
            for v in f.values():
                v.flush()
            open(os.path.join(work, f"{tag}_{p.name}.done"), "w").close()
    np.savez(tfile, ids=tids, scores=tscs)
    return tids, tscs


def load_scored(work, tag, p):
    base = os.path.join(work, f"{tag}_{p.name}")
    return (np.load(base + "_mu.npy", mmap_mode="r"), np.load(base + "_sd.npy", mmap_mode="r"),
            np.load(base + "_tid.npy", mmap_mode="r"), np.load(base + "_tsc.npy", mmap_mode="r"))


# ----------------------------------------------------------------------------------------------------------------
class Neighbours:
    """J nearest rows (other than itself) of rows, computed lazily and cached; exact by brute force over the corpus,
    or 'local:P' within the row's P nearest clusters of a given partition."""

    def __init__(self, corpus, J=32, path=None):
        self.c, self.J, self.path = corpus, J, path
        self.nb = {}
        if path and os.path.exists(path):
            z = np.load(path)
            for r, row in zip(z["rows"], z["nbr"]):
                self.nb[int(r)] = row[:J]

    def add(self, rows, nbr):
        for r, row in zip(rows, nbr):
            self.nb[int(r)] = np.asarray(row[:self.J], np.int32)

    def save(self):
        if self.path and self.nb:
            r = np.array(sorted(self.nb), np.int64)
            np.savez(self.path, rows=r, nbr=np.stack([self.nb[int(x)] for x in r]))

    def compute(self, rows, batch=512):
        rows = np.array(sorted(set(int(r) for r in rows) - set(self.nb)), np.int64)
        if not len(rows):
            return 0
        t = time.time()
        N, J = self.c.N, self.J
        for b in range(0, len(rows), batch):
            rb = rows[b:b + batch]
            V = self.c.rows(rb)
            best_s = np.full((len(rb), J + 1), -np.inf, np.float32)
            best_i = np.full((len(rb), J + 1), -1, np.int64)
            step = max(10_000, int(self.c.mem / 16 / (4 * max(len(rb), 1))))
            for i in range(0, N, step):
                i1 = min(N, i + step)
                Sx = V @ self.c.chunk(i, i1).T
                o = np.argpartition(-Sx, J, axis=1)[:, :J + 1]
                cs = np.concatenate([best_s, np.take_along_axis(Sx, o, 1)], 1)
                ci = np.concatenate([best_i, o + i], 1)
                del Sx
                o = np.argpartition(-cs, J, axis=1)[:, :J + 1]
                best_s = np.take_along_axis(cs, o, 1); best_i = np.take_along_axis(ci, o, 1)
            o = np.argsort(-best_s, 1)
            best_i = np.take_along_axis(best_i, o, 1)
            for r, row in zip(rb, best_i):
                row = row[row != r][:J]
                self.nb[int(r)] = row.astype(np.int32)
        log(f"exact neighbour lists for {len(rows)} rows in {time.time() - t:.0f}s")
        return len(rows)

    def compute_local(self, rows, part, P):
        """Neighbours restricted to the P clusters whose centres score highest against the row."""
        rows = np.array(sorted(set(int(r) for r in rows) - set(self.nb)), np.int64)
        if not len(rows):
            return 0
        V = self.c.rows(rows)
        cl = np.argsort(-(V @ part.C.T), axis=1)[:, :P]
        for r, v, cs in zip(rows, V, cl):
            cand = np.concatenate([part.perm[part.start[c]:part.start[c + 1]] for c in cs])
            sc = self.c.rows(cand) @ v
            sc[cand == r] = -np.inf
            o = np.argsort(-sc)[:self.J]
            self.nb[int(r)] = cand[o].astype(np.int32)
        return len(rows)


class ListView:
    """A partition's view of the neighbour lists: foreign clusters of a row's J nearest rows, with counts."""

    def __init__(self, nbrs, part, J, E=None):
        self.nbrs, self.p, self.J, self.E = nbrs, part, J, E
        self.cache = {}

    def get(self, x):
        v = self.cache.get(x)
        if v is not None:
            return v
        nb = self.nbrs.nb.get(x)
        if nb is None:
            return None
        cl = self.p.assign[nb[:self.J]]
        own = self.p.assign[x]
        u, cnt = np.unique(cl[cl != own], return_counts=True)
        o = np.argsort(-cnt, kind="stable")
        if self.E:
            o = o[:self.E]
        v = list(zip(u[o].tolist(), cnt[o].tolist()))
        self.cache[x] = v
        return v


# ----------------------------------------------------------------------------------------------------------------
def static_shares(mu, sd, n_c, k):
    """chapter 6, section 6.10: n_c Phibar((t - mu_c)/sd_c), t chosen so the shares sum to k; per query."""
    mu = np.asarray(mu, np.float64); sd = np.maximum(np.asarray(sd, np.float64), 1e-9)
    lo = mu.min(1) - 1; hi = (mu + 10 * sd).max(1)
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        v = (n_c * 0.5 * erfc_np((mid[:, None] - mu) / sd / math.sqrt(2))).sum(1)
        lo = np.where(v > k, mid, lo); hi = np.where(v > k, hi, mid)
    v = n_c * 0.5 * erfc_np(((0.5 * (lo + hi))[:, None] - mu) / sd / math.sqrt(2))
    return v / np.maximum(v.sum(1, keepdims=True), 1e-300)


def replay_list(pol, order, rank, tid, tsc, Nc, k, truthset, view, sh=None, n_c=None):
    """One query, one list policy. Returns (sequence of clusters until recall 1, lookups after each, missing rows,
    followed rows)."""
    K = len(order)
    m, vmin, oracle, alt, beta = pol["m"], pol["vmin"], pol["oracle"], pol["alt"], pol.get("beta")
    read = bytearray(K)
    R = []
    F = set(); looked = set(); missing = set()
    contrib = {}
    votes = {}
    ptr = 0
    seq, lk = [], []
    got, total = 0, int(Nc.sum())
    vv = np.zeros(K) if beta is not None else None
    for step in range(K):
        c = -1
        if beta is not None:
            s = vv.sum()
            if s > 0:
                val = (sh + beta * vv / s) / n_c
                val[np.frombuffer(bytes(read), np.uint8).astype(bool)] = -1.0
                c = int(np.argmax(val))
        elif votes and (not alt or step % 2 == 1):
            bv, bc, br = -1, -1, K
            for cc, v in votes.items():
                if v > bv or (v == bv and rank[cc] < br):
                    bv, bc, br = v, cc, rank[cc]
            if bv >= vmin:
                c = bc
        if c < 0:
            while read[order[ptr]]:
                ptr += 1
            c = int(order[ptr])
        read[c] = 1
        seq.append(c)
        votes.pop(c, None)
        if vv is not None:
            vv[c] = 0.0
        got += int(Nc[c])
        sc = tsc[c]
        if len(R) < k or sc[0] > R[-1][0]:
            ids = tid[c]
            R = sorted(R + [(float(a), int(b)) for a, b in zip(sc, ids) if b >= 0], reverse=True)[:k]
            newF = [x for _, x in R[:m]]
            if oracle:
                newF = [x for x in newF if x in truthset]
            newF = set(newF)
            for x in F - newF:
                for cc, n in contrib.pop(x, ()):
                    if not read[cc]:
                        if vv is not None:
                            vv[cc] -= n
                        else:
                            v = votes.get(cc, 0) - n
                            if v > 0:
                                votes[cc] = v
                            else:
                                votes.pop(cc, None)
            for x in newF - F:
                if x not in looked:
                    looked.add(x)
                lst = view.get(x)
                if lst is None:
                    missing.add(x); continue
                ad = [(cc, n) for cc, n in lst if not read[cc]]
                contrib[x] = ad
                for cc, n in ad:
                    if vv is not None:
                        vv[cc] += n
                    else:
                        votes[cc] = votes.get(cc, 0) + n
            F = newF
        lk.append(len(looked))
        if got >= total:
            break
    return seq, lk, missing, looked


class Curve:
    """Mean recall, rows, clusters and lookups after j clusters, over queries."""

    def __init__(self, K):
        self.rec = np.zeros(K); self.rows = np.zeros(K); self.lk = np.zeros(K); self.q = 0

    def add(self, rec, rows, lk):
        self.rec += rec; self.rows += rows; self.lk += lk; self.q += 1

    def at(self, r):
        mr, mw, ml = self.rec / self.q, self.rows / self.q, self.lk / self.q
        j = int(np.argmax(mr >= r - 1e-12))
        if mr[j] < r - 1e-12:
            return dict(rows=np.nan, clusters=np.nan, lookups=np.nan)
        if j == 0:
            return dict(rows=mw[0], clusters=1.0, lookups=ml[0])
        f = (r - mr[j - 1]) / (mr[j] - mr[j - 1])
        return dict(rows=mw[j - 1] + f * (mw[j] - mw[j - 1]), clusters=j + f, lookups=ml[j - 1] + f * (ml[j] - ml[j - 1]))


def full_curve(seq, lk, order, n_c, Nc, k):
    """Extend a sequence that stopped at recall 1 by the unread clusters in static order."""
    K = len(order)
    if len(seq) < K:
        r = np.zeros(K, bool); r[seq] = True
        rest = order[~r[order]]
        seq = np.concatenate([np.asarray(seq, np.int64), rest])
        lk = np.concatenate([lk, np.full(K - len(lk), lk[-1] if len(lk) else 0)])
    seq = np.asarray(seq)
    return np.cumsum(Nc[seq]) / k, np.cumsum(n_c[seq]), np.asarray(lk, float), seq


DEFAULT_PSI = (0.0, 1.0, 2.0, 3.0, 4.0, 6.0)


def list_policies(Js, main=None, extra=False):
    pols = []
    for J in Js:
        pols.append(dict(name=f"oracle_J{J}", J=J, E=None, m=10, vmin=1, oracle=True, alt=False))
        pols.append(dict(name=f"list_J{J}", J=J, E=None, m=10, vmin=1, oracle=False, alt=False))
    if extra:
        J = max(Js)
        for nm, kw in (("v2", dict(vmin=2)), ("v3", dict(vmin=3)), ("m1", dict(m=1)), ("m3", dict(m=3)),
                       ("E2", dict(E=2)), ("alt", dict(alt=True)), ("mixb1", dict(beta=1.0)),
                       ("mixb3", dict(beta=3.0))):
            p = dict(name=f"list_J{J}_{nm}", J=J, E=None, m=10, vmin=1, oracle=False, alt=False)
            p.update(kw); pols.append(p)
        p = dict(name="list_J8_E2", J=8, E=2, m=10, vmin=1, oracle=False, alt=False); pols.append(p)
    return pols


def run_replays(part, mu, sd, tid, tsc, truth, k, nbrs, pols, psis=DEFAULT_PSI, targets=(0.9, 0.95, 0.99),
                compute_missing=None, qsel=None, log_every=0):
    """All arms for one (query kind, partition). Returns {arm: {target: dict}} and per-arm info."""
    nq = len(truth) if qsel is None else len(qsel)
    qs = np.arange(len(truth)) if qsel is None else np.asarray(qsel)
    K, n_c = part.K, part.n_c
    mu = np.asarray(mu[qs], np.float64); sd = np.asarray(sd[qs], np.float64)
    tr = truth[qs, :k]
    Nc = np.zeros((nq, K), np.int32)
    for i in range(nq):
        np.add.at(Nc[i], part.assign[tr[i]], 1)
    out, info = {}, {}
    # static and clairvoyant, vectorised
    orders = {}
    for psi in psis:
        order = np.argsort(-(mu + psi * sd), axis=1, kind="stable")
        rec = np.cumsum(np.take_along_axis(Nc, order, 1), 1) / k
        rows = np.cumsum(n_c[order], 1)
        cv = Curve(K); cv.rec = rec.sum(0); cv.rows = rows.sum(0).astype(float); cv.q = nq
        out[f"static_psi{psi:g}"] = {t: cv.at(t) for t in targets}
        orders[psi] = order
    best = min(psis, key=lambda p: (np.nan_to_num(out[f"static_psi{p:g}"][0.95]["rows"], nan=1e18)))
    out["static_best"] = {}
    for t in targets:
        bp = min(psis, key=lambda p: np.nan_to_num(out[f"static_psi{p:g}"][t]["rows"], nan=1e18))
        out["static_best"][t] = dict(out[f"static_psi{bp:g}"][t]); out["static_best"][t]["psi"] = bp
    out["static_mu"] = out["static_psi0"]
    info["psi_star"] = best
    order0 = orders[best]
    key = Nc / n_c + 1e-9 * (mu + best * sd) / 10
    order = np.argsort(-key, axis=1, kind="stable")
    rec = np.cumsum(np.take_along_axis(Nc, order, 1), 1) / k
    cv = Curve(K); cv.rec = rec.sum(0); cv.rows = np.cumsum(n_c[order], 1).sum(0).astype(float); cv.q = nq
    out["clair"] = {t: cv.at(t) for t in targets}
    info["footprint"] = float((Nc > 0).sum(1).mean())
    info["kappa_co"] = float((Nc * (Nc - 1)).sum(1).mean() / (k * (k - 1)))
    rank = np.argsort(order0, axis=1)
    # list arms, iterated until no list is missing
    views = {}
    sh = None
    for pol in pols:
        vk = (pol["J"], pol["E"])
        if vk not in views:
            views[vk] = ListView(nbrs, part, pol["J"], pol["E"])
        if pol.get("beta") is not None and sh is None:
            sh = static_shares(mu, sd, n_c, k)
    tsets = [set(map(int, tr[i])) for i in range(nq)]
    results = {p["name"]: [None] * nq for p in pols}
    todo = {p["name"]: list(range(nq)) for p in pols}
    rounds = 0
    while True:
        miss_all = set()
        for pol in pols:
            view = views[(pol["J"], pol["E"])]
            again = []
            for i in todo[pol["name"]]:
                qi = qs[i]
                seq, lk, miss, looked = replay_list(pol, order0[i], rank[i], tid[qi], tsc[qi], Nc[i], k, tsets[i],
                                                    view, None if sh is None else sh[i], n_c)
                results[pol["name"]][i] = (seq, lk)
                if miss:
                    miss_all |= miss; again.append(i)
            todo[pol["name"]] = again
        rounds += 1
        if not miss_all:
            break
        if compute_missing is None:
            raise RuntimeError("lists missing and no way to compute them")
        compute_missing(miss_all)
        for v in views.values():
            v.cache.clear()
    info["list_rounds"] = rounds
    for pol in pols:
        cv = Curve(K)
        for i in range(nq):
            seq, lk = results[pol["name"]][i]
            rec, rows, lkf, _ = full_curve(seq, lk, order0[i], n_c, Nc[i], k)
            cv.add(rec, rows, lkf)
        out[pol["name"]] = {t: cv.at(t) for t in targets}
    info["Nc"] = Nc
    info["order0"] = order0
    return out, info


def coverage(part, mu, sd, psi, truth, k, nbrs, Js=(8, 16, 32)):
    """Section 1.7 item 1. Returns {J: (mean clusters named, list coverage, static coverage, queries counted)}."""
    nq = len(truth)
    mu = np.asarray(mu, np.float64); sd = np.asarray(sd, np.float64)
    order = np.argsort(-(mu + psi * sd), axis=1, kind="stable")
    rank = np.argsort(order, axis=1)
    res = {J: ([], [], []) for J in Js}
    for i in range(nq):
        rows = truth[i, :k]
        cl = part.assign[rows]
        x = int(rows[int(np.argmin(rank[i][cl]))])
        cx = part.assign[x]
        others = cl[cl != cx]
        if not len(others):
            continue
        nb = nbrs.nb[x]
        for J in Js:
            named = set(part.assign[nb[:J]].tolist()) - {int(cx)}
            f = len(named)
            res[J][0].append(f)
            res[J][1].append(np.mean([c in named for c in others]))
            res[J][2].append(np.mean(rank[i][others] <= rank[i][cx] + f))
    return {J: (float(np.mean(a)), float(np.mean(b)), float(np.mean(c)), len(a)) for J, (a, b, c) in res.items()}


# ----------------------------------------------------------------------------------------------------------------
def timing(corpus, part, Q, mu, sd, truth, k, nbrs, arms, passes=3, nq=200, work=None):
    """Reference reader. arms: {name: (policy dict or None for a static order by psi, psi or 'clair', nclusters)}.
    Returns {arm: list of per-pass seconds}."""
    # a cluster-contiguous copy in the corpus's dtype: in RAM below 1/4 of --mem-gb, else memory-mapped on disk
    dt = corpus.X.dtype
    if corpus.N * corpus.n * dt.itemsize < corpus.mem / 4 or not work:
        X = np.empty((corpus.N, corpus.n), dt)
    else:
        X = np.lib.format.open_memmap(os.path.join(work, f"sorted_{part.name}.npy"), "w+", dt, (corpus.N, corpus.n))
    for c0 in range(0, corpus.N, corpus.crow):
        ids = part.perm[c0:c0 + corpus.crow]
        X[c0:c0 + len(ids)] = corpus.rows(ids).astype(dt)
    if dt != np.float32 and not isinstance(X, np.memmap):
        X = X.astype(np.float32)
    st = part.start
    qs = np.arange(min(nq, len(Q)))
    lists = {}
    for nm, (pol, psi, ncl) in arms.items():
        if pol is not None:
            view = ListView(nbrs, part, pol["J"], pol["E"])
            lists[nm] = {x: view.get(x) for x in nbrs.nb}
    times = {nm: [] for nm in arms}
    names = list(arms)
    for p in range(passes):
        for nm in (names if p % 2 == 0 else names[::-1]):
            pol, psi, ncl = arms[nm]
            L = lists.get(nm)
            t = time.perf_counter()
            for i in qs:
                q = Q[i]
                cs = part.C @ q  # centres scored
                if psi == "clair":
                    Nc = np.bincount(part.assign[truth[i, :k]], minlength=part.K)
                    order = np.argsort(-(Nc / part.n_c + 1e-9 * cs))
                else:
                    order = np.argsort(-(mu[i] + psi * sd[i]))
                if pol is None:
                    best = np.full(k, -np.inf, np.float32); bid = np.zeros(k, np.int64)
                    for c in order[:ncl]:
                        s = np.asarray(X[st[c]:st[c + 1]], np.float32) @ q
                        cs2 = np.concatenate([best, s]); ci = np.concatenate([bid, np.arange(st[c], st[c + 1])])
                        o = np.argpartition(-cs2, k - 1)[:k]; best, bid = cs2[o], ci[o]
                    continue
                rank = np.empty(part.K, np.int64); rank[order] = np.arange(part.K)
                read = bytearray(part.K); votes = {}; F = set(); contrib = {}; ptr = 0
                best = np.full(k, -np.inf, np.float32); bid = np.zeros(k, np.int64)
                tset = set(map(int, truth[i, :k])) if pol["oracle"] else None
                for step in range(ncl):
                    c = -1
                    if votes:
                        bv, bc, br = -1, -1, part.K
                        for cc, v in votes.items():
                            if v > bv or (v == bv and rank[cc] < br):
                                bv, bc, br = v, cc, rank[cc]
                        if bv >= pol["vmin"]:
                            c = bc
                    if c < 0:
                        while read[order[ptr]]:
                            ptr += 1
                        c = int(order[ptr])
                    read[c] = 1; votes.pop(c, None)
                    s = np.asarray(X[st[c]:st[c + 1]], np.float32) @ q
                    if s.max() > best.min():
                        cs2 = np.concatenate([best, s]); ci = np.concatenate([bid, np.arange(st[c], st[c + 1])])
                        o = np.argpartition(-cs2, k - 1)[:k]; best, bid = cs2[o], ci[o]
                        oo = np.argsort(-best)[:pol["m"]]
                        newF = set(int(part.perm[bid[j]]) for j in oo if best[j] > -np.inf)
                        if tset is not None:
                            newF &= tset
                        for x in F - newF:
                            for cc, n in contrib.pop(x, ()):
                                if cc in votes:
                                    v = votes[cc] - n
                                    if v > 0:
                                        votes[cc] = v
                                    else:
                                        del votes[cc]
                        for x in newF - F:
                            lst = L.get(x) or ()
                            ad = [(cc, n) for cc, n in lst if not read[cc]]
                            contrib[x] = ad
                            for cc, n in ad:
                                votes[cc] = votes.get(cc, 0) + n
                        F = newF
            times[nm].append(time.perf_counter() - t)
    del X
    return times


# ----------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--queries", action="append", required=True, help="label=path.npy (repeatable)")
    ap.add_argument("--truth", action="append", default=[], help="label=path.npy: ids of the best rows (rows x >=k)")
    ap.add_argument("--rows", type=int, default=0, help="use N rows: a prefix, or a subsample with --rows-seed")
    ap.add_argument("--rows-seed", type=int, default=-1, help="seed of the row subsample (-1: prefix)")
    ap.add_argument("--per-cluster", type=int, action="append", default=[])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--list-len", default="8,16,32")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--mem-gb", type=float, default=4.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--nq", type=int, default=1000, help="queries per kind (first nq)")
    ap.add_argument("--list-source", default="exact", help="exact, or local:P")
    ap.add_argument("--variants", action="store_true", help="also the policy variants (vmin, m, E, alt, mix)")
    ap.add_argument("--vmin", type=int, default=1); ap.add_argument("--m", type=int, default=10)
    ap.add_argument("--E", type=int, default=0, help="keep only a row's E most-named clusters (0: all)")
    ap.add_argument("--psi", default="0,1,2,3,4,6")
    ap.add_argument("--timing-queries", type=int, default=200)
    ap.add_argument("--timing-passes", type=int, default=3)
    ap.add_argument("--no-timing", action="store_true")
    ap.add_argument("--partition-dir", default="", help="optional: precomputed part_pc<M>_s<seed>.npz (C, assign)")
    ap.add_argument("--nbr-file", default="", help="optional: precomputed lists (npz rows, nbr) to seed the cache")
    ap.add_argument("--work", default="", help="directory for intermediates (default OUT/work); runs may share it")
    a = ap.parse_args()
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(v, str(a.threads))
    if faiss is not None:
        faiss.omp_set_num_threads(a.threads)
    pcs = a.per_cluster or [2000]
    Js = [int(x) for x in a.list_len.split(",")]
    psis = tuple(float(x) for x in a.psi.split(","))
    k = a.k
    work = a.work or os.path.join(a.out, "work")
    os.makedirs(work, exist_ok=True); os.makedirs(a.out, exist_ok=True)
    corpus, sel = prepare_corpus(a.corpus, a.rows, a.rows_seed, work, a.mem_gb)
    log(f"corpus {corpus.N} x {corpus.n}; faiss {'yes' if faiss is not None else 'no'}")
    kinds = {}
    for s in a.queries:
        lab, path = s.split("=", 1)
        Qr = np.asarray(np.load(path, mmap_mode="r")[:a.nq], np.float64)
        kinds[lab] = (Qr / np.linalg.norm(Qr, axis=1, keepdims=True)).astype(np.float32)
    given_truth = {}
    for s in a.truth:
        lab, path = s.split("=", 1)
        if sel is not None:
            log(f"--truth {lab} ignored: --rows changes the corpus, truth is recomputed")
            continue
        given_truth[lab] = np.asarray(np.load(path, mmap_mode="r")[:a.nq, :k], np.int64)
    parts = []
    for pc in pcs:
        for seed in range(a.seeds):
            fn = os.path.join(a.partition_dir, f"part_pc{pc}_s{seed}.npz") if a.partition_dir else ""
            cache = os.path.join(work, f"part_pc{pc}_s{seed}.npz")
            if fn and os.path.exists(fn):
                z = np.load(fn); C, asg = z["C"], z["assign"]
            elif os.path.exists(cache):
                z = np.load(cache); C, asg = z["C"], z["assign"]
            else:
                t = time.time()
                C, asg = fit_partition(corpus, pc, seed)
                np.savez(cache, C=C, assign=asg)
                log(f"k-means pc {pc} seed {seed}: K {len(C)} in {time.time() - t:.0f}s")
            parts.append((pc, seed, Partition(C, asg, f"pc{pc}_s{seed}")))
    nbrs = Neighbours(corpus, max(Js), a.nbr_file or os.path.join(work, "nbr_cache.npz"))
    if a.nbr_file:
        nbrs.path = os.path.join(work, "nbr_cache.npz")
        if os.path.exists(nbrs.path):
            extra = Neighbours(corpus, max(Js), nbrs.path); nbrs.nb.update(extra.nb)
    rows_out, cov_out, time_out = [], [], []
    for lab, Q in kinds.items():
        tids, _ = scoring_pass(corpus, Q, [p for _, _, p in parts], work, lab, m=k, mem_gb=a.mem_gb)
        truth = given_truth.get(lab, tids[:, :k].astype(np.int64))
        for pc, seed, part in parts:
            mu, sd, tid, tsc = load_scored(work, lab, part)
            if a.list_source.startswith("local:"):
                P = int(a.list_source.split(":")[1])
                nb_local = Neighbours(corpus, max(Js))
                use = nb_local
                cm = lambda rows, nl=nb_local, pp=part: nl.compute_local(rows, pp, P)
            else:
                use = nbrs
                cm = lambda rows: (nbrs.compute(rows), nbrs.save())
            pols = list_policies(Js, extra=a.variants)
            if not a.variants:
                for p in pols:
                    if not p["oracle"]:
                        p.update(vmin=a.vmin, m=a.m, E=a.E or None)
            t = time.time()
            # seed the lists with the answer rows (the coverage test needs them)
            cm(set(truth[:, :k].ravel().tolist()))
            res, info = run_replays(part, mu, sd, tid, tsc, truth, k, use, pols, psis, compute_missing=cm)
            cov = coverage(part, mu, sd, info["psi_star"], truth, k, use, Js)
            log(f"{lab} pc {pc} seed {seed}: replays in {time.time() - t:.0f}s, psi* {info['psi_star']}, "
                f"list rounds {info['list_rounds']}")
            for J, (f, lc, scv, nqq) in cov.items():
                cov_out.append(dict(kind=lab, per_cluster=pc, seed=seed, J=J, clusters_named=f, list_cov=lc,
                                    static_cov=scv, ratio=lc / max(scv, 1e-12), queries=nqq))
            for arm, d in res.items():
                for tgt, v in d.items():
                    rows_out.append(dict(kind=lab, per_cluster=pc, seed=seed, reader=arm, recall=tgt,
                                         rows=v["rows"], clusters=v["clusters"], centres=part.K,
                                         lookups=v.get("lookups", 0.0) if arm.startswith(("list", "oracle")) else 0.0,
                                         footprint=info["footprint"], kappa_co=info["kappa_co"]))
            if not a.no_timing and seed == 0:
                main_list = f"list_J{max(Js)}"
                for tgt in (0.9, 0.95):
                    arms = {}
                    sb = res["static_best"][tgt]
                    arms["static_best"] = (None, sb["psi"], int(math.ceil(sb["clusters"])))
                    for nm in (main_list, f"oracle_J{max(Js)}"):
                        pol = [p for p in pols if p["name"] == nm][0]
                        if not np.isnan(res[nm][tgt]["clusters"]):
                            arms[nm] = (pol, info["psi_star"], int(math.ceil(res[nm][tgt]["clusters"])))
                    if not np.isnan(res["clair"][tgt]["clusters"]):
                        arms["clair"] = (None, "clair", int(math.ceil(res["clair"][tgt]["clusters"])))
                    tm = timing(corpus, part, Q, mu, sd, truth, k, use, arms, a.timing_passes, a.timing_queries, work)
                    base = np.array(tm["static_best"])
                    for nm, ts in tm.items():
                        r = np.array(ts) / base
                        time_out.append(dict(kind=lab, per_cluster=pc, seed=seed, recall=tgt, reader=nm,
                                             clusters=arms[nm][2], ratio_median=float(np.median(r)),
                                             ratio_min=float(r.min()), ratio_max=float(r.max()),
                                             seconds_median=float(np.median(ts))))
                    log(f"timing {lab} pc {pc} recall {tgt}: " + ", ".join(
                        f"{nm} {np.median(np.array(ts) / base):.2f}" for nm, ts in tm.items()))
            write_outputs(a.out, rows_out, cov_out, time_out, Js)
    write_outputs(a.out, rows_out, cov_out, time_out, Js, final=True)


def write_outputs(out, rows_out, cov_out, time_out, Js, final=False):
    for fn, rows in (("replay.csv", rows_out), ("coverage.csv", cov_out), ("timing.csv", time_out)):
        if rows:
            with open(os.path.join(out, fn), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                for r in rows:
                    w.writerow({kk: (f"{v:.4f}" if isinstance(v, float) else v) for kk, v in r.items()})
    lines = ["rows as routers: summary (idealised reader: whole clusters, exact scores; not the library's reader)", ""]
    lines.append("coverage test (bar: list / static >= 1.3 at J = 8 and J = 32, in-distribution queries)")
    keys = sorted(set((r["kind"], r["per_cluster"]) for r in cov_out))
    for kind, pc in keys:
        for J in Js:
            rs = [r for r in cov_out if r["kind"] == kind and r["per_cluster"] == pc and r["J"] == J]
            if rs:
                rat = [r["ratio"] for r in rs]
                lines.append(f"  {kind} pc {pc} J {J}: list {np.mean([r['list_cov'] for r in rs]):.3f} static "
                             f"{np.mean([r['static_cov'] for r in rs]):.3f} ratio {np.mean(rat):.2f} "
                             f"(seeds {min(rat):.2f}-{max(rat):.2f}) -> "
                             f"{'pass' if min(rat) >= 1.3 else 'fail'}" if J in (8, 32) else
                             f"  {kind} pc {pc} J {J}: ratio {np.mean(rat):.2f}")
    lines += ["", "replay at recall 0.95: static best rows / arm rows per seed (bar: >= 1.25 on every seed)"]
    keys = sorted(set((r["kind"], r["per_cluster"]) for r in rows_out))
    for kind, pc in keys:
        sel = [r for r in rows_out if r["kind"] == kind and r["per_cluster"] == pc and r["recall"] == 0.95]
        seeds = sorted(set(r["seed"] for r in sel))
        base = {s: [r for r in sel if r["seed"] == s and r["reader"] == "static_best"][0]["rows"] for s in seeds}
        for arm in sorted(set(r["reader"] for r in sel)):
            if arm.startswith("static_psi"):
                continue
            g = [base[r["seed"]] / r["rows"] for r in sel if r["reader"] == arm]
            rows = np.mean([r["rows"] for r in sel if r["reader"] == arm])
            verdict = ""
            if arm.startswith(("list", "oracle")):
                verdict = "pass" if len(g) >= 3 and min(g) >= 1.25 else ("fail" if len(g) >= 3 else "fewer than 3 seeds")
            lines.append(f"  {kind} pc {pc} {arm:16s} rows {rows:10.0f}  gain " + " ".join(f"{x:.2f}" for x in g)
                         + f"  {verdict}")
    if time_out:
        lines += ["", "reference-reader time / static best (median over passes; min-max) -- NOT the library"]
        for r in time_out:
            lines.append(f"  {r['kind']} pc {r['per_cluster']} recall {r['recall']} {r['reader']:16s} "
                         f"{r['ratio_median']:.2f} ({r['ratio_min']:.2f}-{r['ratio_max']:.2f})")
    with open(os.path.join(out, "summary.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    if final:
        print("\n".join(lines))


if __name__ == "__main__":
    main()
