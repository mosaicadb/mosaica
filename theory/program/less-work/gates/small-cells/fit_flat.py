# Flat cells: spherical k-means at K = N / size, as prep.py fits (same seeding rule rng(1000*size + seed), the same
# `kmeans`), for sizes 31 to 500; sizes 1,000 and 2,000 are prep's own partitions, used as they are.
# Departure from prep, stated: at K > 5,000 the sample is min(N, 20 K) rows instead of 200,000 (prep's sample would
# leave 5 to 9 rows a centre at 31-row cells), and the iterations are 8 instead of 12 (cost).
#   python3 fit_flat.py <name> [sizes] [seeds] -> WORK/<name>/flat_pc<M>_s<seed>.npz {C, assign}
import os, sys
import numpy as np
from common import WORK, PREP, log, corpus_mm, kmeans, assign_corpus, compact

name = sys.argv[1]
sizes = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [500, 250, 125, 62, 31]
seeds = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0, 1, 2]
mm = corpus_mm(name); N = mm.shape[0]
for seed in seeds:
    for pc in sizes:
        out = f"{WORK}/{name}/flat_pc{pc}_s{seed}.npz"
        if os.path.exists(out):
            continue
        rng = np.random.default_rng(1000 * pc + seed)
        K = max(1, round(N / pc))
        ns = min(N, 200_000 if K <= 5000 else max(200_000, 20 * K))
        iters = 12 if K <= 5000 else 8
        idx = np.sort(rng.choice(N, ns, replace=False))
        sub = np.asarray(mm[idx]) if ns < N else np.asarray(mm[:])
        C = kmeans(sub, K, rng, iters)
        del sub
        a = assign_corpus(name, C)
        a, keep = compact(a, K)
        np.savez(out, C=C[keep], assign=a, sample=ns, iters=iters)
        cnt = np.bincount(a)
        log(f"{name} flat pc {pc} seed {seed}: K {len(keep)} sample {ns} iters {iters}; sizes min {cnt.min()} "
            f"median {int(np.median(cnt))} max {cnt.max()}")
