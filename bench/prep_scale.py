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
# stream.json: the size, the query kinds and sources, the largest |norm - 1| of the source's rows as read, and the
# number of rows holding NaN or infinite values (any stops the prep). A size streamed already is kept only if it was
# made with the queries and learn sample the suite asks for (`streamed`).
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
# from the truth's two passes over the stored corpus (`add_counts`), also on a population prepared before.
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import prep_dir  # noqa: E402
from datasets import DATASETS  # noqa: E402
from scale_sources import SOURCES, log, population  # noqa: E402
import scale_truth  # noqa: E402
import suites as S  # noqa: E402


def add_counts(suite, sizes, a):
    """thresholds_counts.npy for every size whose meta.json does not list the suite's threshold counts yet, from the
    truth's two passes over the stored corpus (scale_truth.py) with the prepared queries. Checks the unfiltered share
    thresholds the same passes give against thresholds.npy."""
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
        Q = np.load(os.path.join(out, "queries.npy"))
        X = np.load(os.path.join(out, "corpus16.npy"), mmap_mode="r")
        shares = [round(x * N) for x in meta["shares"]]
        st = scale_truth.Set("none", None, N, [], counts + shares, len(Q))
        _, _, thr = scale_truth.truth(X, Q, [st])["none"]
        T = thr[:, :len(counts)].copy()
        T[:, [m >= N for m in counts]] = np.nan  # a count the corpus does not exceed is not applicable
        np.save(os.path.join(out, "thresholds_counts.npy"), T)
        old = np.load(os.path.join(out, "thresholds.npy"))
        chk = [(x, float(np.abs(thr[:, len(counts) + j] - old[:, j]).max())) for j, x in enumerate(meta["shares"])]
        meta["counts"] = counts
        with open(os.path.join(out, "meta.json"), "w") as fo:
            json.dump(meta, fo, indent=1)
        log(f"{s}: thresholds at counts {counts} in {time.time() - t0:.0f} s (n/a where m >= N {N}); the share "
            f"thresholds the same passes give differ from thresholds.npy by at most "
            + ", ".join(f"{d:.2g} ({x:g})" for x, d in chk))


def recorded_spec(info):
    """The query and learn spec a prepared size was made with (stream.json, or meta.json of a size prepared before
    stream.json existed), in the form of the sources' query_spec."""
    kinds = {}
    for k in info["query_kinds"]:
        kinds[k] = kinds.get(k, 0) + 1
    img = info.get("query_source", {}).get("image")
    part = int(img["file"].rsplit("_", 1)[1].split(".")[0]) if img else None
    return dict(kinds=kinds, image_part=part, learn=info.get("learn"))


def streamed(out, spec):
    """Whether the size in `out` is streamed already, with the queries and learn sample `spec` asks for; one made with
    others stops the prep rather than being kept or overwritten."""
    if not os.path.exists(os.path.join(out, "corpus16.npy")):
        return False
    p = next((os.path.join(out, f) for f in ("stream.json", "meta.json") if os.path.exists(os.path.join(out, f))), None)
    if p is None:
        return False
    have = recorded_spec(json.load(open(p)))
    if have != spec:
        sys.exit(f"{out} was prepared with queries {have}; this suite asks for {spec}. Prepare it under another data "
                 f"directory, or remove it first")
    return True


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
    dev, zero, bad = 0.0, 0, 0
    for A, keep, src_rows in src.blocks():
        X = np.array(A, dtype=np.float32)  # a copy: the source's block may be read-only
        fin = np.isfinite(X).all(axis=1)
        bad += int((~fin).sum())
        nrm = np.linalg.norm(X, axis=1, keepdims=True)
        if fin.any():
            dev = max(dev, float(np.abs(nrm[fin] - 1).max()))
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
        ds = DATASETS[s]
        info = dict(name=s, N=N[s], d=d, nq=len(Q), query_kinds=kinds, query_source=qsrc, source=ds["source"],
                    ood=ds["ood"], scale=True, truth_queries=list(range(len(Q))), norm_dev=dev, zero_rows=zero,
                    nonfinite_rows=bad, **({"learn": learn} if learn else {}), **src.meta(s))
        with open(os.path.join(out, "stream.json"), "w") as fo:
            json.dump(info, fo, indent=1)
        if bad:  # the corpus is left as corpus16.npy.part, so the size does not count as streamed
            continue
        os.replace(os.path.join(out, "corpus16.npy.part"), os.path.join(out, "corpus16.npy"))
        if rows[s] is not None:
            np.save(os.path.join(out, "source_rows.npy"), rows[s])
        log(f"{s}: N {N[s]}, streamed")
    if bad:
        sys.exit(f"the source holds {bad} rows with NaN or infinite values; nothing was kept as streamed")
    log(f"population streamed in {time.time() - t0:.0f} s; the source's rows were within {dev:.2g} of unit length "
        f"({zero} zero rows)")


def prep(suite, name, a):
    sizes = population(suite, name, getattr(a, "datasets", "") and a.datasets.split(","))
    outs = [prep_dir(a.data, s) for s in sizes]
    cls = SOURCES[DATASETS[name]["source"]]
    spec = cls.query_spec(suite)
    if not all([streamed(o, spec) for o in outs]):
        stream(cls(suite, sizes, a), sizes, a)
    for s, out in zip(sizes, outs):
        p = os.path.join(out, "stream.json")
        info = json.load(open(p if os.path.exists(p) else os.path.join(out, "meta.json")))
        info = {k: v for k, v in info.items() if k not in ("k", "shares", "filters", "order_depth", "truth", "counts")}
        scale_truth.prepare(out, S.truth_needs(suite, s), info)
    add_counts(suite, sizes, a)
