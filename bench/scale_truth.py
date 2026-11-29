# The truth of a scale set, in two streaming passes over its stored f16 corpus, for every visible set at once.
#
# What it gives, per query and per visible set (and unfiltered), as prep.py does from the f64 similarities:
# order[_f].npy (the top 100 ids, best first), knn_thr[_f].npy (for each k the midpoint between the k-th and (k+1)-th
# similarity) and thresholds[_f].npy (for each answer share x the midpoint between the c-th and (c+1)-th similarity,
# c = round(x n), n the rows visible). Similarities are f32 products of the f32 queries with the stored f16 vectors,
# so the truth is exact up to f32 rounding (README: the rounding allowance).
#
# Why two passes: a threshold at 1% of a billion rows sits at rank 10 million, so keeping a running top list that deep
# per query, as prep_scale's one-pass TopK did, would hold 10M entries per query and repartition them per block. Here:
#
#   pass 1  every similarity is put in one of NB equal bins over [LO, HI) (2^16 bins, 3.1e-5 wide), counted per
#           query and per visible set. The counts from the top down give, for every rank the truth needs, the bin
#           that holds it.
#   pass 2  the same products again; per query and visible set it collects (similarity, id) for every row at or
#           above the bin of rank max(k) + 1 (the top list), and for each threshold whose rank lies below that, the
#           similarities inside its bracket (the bins of ranks c and c + 1, widened by one bin each way) and the
#           count of rows above the bracket. Rank c inside the bracket is then c minus the count above.
#
# Memory: the counts are 8 bytes x NB x nq per set (105 MB at 200 queries), plus up to 128 MiB of bin indices
# waiting to be counted per set; the collected rows a few bins' worth per
# query: at 1B rows and a similarity spread of 0.02, about 16,000 rows a bin at the 1% rank. Time: two products of
# the corpus with the queries, and per similarity and visible set a bin index and a few comparisons (vectorised).
# The second pass counts for itself, so the bracket test does not depend on the two passes' products being bitwise
# equal; a rank outside its bracket stops the prep with an error.
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prep as P  # noqa: E402

LO, HI, NB = -1.01, 1.01, 1 << 16
W = (HI - LO) / NB
BLOCK = 65536
FLUSH = 1 << 24  # bin indices counted at once (128 MiB)
DEPTH = 100  # the order's depth (exact k-NN to 100, recall at 10)


def log(*a):
    print(f"[scale-truth {time.strftime('%H:%M:%S')}]", *a, flush=True)


def edge(b):
    """The lower edge of bin b."""
    return LO + np.asarray(b, np.float64) * W


def blocks(X, Q32, block=BLOCK):
    """(b0, nq x m f32 similarities) over the corpus in row blocks."""
    N = X.shape[0]
    for b0 in range(0, N, block):
        yield b0, Q32 @ np.asarray(X[b0:b0 + block], dtype=np.float32).T


def cols(vis, b0, b1):
    """Positions in rows b0..b1 of the sorted visible ids (None: every row)."""
    if vis is None:
        return None
    i, j = np.searchsorted(vis, [b0, b1])
    return vis[i:j] - b0


def rank_bins(H, ranks):
    """For each query (row of H, counts per bin) the bin holding each rank from the top (1-based); ranks above the
    total are given bin 0."""
    cum = np.cumsum(H[:, ::-1], axis=1)
    return np.stack([NB - 1 - np.minimum((cum < r).sum(axis=1), NB - 1) for r in ranks], 1)


class Set:
    """What one visible set (or the whole corpus) needs: its ids, ks and shares, and the passes' state."""

    def __init__(self, name, vis, n, ks, shares, nq):
        self.name, self.vis, self.n = name, vis, n
        self.ks, self.shares = ks, shares
        self.R = min(max(ks) + 1, n)  # rows in the top list
        self.counts = [round(x * n) for x in shares]
        self.H = np.zeros(nq * NB, np.int64)
        self.buf, self.nbuf = [], 0

    def count(self, idx, nq, flush=False):
        """Adds bin indices (query offset included) to the counts. They are buffered and counted FLUSH at a time:
        each count allocates nq x NB counters, which costs more than counting a block's worth of indices."""
        if idx is not None:
            self.buf.append(idx.ravel())
            self.nbuf += idx.size
        if self.buf and (flush or self.nbuf >= FLUSH):
            self.H += np.bincount(np.concatenate(self.buf) if len(self.buf) > 1 else self.buf[0], minlength=nq * NB)
            self.buf, self.nbuf = [], 0

    def plan(self, nq):
        """After pass 1: the top list's floor, and per threshold that lies below the top list its bracket."""
        H = self.H.reshape(nq, NB)
        assert (H.sum(1) == self.n).all(), (self.name, H.sum(1)[:4], self.n)
        self.floor = edge(rank_bins(H, [self.R])[:, 0] - 1)
        self.br = {}
        for c in sorted(set(self.counts)):
            if 0 < c < self.n and c + 1 > self.R:
                b = rank_bins(H, [c, c + 1])
                self.br[c] = (edge(b[:, 1] - 1), edge(b[:, 0] + 2))  # [lo, hi): one bin of margin each way
        self.H = None
        self.top = ([], [], [])  # query, id, similarity
        self.inb = {c: ([], []) for c in self.br}  # query, similarity
        self.above = {c: np.zeros(nq, np.int64) for c in self.br}

    def collect(self, S, ids):
        qi, ci = np.nonzero(S >= self.floor[:, None])
        self.top[0].append(qi)
        self.top[1].append(ids[ci])
        self.top[2].append(S[qi, ci])
        for c, (lo, hi) in self.br.items():
            below = S < hi[:, None]
            self.above[c] += S.shape[1] - below.sum(1)
            qi, ci = np.nonzero(below & (S >= lo[:, None]))
            self.inb[c][0].append(qi)
            self.inb[c][1].append(S[qi, ci])

    def finish(self, nq):
        """order (nq x min(100, n)), knn_thr (nq x len(ks)), thresholds (nq x len(shares)), f64."""
        q, ids, s = (np.concatenate(x) for x in self.top)
        o = np.lexsort((ids, -s.astype(np.float64), q))  # by query, then similarity down, then id
        q, ids, s = q[o], ids[o], s[o].astype(np.float64)
        starts = np.searchsorted(q, np.arange(nq + 1))
        depth = min(DEPTH, self.n)
        order = np.empty((nq, depth), np.int32)
        knn = np.empty((nq, len(self.ks)))
        thr = np.empty((nq, len(self.shares)))
        tops = []
        for j in range(nq):
            sv = s[starts[j]:starts[j + 1]]
            if len(sv) < self.R:
                sys.exit(f"{self.name}: query {j} has {len(sv)} rows above its top-list floor, fewer than {self.R}")
            order[j] = ids[starts[j]:starts[j] + depth]
            knn[j] = [mid(sv, k, self.n) for k in self.ks]
            tops.append(sv)
        inb = {}
        for c in self.br:
            qc, sc = (np.concatenate(x) for x in self.inb[c])
            o = np.lexsort((-sc.astype(np.float64), qc))
            qc, sc = qc[o], sc[o].astype(np.float64)
            inb[c] = (sc, np.searchsorted(qc, np.arange(nq + 1)))
        for j in range(nq):
            for t, c in enumerate(self.counts):
                if c in self.br:
                    sc, st = inb[c]
                    sv = sc[st[j]:st[j + 1]]
                    i = c - int(self.above[c][j])  # rank c's place within the bracket, 1-based
                    if not (1 <= i and i + 1 <= len(sv)):
                        sys.exit(f"{self.name}: query {j}, rank {c}: {self.above[c][j]} rows above the bracket and "
                                 f"{len(sv)} inside it")
                    thr[j, t] = (sv[i - 1] + sv[i]) / 2
                else:
                    thr[j, t] = mid(tops[j], c, self.n)
        return order, knn, thr


def mid(sv, c, n):
    """The midpoint between the c-th and (c+1)-th of sv (sorted down); +inf where c is 0 (nothing answers), -inf
    where c is not below n (everything answers), as prep.truth_rows."""
    if c <= 0:
        return np.inf
    if c >= n:
        return -np.inf
    return (sv[c - 1] + sv[c]) / 2


def truth(X, Q, sets, block=BLOCK):
    """Two passes over X (N x d, f16 memmap) with the queries Q (f64); fills each Set's order, knn_thr, thresholds."""
    Q32 = Q.astype(np.float32)
    nq = len(Q)
    qoff = (np.arange(nq, dtype=np.int64) * NB)[:, None]
    t0 = time.time()
    for b0, S in blocks(X, Q32, block):
        B = ((S - np.float32(LO)) * np.float32(1 / W)).astype(np.int64)
        np.clip(B, 0, NB - 1, out=B)
        B += qoff
        for st in sets:
            c = cols(st.vis, b0, b0 + S.shape[1])
            st.count(B if c is None else B[:, c], nq)
    t1 = time.time()
    for st in sets:
        st.count(None, nq, flush=True)
        st.plan(nq)
    for b0, S in blocks(X, Q32, block):
        ids = np.arange(b0, b0 + S.shape[1])
        for st in sets:
            c = cols(st.vis, b0, b0 + S.shape[1])
            st.collect(S if c is None else S[:, c], ids if c is None else ids[c])
    t2 = time.time()
    out = {st.name: st.finish(nq) for st in sets}
    log(f"truth over {X.shape[0]} rows, {nq} queries, {len(sets)} sets: counts {t1 - t0:.0f} s, collection "
        f"{t2 - t1:.0f} s, sorting {time.time() - t2:.0f} s")
    return out


def needs_met(meta, needs):
    if not meta or "k" not in meta:
        return False
    if not (set(needs["k"]) <= set(meta["k"]) and set(needs["shares"]) <= set(meta["shares"])):
        return False
    for f, sp in needs["filters"].items():
        m = meta["filters"].get(f)
        if not m or not (set(sp["k"]) <= set(m["k"]) and set(sp["shares"]) <= set(m["shares"])):
            return False
    return True


def prepare(out, needs, info, block=BLOCK):
    """The visible sets and the truth of the prepared corpus in `out` (corpus16.npy, queries.npy), for the needs of
    suites.truth_needs; `info` is the stream's record (stream.json), to which meta.json adds the truth. A visible set
    already on file with the same kind and share is kept. Returns meta."""
    mpath = os.path.join(out, "meta.json")
    meta = json.load(open(mpath)) if os.path.exists(mpath) else None
    if needs_met(meta, needs):
        return meta
    t0 = time.time()
    X = np.load(os.path.join(out, "corpus16.npy"), mmap_mode="r")
    Q = np.load(os.path.join(out, "queries.npy"))
    N = X.shape[0]
    old = (meta or {}).get("filters", {})
    ks = sorted(set(needs["k"]) | {DEPTH})
    sets = [Set("none", None, N, ks, sorted(needs["shares"]), len(Q))]
    fmeta = {}
    for f, sp in needs["filters"].items():
        vpath = os.path.join(out, f"vis_{f}.npy")
        o = old.get(f)
        if o and os.path.exists(vpath) and o["kind"] == sp["kind"] and o["share"] == sp["share"] \
                and o.get("centres") == sp.get("centres") and o.get("sample") == sp.get("sample"):
            vis, vinfo = np.load(vpath), o.get("info", {})
        else:
            t1 = time.time()
            vis, vinfo = P.visible_set(f, sp, X, N)
            np.save(vpath, vis)
            log(f"{os.path.basename(out)}: visible set {f}: {len(vis)} ids in {time.time() - t1:.0f} s {vinfo}")
        fk = sorted(set(sp["k"]) | {DEPTH})
        sets.append(Set(f, vis.astype(np.int64), len(vis), fk, sorted(sp["shares"]), len(Q)))
        fmeta[f] = dict(kind=sp["kind"], share=sp["share"], n=int(len(vis)), k=fk, shares=sorted(sp["shares"]),
                        info=vinfo, **{x: sp[x] for x in ("centres", "sample") if x in sp})
    res = truth(X, Q, sets, block)
    for st in sets:
        sfx = "" if st.name == "none" else f"_{st.name}"
        order, knn, thr = res[st.name]
        np.save(os.path.join(out, f"order{sfx}.npy"), order)
        np.save(os.path.join(out, f"knn_thr{sfx}.npy"), knn)
        np.save(os.path.join(out, f"thresholds{sfx}.npy"), thr)
    meta = dict(info, k=ks, shares=sorted(needs["shares"]), filters=fmeta, order_depth=DEPTH,
                truth="two streaming passes in f32 over the stored f16 vectors (bin counts, then the rows in each "
                      "rank's bin); thresholds and k-NN boundaries are midpoints")
    with open(mpath + ".part", "w") as fo:
        json.dump(meta, fo, indent=1)
    os.replace(mpath + ".part", mpath)
    log(f"{os.path.basename(out)}: truth for {len(sets)} sets in {time.time() - t0:.0f} s")
    return meta
