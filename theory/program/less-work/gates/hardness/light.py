# A light pass over a partition: for every (query, cluster) pair the exact mu_c, sigma_c(q) and the cluster's 10 best
# scores, for the test and training query sets of the cluster-law gate (same order, same self-exclusion of corpus-row
# queries as cluster-law/pass.py). Used for LAION at 1,000 rows a cluster, which the cluster-law gate did not pass.
#   python3 light.py <name> <pc> <seed>  -> WORK/hardness/<name>/light_pc<pc>_s<seed>.npz
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cluster-law"))
from common import PREP, meta, part_path, query_sets  # noqa: E402

name, pc, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
T0 = time.time()
out = f"/home/user/liminal-data/work/hardness/{name}"
os.makedirs(out, exist_ok=True)
qs = query_sets(name)
names = list(qs); kinds = list(meta(name)["kinds"])
Qall = np.concatenate([qs[k][0] for k in names]).astype(np.float32)
sid = np.concatenate([np.full(len(qs[k][0]), i) for i, k in enumerate(names)])
selfid = np.concatenate([qs[k][4] if qs[k][4] is not None else np.full(len(qs[k][0]), -1) for k in names])
P = np.load(part_path(name, pc, seed))
assign = P["assign"].astype(np.int64)
K = int(assign.max()) + 1
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
perm = np.argsort(assign, kind="stable")
cstart = np.r_[0, np.cumsum(np.bincount(assign, minlength=K))]
nQ = len(Qall)
MU = np.zeros((nQ, K), np.float32); SD = np.zeros((nQ, K), np.float32)
TOP = np.full((nQ, K, 10), -np.inf, np.float32)
nc = np.zeros(K)
for c in range(K):
    idx = np.sort(perm[cstart[c]:cstart[c + 1]])
    n_ = len(idx); nc[c] = n_
    S = Qall @ np.asarray(X[idx], np.float32).T
    sl = np.nonzero(np.isin(selfid, idx))[0]
    if len(sl):
        li = np.searchsorted(idx, selfid[sl])
        S[sl, li] = (S[sl].sum(1) - S[sl, li]) / max(n_ - 1, 1)       # a corpus-row query does not count itself
    MU[:, c] = S.mean(1); SD[:, c] = S.std(1) + 1e-12
    t = np.partition(S, n_ - 10, axis=1)[:, -10:] if n_ >= 10 else np.c_[S, np.full((nQ, 10 - n_), -np.inf)]
    TOP[:, c] = -np.sort(-t, axis=1)
    if c % 100 == 0:
        print(f"[{time.time() - T0:6.1f}s] cluster {c}/{K}", flush=True)
np.savez(f"{out}/light_pc{pc}_s{seed}.npz", names=np.array(names), kinds=np.array(kinds), sid=sid, nc=nc, MU=MU, SD=SD,
         top10=TOP)
print(f"[{time.time() - T0:6.1f}s] done", flush=True)
