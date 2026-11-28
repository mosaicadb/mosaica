# Spherical k-means fit of one nested size (common.py's layout): centres, each row's cluster and key ahat = x.mhat.
# usage: python3 -I fit.py DS SIZE_INDEX [--S ROWS_PER_CLUSTER] [--seed SEED]
# K = round(N / S), S by study B's rule (max(1,500, sqrt N)) unless given. faiss trains on at most 256 rows a centre
# (a uniform sample), then every row is assigned to its nearest centre by inner product, and the centres are recomputed
# once as the normalised means of their rows (a final Lloyd step over all rows, so they are the rows' own centres).
# This is not the library's fit (crates/liminal/src/fit.rs); the study needs a partition of the same granularity.
import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("ds")
ap.add_argument("size", type=int)
ap.add_argument("--S", type=int, default=0)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()

t0 = time.time()
sz = C.sizes(a.ds)[a.size]
X = C.corpus(a.ds)
rows = C.rows_of(a.ds, a.size)
N = len(rows)
S = a.S or C.rule_s(N)
K = max(1, int(round(N / S)))
out = os.path.join(C.ds_dir(a.ds), f"fit_{sz['name']}_s{S}_{a.seed}")
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(a.seed)
sample = np.sort(rng.choice(N, min(N, 256 * K), replace=False))
P = np.asarray(X[rows[sample]], dtype=np.float32)
cent = C.skmeans(P, K, a.seed)
del P
print(f"{sz['name']}: N {N}, S {S}, K {K}; trained in {time.time() - t0:.0f} s", flush=True)

assign = np.empty(N, np.int32)
sums = np.zeros((K, X.shape[1]))
for s, B in C.chunks(X, rows):
    i, _ = C.nearest(cent, B)
    assign[s:s + len(B)] = i
    if K > 4096:
        np.add.at(sums, i, B.astype(np.float64))
    else:
        oh = np.zeros((len(B), K), np.float32)
        oh[np.arange(len(B)), i] = 1
        sums += (oh.T @ B).astype(np.float64)
cnt = np.bincount(assign, minlength=K)
empty = cnt == 0
cent2 = C.unit(np.where(empty[:, None], cent, sums))
ahat = np.empty(N)
for s, B in C.chunks(X, rows):
    ahat[s:s + len(B)] = np.einsum("ij,ij->i", B.astype(np.float64), cent2[assign[s:s + len(B)]])
np.save(os.path.join(out, "centres.npy"), cent2)
np.save(os.path.join(out, "assign.npy"), assign)
np.save(os.path.join(out, "ahat.npy"), ahat)
C.save_json(os.path.join(out, "meta.json"), dict(ds=a.ds, size=sz["name"], N=int(N), S=S, K=K, seed=a.seed,
                                                  empty=int(empty.sum()), min_rows=int(cnt.min()),
                                                  max_rows=int(cnt.max()), secs=round(time.time() - t0)))
print(f"done in {time.time() - t0:.0f} s; rows a cluster {cnt.min()}-{cnt.max()}, empty {empty.sum()}", flush=True)
