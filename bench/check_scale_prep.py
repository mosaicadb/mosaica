# Checks of a set prepared by prep_scale.py (a scale set: f16 corpus, streaming truth).
# usage: python3 -I bench/check_scale_prep.py DATASET [--data DIR] [--f64] [--gt] [--nested OTHER] [--nq N]
#
# --f64     the f64 truth over the same stored f16 vectors (prep.similarities and prep.truth_rows, as prep.py makes
#           it; nq x N x 8 bytes of memory), against the streaming truth for every visible set: each k-NN boundary
#           and threshold must lie within A = (d + 1) 2^-24 of the f64 one (the f32 rounding of the query and of the
#           sum, with sum |q_i x_i| <= 1 for unit vectors: the truth's part of the README's rounding allowance), and
#           every item in one top k and not the other within 2A of the f64 k-th similarity.
# --gt      published ground truth over the source's own f32 vectors: Deep1B's big-ann-benchmarks files (10M, 100M,
#           1B; L2 on unit vectors, so the same ranking as cosine), MS MARCO's top 1,000 over the whole corpus per
#           query (the rows of a size that are in a query's published top 1,000 must be the size's own top rows, in the
#           same order). Items that differ are counted, and those whose f16 similarity lies within 2^-10 of the
#           boundary (twice the f16 rounding of one similarity, 2^-11 sum |q_i x_i|) are explained by it.
# --nested  OTHER is a larger size of the same population: this size's rows must be among its rows, bit for bit.
# Always: the queries' best similarity, to see whether queries are in the corpus.
import argparse
import gzip
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import data_dir, prep_dir  # noqa: E402
from datasets import DATASETS, DEEP_GT  # noqa: E402
import prep as P  # noqa: E402
from scale_sources import download  # noqa: E402

F16 = 2.0 ** -10  # two f16 roundings of one similarity of unit vectors


def sets_of(meta):
    out = [("none", None, meta["k"], meta["shares"])]
    for f, m in meta["filters"].items():
        out.append((f, f, m["k"], m["shares"]))
    return out


def load_truth(d, f):
    sfx = "" if f is None else f"_{f}"
    return (np.load(os.path.join(d, f"order{sfx}.npy")), np.load(os.path.join(d, f"knn_thr{sfx}.npy")),
            np.load(os.path.join(d, f"thresholds{sfx}.npy")))


def check_f64(d, meta, X, Q, nq):
    """The streaming truth against the f64 one, every set; returns the number of failures."""
    A = (meta["d"] + 1) * 2.0 ** -24
    Sm = P.similarities(X, Q[:nq])
    fails = 0
    for name, f, ks, shares in sets_of(meta):
        vis = None if f is None else np.load(os.path.join(d, f"vis_{f}.npy")).astype(np.int64)
        n = meta["N"] if vis is None else len(vis)
        order, knn, thr = load_truth(d, f)
        counts = [round(x * n) for x in shares]
        dk = dt = 0.0
        ndiff = nbad = ntie = 0
        for j in range(nq):
            s = Sm[j] if vis is None else Sm[j, vis]
            o64, k64, t64 = P.truth_rows(s, vis, ks, counts)
            fin = np.isfinite(k64)
            dk = max(dk, float(np.abs(np.array(k64)[fin] - knn[j][fin]).max(initial=0)))
            assert (np.isfinite(knn[j]) == fin).all()
            fin = np.isfinite(t64)
            dt = max(dt, float(np.abs(np.array(t64)[fin] - thr[j][fin]).max(initial=0)))
            assert (np.isfinite(thr[j]) == fin).all(), (name, j, t64, thr[j])
            for ki, k in enumerate(ks):
                if k >= n or k > order.shape[1]:
                    continue
                a, b = set(order[j, :k].tolist()), set(o64[:k].tolist())
                if a == b:
                    continue
                sims = {x: float(Q[j] @ X[x].astype(np.float64)) for x in a | b}
                vals = list(sims.values())
                for x in a ^ b:
                    ndiff += 1
                    ntie += vals.count(sims[x]) > 1
                    if abs(sims[x] - k64[ki]) > 2 * A:
                        nbad += 1
        bad = dk > A or dt > A or nbad
        fails += bool(bad)
        print(f"  f64 {name:10s} n {n:>10}: k-NN boundaries within {dk:.2g}, thresholds within {dt:.2g} "
              f"(allowance {A:.2g}); top-k items differing {ndiff} ({ntie} exact ties), beyond 2 x allowance {nbad}"
              f"{'  FAIL' if bad else ''}")
    return fails


def gt_deep(a, meta, X, Q, qids, order, knn):
    N = meta["N"]
    if N not in DEEP_GT:
        print(f"  gt: big-ann-benchmarks publishes Deep1B ground truth at {sorted(DEEP_GT)} rows, not {N}")
        return 0
    f = os.path.join(a.data, "download", "deep1b", f"gt-{N}.bin")
    if not os.path.exists(f):
        download(DEEP_GT[N], f)
    n, k = (int(x) for x in np.fromfile(f, np.uint32, 2))
    I = np.fromfile(f, np.int32, n * k, offset=8).reshape(n, k)
    D = np.fromfile(f, np.float32, n * k, offset=8 + n * k * 4).reshape(n, k)
    k10 = meta["k"].index(10)
    same = diff = bad = 0
    dsim = 0.0
    for j, q in enumerate(qids):
        a10, g10 = set(order[j, :10].tolist()), set(I[q, :10].tolist())
        same += len(a10 & g10)
        for x in g10 & a10:
            # squared L2 between unit vectors is 2 - 2 cos
            dsim = max(dsim, abs(float(Q[j] @ X[x].astype(np.float64)) - (1 - float(D[q, list(I[q]).index(x)]) / 2)))
        for x in a10 ^ g10:
            diff += 1
            if abs(float(Q[j] @ X[x].astype(np.float64)) - knn[j, k10]) > F16:
                bad += 1
    print(f"  gt: Deep1B {N} published top 10 against ours over {len(qids)} queries: {same} of {10 * len(qids)} "
          f"items the same, {diff} in one and not the other, {bad} of them beyond 2^-10 of our boundary; our f16 "
          f"similarities of the common items within {dsim:.2g} of 1 - D/2")
    print(f"      the published nearest distance: min {D[qids, 0].min():.3g} (0 would mean a query is in the corpus)")
    return bad


def gt_msmarco(a, meta, d, X, Q, qids, order):
    f = os.path.join(a.data, "download", "msmarco", "queries.jsonl.gz")
    rows = [json.loads(line) for line in gzip.open(f, "rt")]
    src = np.load(os.path.join(d, "source_rows.npy"))
    assert (np.diff(src) > 0).all()
    r_tot = checked = same = diff = bad = 0
    dsim = 0.0
    for j, q in enumerate(qids):
        off = np.array(rows[q]["top1k_offsets"], np.int64)
        cs = np.array(rows[q]["top1k_cossim"], np.float64)
        pos = np.searchsorted(src, off)
        pos[pos >= len(src)] = 0
        hit = src[pos] == off
        ours = pos[hit]  # our ids of the published top 1,000 that this size holds, in the published order
        r_tot += len(ours)
        for x, c in zip(ours, cs[hit]):
            dsim = max(dsim, abs(float(Q[j] @ X[x].astype(np.float64)) - c))
        m = min(len(ours), order.shape[1])
        if m == 0:
            continue
        checked += 1
        a_, b_ = set(order[j, :m].tolist()), set(ours[:m].tolist())
        same += len(a_ & b_)
        # the boundary: our similarity of the m-th item
        t = float(Q[j] @ X[order[j, m - 1]].astype(np.float64))
        for x in a_ ^ b_:
            diff += 1
            if abs(float(Q[j] @ X[x].astype(np.float64)) - t) > F16:
                bad += 1
    print(f"  gt: MS MARCO published top 1,000 over all 113.5M passages, {len(qids)} queries: {r_tot} of their "
          f"items are in this size ({r_tot / len(qids):.1f} a query); over the {checked} queries with any, our top "
          f"rows hold {same} of them, {diff} in one and not the other, {bad} beyond 2^-10 of the boundary; our f16 "
          f"similarities within {dsim:.2g} of the published cosines")
    return bad


def nested(a, d, meta, X, other):
    od = prep_dir(a.data, other)
    Y = np.load(os.path.join(od, "corpus16.npy"), mmap_mode="r")
    if meta.get("prefix"):
        n = meta["N"]
        ok = all(np.array_equal(X[i:i + 65536], Y[i:min(i + 65536, n)]) for i in range(0, n, 65536))
    else:
        s, so = np.load(os.path.join(d, "source_rows.npy")), np.load(os.path.join(od, "source_rows.npy"))
        pos = np.searchsorted(so, s)
        ok = bool((pos < len(so)).all() and (so[np.minimum(pos, len(so) - 1)] == s).all())
        if ok:
            pick = np.sort(np.random.default_rng(0).choice(len(s), min(100_000, len(s)), replace=False))
            ok = np.array_equal(np.asarray(X[pick]), np.asarray(Y[pos[pick]]))
    print(f"  nested in {other}: {'yes' if ok else 'NO'}")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--data", default=None)
    ap.add_argument("--f64", action="store_true")
    ap.add_argument("--gt", action="store_true")
    ap.add_argument("--nested", default="")
    ap.add_argument("--nq", type=int, default=0, help="the first N queries only (f64: memory nq x N x 8 bytes)")
    a = ap.parse_args()
    a.data = data_dir(a.data)
    d = prep_dir(a.data, a.dataset)
    meta = json.load(open(os.path.join(d, "meta.json")))
    X = np.load(os.path.join(d, "corpus16.npy"), mmap_mode="r")
    Q = np.load(os.path.join(d, "queries.npy"))
    qids = np.load(os.path.join(d, "query_ids.npy"))
    nq = a.nq or len(Q)
    order, knn, _ = load_truth(d, None)
    print(f"{a.dataset}: N {meta['N']}, d {meta['d']}, {len(Q)} queries; source rows within "
          f"{meta.get('norm_dev', float('nan')):.2g} of unit length, {meta.get('zero_rows', '?')} zero rows")
    best = np.array([float(Q[j] @ X[order[j, 0]].astype(np.float64)) for j in range(len(Q))])
    for kind in sorted(set(meta["query_kinds"])):
        b = best[[i for i, k in enumerate(meta["query_kinds"]) if k == kind]]
        print(f"  {kind} queries' best similarity: median {np.median(b):.4f}, max {b.max():.6f}; "
              f"{int((b >= 0.9999).sum())} of {len(b)} at 0.9999 or more (a copy of the query in the corpus)")
    fails = 0
    if a.f64:
        fails += check_f64(d, meta, X, Q, nq)
    if a.gt:
        src = DATASETS[a.dataset]["source"]
        if src == "deep1b":
            fails += bool(gt_deep(a, meta, X, Q, qids, order, knn))
        elif src == "msmarco":
            fails += bool(gt_msmarco(a, meta, d, X, Q, qids, order))
        else:
            print(f"  gt: none published for {src}")
    if a.nested:
        fails += nested(a, d, meta, X, a.nested)
    print(f"{a.dataset}: {'all checks passed' if not fails else f'{fails} checks FAILED'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
