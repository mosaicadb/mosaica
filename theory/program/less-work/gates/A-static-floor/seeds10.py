# Seven more k-means seeds (3..9) at 2,000 rows a cluster, by prep.py's own procedure and seeding
# (rng = default_rng(1000 * pc + seed); 200,000-row sample; core.py kmeans, 12 iterations), so that with prep's three
# there are ten. Output to WORK/<name>/part_pc2000_s<seed>.npz in prep's format.
#   python3 seeds10.py <name>
import sys
import numpy as np
from common import WORK, log


def kmeans(S, K, rng, iters=12):  # crates/liminal/tools/core.py, verbatim (as prep.py)
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = np.concatenate([(S[i:i + 50_000] @ C.T).argmax(1) for i in range(0, len(S), 50_000)])
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


name = sys.argv[1]; pc = 2000
X = np.load(f"/home/user/liminal-data/prep/{name}/corpus.npy", mmap_mode="r")
N = len(X)
for seed in range(3, 10):
    rng = np.random.default_rng(1000 * pc + seed)
    K = max(1, round(N / pc))
    sub = np.asarray(X[rng.choice(N, min(N, 200_000), replace=False)])
    C = kmeans(sub, K, rng)
    assign = np.concatenate([(np.asarray(X[i:i + 50_000]) @ C.T).argmax(1) for i in range(0, N, 50_000)])
    keep = np.unique(assign)
    remap = -np.ones(K, np.int64); remap[keep] = np.arange(len(keep))
    np.savez(f"{WORK}/{name}/part_pc{pc}_s{seed}.npz", C=C[keep], assign=remap[assign].astype(np.int32))
    cnt = np.bincount(remap[assign])
    log(f"{name} pc {pc} seed {seed}: K {len(keep)}, sizes min {cnt.min()} median {int(np.median(cnt))} max {cnt.max()}")
