# The leaves validation's LAION prep (liminal-leaves phase 4a): one population, the first 10 parts of LAION-400M
# (9,646,707 rows), stored once as corpus16.npy in the largest size's directory; every smaller size is a nested,
# part-stratified subset of it (the same rows prep_scale.py takes, seeded by part), stored as rows.npy (population
# rows, ascending; entity i of the size is its i-th row) with its own truth. Queries: 1,000 text embeddings of part 0
# and 1,000 image embeddings of part 10 (outside the population), and a learn sample of 50,000 of each, disjoint from
# the queries (as prep_scale.py draws them). Truth: per size, every query's top 100 (order.npy) and the k-NN boundaries
# (knn_thr.npy, k 10 and 100); the threshold boundaries (thresholds.npy at shares 0.01% and 1%) for the 200-query
# subset that exact and threshold queries run on (meta exact_queries: text 0-99, image 1000-1099), NaN elsewhere.
# usage: python3 -I prep_leaves.py DATA [--download DIR]
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datasets import LAION_URL  # noqa: E402
from prep_scale import SEED, BLOCK, TopK, mid, download, npy_header, log  # noqa: E402

PARTS = 10
SIZES = {"lp-0.48m": 0.05, "lp-0.96m": 0.1, "lp-1.93m": 0.2, "lp-2.5m": 0.26, "lp-4.82m": 0.5, "lp-7.5m": 0.78,
         "lp-9.65m": 1.0}
POP = "lp-9.65m"
NQ = dict(text=1000, image=1000)
LEARN = dict(text=50_000, image=50_000)
IMAGE_PART = 10
KS = [10, 100]
SHARES = [1e-4, 1e-2]
SUBSET = list(range(0, 100)) + list(range(1000, 1100))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--download", default="")
    a = ap.parse_args()
    t0 = time.time()
    dl = a.download or os.path.join(a.data, "download", "laion")
    counts, d = [], None
    for i in range(PARTS):
        shape, _ = npy_header(LAION_URL.format(kind="img", part=i))
        counts.append(shape[0])
        d = shape[1]
    sizes = sorted(SIZES, key=lambda s: -SIZES[s])
    take = {s: [int(round(SIZES[s] * c)) for c in counts] for s in sizes}
    N = {s: sum(take[s]) for s in sizes}
    log(f"population {sum(counts)} rows, {d} dimensions; sizes {N}")
    # queries and learn sample, as prep_scale.py draws them
    tf = download(LAION_URL.format(kind="text", part=0), os.path.join(dl, "text_emb_0.npy"))
    T = np.load(tf, mmap_mode="r")
    pick = np.random.default_rng(SEED).permutation(T.shape[0])[:NQ["text"] + LEARN["text"]]
    qids = [np.sort(pick[:NQ["text"]])]
    Q = [np.asarray(T[qids[0]], dtype=np.float64)]
    L = [np.asarray(T[np.sort(pick[NQ["text"]:])], dtype=np.float32)]
    del T
    os.remove(tf)
    imf = download(LAION_URL.format(kind="img", part=IMAGE_PART), os.path.join(dl, f"img_emb_{IMAGE_PART}.npy"))
    I = np.load(imf, mmap_mode="r")
    pick = np.random.default_rng(SEED + 1).permutation(I.shape[0])[:NQ["image"] + LEARN["image"]]
    qids.append(np.sort(pick[:NQ["image"]]))
    Q.append(np.asarray(I[qids[1]], dtype=np.float64))
    L.append(np.asarray(I[np.sort(pick[NQ["image"]:])], dtype=np.float32))
    del I
    os.remove(imf)
    Q = np.concatenate(Q)
    Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    L = np.concatenate(L)
    L /= np.linalg.norm(L, axis=1, keepdims=True)
    Q32 = Q.astype(np.float32)
    nq = len(Q)
    sub = np.array(SUBSET)
    pdir = os.path.join(a.data, "prep", POP)
    os.makedirs(pdir, exist_ok=True)
    np.save(os.path.join(pdir, "learn.npy"), L)
    del L
    corpus = np.lib.format.open_memmap(os.path.join(pdir, "corpus16.npy.part"), mode="w+", dtype=np.float16, shape=(N[POP], d))
    tops = {s: TopK(nq, max(KS) + 1) for s in sizes}
    big = {s: TopK(len(sub), round(max(SHARES) * N[s]) + 1) for s in sizes}
    rows = {s: [] for s in sizes}
    offs = {s: 0 for s in sizes}
    popoff = 0
    for i in range(PARTS):
        tp = time.time()
        pf = download(LAION_URL.format(kind="img", part=i), os.path.join(dl, f"img_emb_{i}.npy"))
        A = np.load(pf, mmap_mode="r")
        assert A.shape == (counts[i], d), (A.shape, counts[i])
        perm = np.random.default_rng(SEED + i).permutation(counts[i])
        prow = np.sort(perm[:take[POP][i]])
        rank = np.empty(counts[i], np.int64)
        rank[perm] = np.arange(counts[i])
        for b0 in range(0, len(prow), BLOCK):
            r = prow[b0:b0 + BLOCK]
            X = np.asarray(A[r], dtype=np.float32)
            X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
            X16 = X.astype(np.float16)
            gpop = popoff + np.arange(len(r))
            corpus[popoff:popoff + len(r)] = X16
            sims = Q32 @ X16.astype(np.float32).T
            for s in sizes:
                keep = rank[r] < take[s][i]
                n = int(keep.sum())
                if n == 0:
                    continue
                g = offs[s] + np.arange(n)
                rows[s].append(gpop[keep])
                sk = sims[:, keep]
                tops[s].add(sk, g)
                big[s].add(sk[sub], g)
                offs[s] += n
            popoff += len(r)
        del A
        os.remove(pf)
        log(f"part {i}: {counts[i]} rows in {time.time() - tp:.0f} s")
    corpus.flush()
    del corpus
    os.replace(os.path.join(pdir, "corpus16.npy.part"), os.path.join(pdir, "corpus16.npy"))
    kinds = ["text"] * NQ["text"] + ["image"] * NQ["image"]
    for s in sizes:
        assert offs[s] == N[s], (s, offs[s], N[s])
        out = os.path.join(a.data, "prep", s)
        os.makedirs(out, exist_ok=True)
        np.save(os.path.join(out, "queries.npy"), Q)
        np.save(os.path.join(out, "query_ids.npy"), np.concatenate(qids))
        if s != POP:
            np.save(os.path.join(out, "rows.npy"), np.concatenate(rows[s]).astype(np.int64))
            if not os.path.exists(os.path.join(out, "learn.npy")):
                os.symlink(os.path.join("..", POP, "learn.npy"), os.path.join(out, "learn.npy"))
        sv, iv = tops[s].sorted()
        np.save(os.path.join(out, "order.npy"), iv[:, :100].astype(np.int32))
        np.save(os.path.join(out, "knn_thr.npy"), np.stack([mid(sv, k) for k in KS], 1).astype(np.float64))
        bv, _ = big[s].sorted()
        th = np.full((nq, len(SHARES)), np.nan)
        th[sub] = np.stack([mid(bv, round(x * N[s])) for x in SHARES], 1)
        np.save(os.path.join(out, "thresholds.npy"), th)
        meta = dict(name=s, N=N[s], d=d, nq=nq, query_kinds=kinds, k=KS, shares=SHARES, filters={},
                    source="laion-scale", ood=True, scale=True, truth_queries=list(range(nq)), order_depth=100,
                    parts=PARTS, fraction=SIZES[s], exact_queries=SUBSET, population=None if s == POP else POP,
                    learn=LEARN, query_source=dict(text=dict(file="text_emb_0.npy", rows=qids[0].tolist()),
                                                    image=dict(file=f"img_emb_{IMAGE_PART}.npy", rows=qids[1].tolist())),
                    truth="streaming top-K per query in f32 over the stored f16 vectors; thresholds for exact_queries only")
        json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
        log(f"{s}: N {N[s]}")
    log(f"prepared in {time.time() - t0:.0f} s")


main()
