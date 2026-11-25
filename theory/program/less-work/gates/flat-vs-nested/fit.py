# Flat partitions of 250 and 500 rows a cell for the seeds the small-cells gate did not fit: the gate's fit_flat.py
# recipe unchanged (spherical k-means of prep.py, rng(1000 * size + seed), K = N / size, 200,000-row sample and 12
# iterations at K <= 5,000), written to this measurement's scratch. Existing gate fits are used as they are.
#   python3 fit.py <name> [sizes] [seeds]  -> WORK/<name>/flat_pc<M>_s<seed>.npz {C, assign}
import os, sys
import numpy as np
from fvn_common import WORK, PREP, GATE, log, kmeans, argmax_chunked, corpus_chunks

name = sys.argv[1]
sizes = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [250, 500]
seeds = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0, 1, 2]
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N = mm.shape[0]
for seed in seeds:
    for pc in sizes:
        out = f"{WORK}/{name}/flat_pc{pc}_s{seed}.npz"
        if os.path.exists(out) or os.path.exists(f"{GATE}/{name}/flat_pc{pc}_s{seed}.npz"):
            continue
        rng = np.random.default_rng(1000 * pc + seed)
        K = max(1, round(N / pc))
        ns = min(N, 200_000 if K <= 5000 else max(200_000, 20 * K))
        iters = 12 if K <= 5000 else 8
        idx = np.sort(rng.choice(N, ns, replace=False))
        sub = np.asarray(mm[idx])
        C = kmeans(sub, K, rng, iters)
        del sub
        a = np.concatenate([argmax_chunked(X, C) for _, X in corpus_chunks(name)]).astype(np.int32)
        keep = np.unique(a); remap = -np.ones(K, np.int64); remap[keep] = np.arange(len(keep))
        a = remap[a].astype(np.int32)
        np.savez(out + ".tmp.npz", C=C[keep], assign=a, sample=ns, iters=iters)
        os.replace(out + ".tmp.npz", out)
        cnt = np.bincount(a)
        log(f"{name} flat pc {pc} seed {seed}: K {len(keep)}; sizes min {cnt.min()} median {int(np.median(cnt))} max {cnt.max()}")
