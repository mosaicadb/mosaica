# The prep stage of the scale suites: every size of one population in one streaming pass over its source
# (scale_sources.py: LAION-400M's CLIP embeddings, Deep1B, MS MARCO v2.1), then each size's visible sets and truth in
# two streaming passes over its stored corpus (scale_truth.py).
# usage (through run.py): python3 -I run.py SUITE --stages prep [--datasets ...] [--download DIR]
#
# The stream reads each source once, only the rows the largest size keeps (LAION's parts are downloaded whole, one at
# a time, and removed once read; Deep1B's prefix and MS MARCO's blocks are read with range requests), and writes each
# size's rows normalised in f32 and stored as f16 only (corpus16.npy; nothing stores f32 at scale), with the queries
# (f64 unit vectors, queries.npy; query_ids.npy their rows in the source's query file), a learn sample where the
# source has one (LAION), the source rows of each size's rows (source_rows.npy, where a size is not a prefix) and
# stream.json: the size, the query kinds and sources, and the largest |norm - 1| of the source's rows as read.
#
# LAION: a population is the first P parts. For every size with fraction f the rows perm_i[:round(f n_i)] of a
# permutation seeded by the part are kept (sorted), so the sizes are nested and stratified by part. Queries: nq text
# embeddings of part 0, and a learn sample of 100,000 other text rows (out of distribution, as VIBE's laion). A suite
# may instead give `queries` (text, image, image_part) and `learn` (text, image): the text rows as before, then image
# embeddings of part image_part (outside the population; queries and learn rows disjoint), queries in that order;
# meta.json's query_kinds says which query is which. Deep1B and MS MARCO take nq queries of their query files.
#
# The truth (scale_truth.py) is kept to what speed needs, without an N x nq matrix: order.npy (the top 100 ids),
# knn_thr.npy and thresholds.npy at the shares, each a midpoint between neighbouring f32 similarities of the f32
# queries with the stored f16 vectors (so exact up to f32 rounding, not sample estimates), and the same within each
# visible set (vis_<f>.npy: random sets, and region sets from k-means centres fitted on a sample of the stored rows,
# as prep.visible_set makes them). No answer dumps and no check stage follow; check_scale_prep.py checks a prepared
# set against an f64 truth and against published ground truth.
#
# A suite whose threshold type names `counts` (answer sizes in rows, the same at every size) also gets, per size,
# thresholds_counts.npy: the midpoint between the m-th and (m+1)-th similarity for each count m (NaN where m >= N),
# from a second streaming pass over the stored corpus with the same products (`add_counts`), also on a population
# prepared before.
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import prep_dir  # noqa: E402
from datasets import DATASETS  # noqa: E402
from scale_sources import BLOCK, SOURCES, log, population  # noqa: E402
import scale_truth  # noqa: E402
import suites as S  # noqa: E402


class TopK:
    """Per query, the running top K of (similarity, id)."""

    def __init__(self, nq, K):
        self.K = K
        self.s = np.full((nq, 0), -np.inf, np.float32)
        self.i = np.zeros((nq, 0), np.int64)

    def add(self, sims, ids):
        """sims: nq x m similarities of the rows with global ids `ids` (m)."""
        if sims.shape[1] == 0:
            return
        s = np.concatenate([self.s, sims], axis=1)
        i = np.concatenate([self.i, np.broadcast_to(ids, sims.shape)], axis=1)
        if s.shape[1] > self.K:
            top = np.argpartition(-s, self.K - 1, axis=1)[:, :self.K]
            s = np.take_along_axis(s, top, 1)
            i = np.take_along_axis(i, top, 1)
        self.s, self.i = s, i

    def sorted(self):
        o = np.argsort(-self.s, axis=1, kind="stable")
        return np.take_along_axis(self.s, o, 1), np.take_along_axis(self.i, o, 1)


def mid(sv, c):
    """Per row of sv (similarities sorted best first), the midpoint between the c-th and (c+1)-th; -inf where c is 0 or
    not below sv's width."""
    return (sv[:, c - 1] + sv[:, c]) / 2 if 0 < c < sv.shape[1] else np.full(len(sv), -np.inf)


def add_counts(suite, sizes, a):
    """thresholds_counts.npy for every size whose meta.json does not list the suite's threshold counts yet: the stored
    corpus streamed once with the prepared queries (the prep's own f32 products of the f16 vectors), keeping each
    query's top max(counts) + 1. Checks the unfiltered share thresholds the pass can also give against thresholds.npy."""
    counts = sorted(suite["types"]["threshold"].get("counts", []))
    if not counts:
        return
    for s in sizes:
        out = prep_dir(a.data, s)
        with open(os.path.join(out, "meta.json")) as fo:
            meta = json.load(fo)
        if meta.get("counts") == counts and os.path.exists(os.path.join(out, "thresholds_counts.npy")):
            continue
        t0 = time.time()
        N = meta["N"]
        Q32 = np.load(os.path.join(out, "queries.npy")).astype(np.float32)
        X = np.load(os.path.join(out, "corpus16.npy"), mmap_mode="r")
        top = TopK(len(Q32), min(max(counts) + 1, N))
        for b0 in range(0, N, 4 * BLOCK):
            top.add(Q32 @ np.asarray(X[b0:b0 + 4 * BLOCK], dtype=np.float32).T, np.arange(b0, min(b0 + 4 * BLOCK, N)))
        sv, _ = top.sorted()
        T = np.stack([mid(sv, m) if m < N else np.full(len(sv), np.nan) for m in counts], 1).astype(np.float64)
        np.save(os.path.join(out, "thresholds_counts.npy"), T)
        old = np.load(os.path.join(out, "thresholds.npy"))
        chk = [(x, float(np.abs(mid(sv, round(x * N)) - old[:, j]).max())) for j, x in enumerate(meta["shares"])
               if round(x * N) < sv.shape[1]]
        meta["counts"] = counts
        with open(os.path.join(out, "meta.json"), "w") as fo:
            json.dump(meta, fo, indent=1)
        log(f"{s}: thresholds at counts {counts} in {time.time() - t0:.0f} s (n/a where m >= N {N}); the share "
            f"thresholds this pass also gives differ from thresholds.npy by at most "
            + ", ".join(f"{d:.2g} ({x:g})" for x, d in chk))




def streamed(out):
    return os.path.exists(os.path.join(out, "corpus16.npy")) and (
        os.path.exists(os.path.join(out, "stream.json")) or os.path.exists(os.path.join(out, "meta.json")))


def stream(src, sizes, a):
    """One pass over the source: each size's corpus16.npy, queries, learn sample, source rows and stream.json."""
    t0 = time.time()
    N, d = src.N, src.d
    Q, qids, kinds, qsrc, L, learn = src.queries()
    outs, rows, offs = {}, {}, {}
    prefix = DATASETS[sizes[0]]["source"] == "deep1b"
    for s in sizes:
        out = prep_dir(a.data, s)
        os.makedirs(out, exist_ok=True)
        np.save(os.path.join(out, "queries.npy"), Q)
        np.save(os.path.join(out, "query_ids.npy"), qids)
        if L is not None:
            np.save(os.path.join(out, "learn.npy"), L)
        outs[s] = np.lib.format.open_memmap(os.path.join(out, "corpus16.npy.part"), mode="w+", dtype=np.float16,
                                            shape=(N[s], d))
        rows[s] = None if prefix else np.empty(N[s], np.int64)
        offs[s] = 0
    dev, zero = 0.0, 0
    for A, keep, src_rows in src.blocks():
        X = np.array(A, dtype=np.float32)  # a copy: the source's block may be read-only
        nrm = np.linalg.norm(X, axis=1, keepdims=True)
        dev = max(dev, float(np.abs(nrm - 1).max()))
        zero += int((nrm == 0).sum())
        X /= np.maximum(nrm, 1e-12)
        X16 = X.astype(np.float16)
        for s in sizes:
            k = keep[s]
            n = int(k.sum())
            if n == 0:
                continue
            outs[s][offs[s]:offs[s] + n] = X16[k]
            if rows[s] is not None:
                rows[s][offs[s]:offs[s] + n] = src_rows[k]
            offs[s] += n
    for s in sizes:
        assert offs[s] == N[s], (s, offs[s], N[s])
        out = prep_dir(a.data, s)
        outs[s].flush()
        del outs[s]
        os.replace(os.path.join(out, "corpus16.npy.part"), os.path.join(out, "corpus16.npy"))
        if rows[s] is not None:
            np.save(os.path.join(out, "source_rows.npy"), rows[s])
        ds = DATASETS[s]
        info = dict(name=s, N=N[s], d=d, nq=len(Q), query_kinds=kinds, query_source=qsrc, source=ds["source"],
                    ood=ds["ood"], scale=True, truth_queries=list(range(len(Q))), norm_dev=dev, zero_rows=zero,
                    **({"learn": learn} if learn else {}), **src.meta(s))
        with open(os.path.join(out, "stream.json"), "w") as fo:
            json.dump(info, fo, indent=1)
        log(f"{s}: N {N[s]}, streamed")
    log(f"population streamed in {time.time() - t0:.0f} s; the source's rows were within {dev:.2g} of unit length "
        f"({zero} zero rows)")


def prep(suite, name, a):
    sizes = population(suite, name, getattr(a, "datasets", "") and a.datasets.split(","))
    outs = [prep_dir(a.data, s) for s in sizes]
    if not all(streamed(o) for o in outs):
        src = SOURCES[DATASETS[name]["source"]](suite, sizes, a)
        stream(src, sizes, a)
    for s, out in zip(sizes, outs):
        p = os.path.join(out, "stream.json")
        info = json.load(open(p if os.path.exists(p) else os.path.join(out, "meta.json")))
        info = {k: v for k, v in info.items() if k not in ("k", "shares", "filters", "order_depth", "truth", "counts")}
        scale_truth.prepare(out, S.truth_needs(suite, s), info)
    add_counts(suite, sizes, a)
