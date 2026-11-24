# Nested cells ("leaves"): every cluster of prep's 2,000-row partition (seeds 0, 1, 2) split by the same spherical
# k-means (12 iterations, on all of the cluster's rows, as gate A's subcells.py) into round(n_c / size) sub-cells,
# for sizes 31 to 1,000. Sub-cells are numbered globally; parent[s] is the 2,000-row cluster of sub-cell s.
#   python3 fit_nested.py <name> [seeds] -> WORK/<name>/nest_pc<M>_s<seed>.npz {sub, parent, C (unit sub-centres)}
import os, sys
import numpy as np
from common import WORK, PREP, log, corpus_mm, kmeans

SUBS = [31, 62, 125, 250, 500, 1000]
name = sys.argv[1]
seeds = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0, 1, 2]
mm = corpus_mm(name); N = mm.shape[0]
for seed in seeds:
    if all(os.path.exists(f"{WORK}/{name}/nest_pc{m}_s{seed}.npz") for m in SUBS):
        continue
    assign = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
    K = assign.max() + 1
    order = np.argsort(assign, kind="stable")
    bounds = np.searchsorted(assign[order], np.arange(K + 1))
    res = {m: dict(sub=np.empty(N, np.int32), parent=[], C=[], nxt=0) for m in SUBS}
    rng = np.random.default_rng(5000 + seed)
    for c in range(K):
        idx = order[bounds[c]:bounds[c + 1]]
        X = np.asarray(mm[idx])
        for m in SUBS:
            r = res[m]
            s = int(max(1, round(len(idx) / m)))
            if s > 1:
                C = kmeans(X, s, rng)
            else:
                C = X.mean(0, keepdims=True); C /= np.linalg.norm(C)
            a = (X @ C.T).argmax(1)
            keep = np.unique(a); remap = -np.ones(s, np.int64); remap[keep] = np.arange(len(keep))
            r["sub"][idx] = r["nxt"] + remap[a]
            r["parent"] += [c] * len(keep); r["C"].append(C[keep]); r["nxt"] += len(keep)
        if c % 50 == 0:
            log(name, seed, "cluster", c, "of", K)
    for m in SUBS:
        r = res[m]
        np.savez(f"{WORK}/{name}/nest_pc{m}_s{seed}.npz", sub=r["sub"], parent=np.array(r["parent"], np.int32),
                 C=np.concatenate(r["C"]).astype(np.float32))
        log(name, "nested", m, "seed", seed, "sub-cells", r["nxt"])
