# The leaf fit: a copy of a fit (tools/fit.py's output) whose clusters are k-means parts of the source's clusters,
# about LEAF rows each, with the source's clusters kept as routing parents. Each leaf is then an ordinary cluster for
# the build (its own centre, keys, codes, tables, W2 forms and support table row), in its parent's group; the
# approximate k-NN streams the parents and reads the leaves (v2::leaf::Routing). Rows stay inside their parent's block
# of Xs, ordered by leaf. Writes Xs.npy, perm.npy, cstart.npy, grp.npy, mq8.npy, msc.npy (the leaves'), meta.json (K =
# the leaves), routing_first.npy (each parent's first leaf, and the count), routing_mq8.npy and routing_msc.npy (the
# parents' centres); every other file of the fit is copied. No anchors.npy is written: the support table's anchors are
# the leaves' centres, as for any fit, which a build takes up to 4,096 of.
# usage: python3 -I leaf_fit.py SRC DST [--leaf 2000] [--seed 20261112] [--iters 20]
import argparse
import json
import os
import shutil

import numpy as np

SKIP = {"Xs.npy", "perm.npy", "cstart.npy", "grp.npy", "mq8.npy", "msc.npy", "meta.json", "anchors.npy", "anchors.json"}


def kmeans(x, s, rng, iters):
    """Labels in 0..s of the rows of x (f32): k-means++ seeding, then at most `iters` Lloyd iterations."""
    m = len(x)
    if m <= s:
        return np.arange(m)
    cen = np.empty((s, x.shape[1]), np.float32)
    cen[0] = x[rng.integers(m)]
    near = ((x - cen[0]) ** 2).sum(1, dtype=np.float64)
    for j in range(1, s):
        tot = near.sum()
        i = rng.choice(m, p=near / tot) if tot > 0 else rng.integers(m)
        cen[j] = x[i]
        near = np.minimum(near, ((x - cen[j]) ** 2).sum(1, dtype=np.float64))
    xx = (x.astype(np.float64) ** 2).sum(1)
    lab = None
    for _ in range(iters):
        d = xx[:, None] - 2 * (x @ cen.T).astype(np.float64) + (cen.astype(np.float64) ** 2).sum(1)[None, :]
        new = d.argmin(1)
        if lab is not None and (new == lab).all():
            break
        lab = new
        for j in range(s):
            sel = lab == j
            if sel.any():
                cen[j] = x[sel].mean(0, dtype=np.float64)
    return lab


def int8_rows(m):
    """Rows m (f64) as int8 times a scale per row, 127 the largest magnitude (as fit.py stores centres)."""
    sc = np.abs(m).max(1) / 127.0
    q = np.where(sc[:, None] > 0, np.round(m / np.where(sc > 0, sc, 1)[:, None]), 0).astype(np.int8)
    return q, sc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--leaf", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261112)
    ap.add_argument("--iters", type=int, default=20)
    a = ap.parse_args()
    meta = json.load(open(os.path.join(a.src, "meta.json")))
    if meta.get("xs") != "Xs.npy":
        raise SystemExit(f"{a.src}: the leaf fit needs a fit with its vectors in Xs.npy")
    os.makedirs(a.dst, exist_ok=True)
    xs = np.load(os.path.join(a.src, "Xs.npy"), mmap_mode="r")
    perm = np.load(os.path.join(a.src, "perm.npy"))
    cstart = np.load(os.path.join(a.src, "cstart.npy"))
    grp = np.load(os.path.join(a.src, "grp.npy"))
    mq8 = np.load(os.path.join(a.src, "mq8.npy"))
    msc = np.load(os.path.join(a.src, "msc.npy"))
    k = len(grp)
    out = np.lib.format.open_memmap(os.path.join(a.dst, "Xs.npy"), mode="w+", dtype=xs.dtype, shape=xs.shape)
    nperm = np.empty_like(perm)
    lstart, lgrp, lcen, first = [0], [], [], [0]
    for c in range(k):
        r0, r1 = int(cstart[c]), int(cstart[c + 1])
        x = np.asarray(xs[r0:r1], np.float32)
        s = int(min(255, max(1, round((r1 - r0) / a.leaf))))
        lab = kmeans(x, s, np.random.default_rng(a.seed * 1000003 + c), a.iters) if s > 1 else np.zeros(r1 - r0, np.int64)
        order = np.argsort(lab, kind="stable")
        out[r0:r1] = xs[r0:r1][order]
        nperm[r0:r1] = perm[r0:r1][order]
        for j in np.unique(lab):
            rows = x[lab == j]
            lstart.append(lstart[-1] + len(rows))
            lgrp.append(int(grp[c]))
            lcen.append(rows.mean(0, dtype=np.float64))
        first.append(len(lgrp))
    out.flush()
    del out
    q, sc = int8_rows(np.array(lcen))
    np.save(os.path.join(a.dst, "perm.npy"), nperm)
    np.save(os.path.join(a.dst, "cstart.npy"), np.array(lstart, np.int64))
    np.save(os.path.join(a.dst, "grp.npy"), np.array(lgrp, np.int64))
    np.save(os.path.join(a.dst, "mq8.npy"), q)
    np.save(os.path.join(a.dst, "msc.npy"), sc)
    np.save(os.path.join(a.dst, "routing_first.npy"), np.array(first, np.int64))
    np.save(os.path.join(a.dst, "routing_mq8.npy"), mq8)
    np.save(os.path.join(a.dst, "routing_msc.npy"), msc)
    for f in os.listdir(a.src):
        p = os.path.join(a.src, f)
        if f not in SKIP and os.path.isfile(p) and not f.startswith("routing_"):
            shutil.copy2(p, os.path.join(a.dst, f))
    meta["K"] = len(lgrp)
    meta["leaf_fit"] = dict(src=os.path.abspath(a.src), leaf=a.leaf, seed=a.seed, parents=k)
    json.dump(meta, open(os.path.join(a.dst, "meta.json"), "w"), indent=1)
    print(f"{a.dst}: {len(lgrp)} leaves of {k} clusters (rows {min(np.diff(lstart))}..{max(np.diff(lstart))})")


main()
