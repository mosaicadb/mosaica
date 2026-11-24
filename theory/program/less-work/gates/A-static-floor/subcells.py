# Split every cluster of the seed-0 partitions into (up to) 16 sub-cells, by the same spherical k-means as the build
# (crates/liminal/tools/core.py `kmeans`, 12 iterations), run on all of the cluster's rows. The sub-cells are used
# only as a richer *summary* of a cluster for ordering whole clusters (Measurement 4); rows are still read whole.
#   python3 subcells.py <name>   -> WORK/<name>/sub_pc<M>_s0.npz {sub (N int32 global sub-cell id), parent (S int32)}
import sys
import numpy as np
from common import WORK, PCS, log, part_path

S_PER = 16


def kmeans(S, K, rng, iters=12):  # crates/liminal/tools/core.py, verbatim
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = np.concatenate([(S[i:i + 50_000] @ C.T).argmax(1) for i in range(0, len(S), 50_000)])
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


name = sys.argv[1]
mm = np.load(f"/home/user/liminal-data/prep/{name}/corpus.npy", mmap_mode="r")
N = mm.shape[0]
for pc in PCS:
    assign = np.load(part_path(name, pc, 0))["assign"]
    K = assign.max() + 1
    order = np.argsort(assign, kind="stable")
    bounds = np.searchsorted(assign[order], np.arange(K + 1))
    sub = np.empty(N, np.int32); parent = []
    nxt = 0
    rng = np.random.default_rng(77 + pc)
    for c in range(K):
        idx = order[bounds[c]:bounds[c + 1]]
        X = np.asarray(mm[idx])
        s = int(min(S_PER, max(1, len(idx) // 8)))
        C = kmeans(X, s, rng) if s > 1 else X.mean(0, keepdims=True)
        a = (X @ C.T).argmax(1)
        keep = np.unique(a); remap = -np.ones(s, np.int64); remap[keep] = np.arange(len(keep))
        sub[idx] = nxt + remap[a]
        parent += [c] * len(keep); nxt += len(keep)
    np.savez(f"{WORK}/{name}/sub_pc{pc}_s0.npz", sub=sub, parent=np.array(parent, np.int32))
    log(name, pc, "clusters", K, "sub-cells", nxt)
