# Export, for every test and training query of a dataset, every cluster's mu_c and sigma_c(q) on one library index:
#   the library's own (pyliminal Index.centre_stats: the int8 centres' q.m and sigma from the 16 stored directions and
#   the rest, exactly as approximate k-NN computes them), and
#   the exact ones from the corpus rows of the same clusters (Index.entity_clusters): mu = q.(cluster mean),
#   sigma = sqrt(q' Sigma_c q), Sigma_c the clusters' covariance about its mean (1/n_c), as the gates computed them.
#   python3 export.py <name> <index name under IDX>  ->  WORK/<name>/<index name>/stats.npz
import os, sys
import numpy as np
from common4 import PREP, WORK, IDX, log, query_sets

import pyliminal

name, iname = sys.argv[1], sys.argv[2]
out = f"{WORK}/{name}/{iname}"
os.makedirs(out, exist_ok=True)
ix = pyliminal.Index(f"{IDX}/{iname}")
n_pad, K = ix.dim, ix.clusters
ecl = np.asarray(ix.entity_clusters(), dtype=np.int64)
log("index", iname, "K", K, "dim", n_pad, "rows", ix.n)
assert (ecl >= 0).all(), "an entity in no cluster"
qs = query_sets(name)

sets = []                                     # (label, Q)
for kind, d in qs.items():
    for role in ("test", "train"):
        sets.append((f"{role}_{kind}", d[role][0]))
Qall = np.concatenate([Q for _, Q in sets]).astype(np.float32)
d0 = Qall.shape[1]
MU_L = np.empty((len(Qall), K)); SD_L = np.empty((len(Qall), K))
for i, q in enumerate(Qall):
    qp = np.zeros(n_pad, np.float32); qp[:d0] = q
    mu, sg, nc = ix.centre_stats(qp)
    MU_L[i] = mu; SD_L[i] = sg
    if i % 1000 == 0:
        log("library stats", i)
nc = np.asarray(nc, np.int64)
assert (np.bincount(ecl, minlength=K) == nc).all()

# exact statistics from the corpus rows of each cluster
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
assert len(X) == len(ecl), (len(X), len(ecl))
order = np.argsort(ecl, kind="stable")
starts = np.concatenate([[0], np.cumsum(nc)])
MU_E = np.empty((len(Qall), K)); SD_E = np.empty((len(Qall), K))
Q64 = Qall.astype(np.float64)
CH = 200_000
Xs = np.empty((len(X), d0), np.float32)
for b in range(0, len(X), CH):                 # rows in cluster order, read in sorted chunks
    idx = order[b:b + CH]
    s = np.argsort(idx)
    Xs[b:b + CH][s] = np.asarray(X[idx[s]], np.float32)
log("corpus in cluster order")
for c in range(K):
    Xc = Xs[starts[c]:starts[c + 1]].astype(np.float64)
    m = Xc.mean(0)
    R = Xc - m
    S = R.T @ R / len(Xc)
    MU_E[:, c] = Q64 @ m
    SD_E[:, c] = np.sqrt(np.maximum(np.einsum("ij,ij->i", Q64 @ S, Q64), 0))
    if c % 100 == 0:
        log("exact stats cluster", c)
del Xs
labels = np.concatenate([np.full(len(Q), j) for j, (_, Q) in enumerate(sets)])
np.savez(f"{out}/stats.npz", names=np.array([s for s, _ in sets]), sid=labels, nc=nc, ecl=ecl.astype(np.int32),
         MU_L=MU_L, SD_L=SD_L, MU_E=MU_E, SD_E=SD_E)
log("written", out)
