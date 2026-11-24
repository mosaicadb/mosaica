# Exact 10 nearest corpus rows (self excluded) of 5,000 random corpus rows.
# Used for (a) the in-distribution training queries where prep has none (yahoo, LAION images), (b) the
# build-time functional "share of a row's 10 nearest rows in its own cluster", (c) propensity counts.
#   python3 knn_sample.py <name>      -> WORK/<name>/sample_nn.npz {rows, nn (5000x10), sc}
import os, sys
import numpy as np
from common import WORK, log, corpus_chunks, rows

name = sys.argv[1]
os.makedirs(f"{WORK}/{name}", exist_ok=True)
mm = np.load(f"/home/user/liminal-data/prep/{name}/corpus.npy", mmap_mode="r")
N = mm.shape[0]; del mm
rng = np.random.default_rng(11)
idx = np.sort(rng.choice(N, 5000, replace=False))
Qs = rows(name, idx)
B = 11
best_s = np.full((len(idx), B), -np.inf, np.float32)
best_i = np.zeros((len(idx), B), np.int64)
for s, Xc in corpus_chunks(name, 10000):   # 10k rows: argpartition indices stay under 0.5 GB
    S = Qs @ Xc.T                                    # 5000 x chunk
    p = np.argpartition(-S, B, axis=1)[:, :B]
    cs = np.take_along_axis(S, p, 1)
    allS = np.concatenate([best_s, cs], 1); allI = np.concatenate([best_i, p + s], 1)
    o = np.argsort(-allS, 1)[:, :B]
    best_s = np.take_along_axis(allS, o, 1); best_i = np.take_along_axis(allI, o, 1)
    if s % 200000 == 0:
        log(name, s)
nn = np.zeros((len(idx), 10), np.int64); sc = np.zeros((len(idx), 10), np.float32)
for j in range(len(idx)):
    keep = best_i[j] != idx[j]
    nn[j] = best_i[j][keep][:10]; sc[j] = best_s[j][keep][:10]
np.savez(f"{WORK}/{name}/sample_nn.npz", rows=idx, nn=nn.astype(np.int32), sc=sc)
log("done; self found in top-11 for", int((best_i == idx[:, None]).any(1).sum()), "of", len(idx))
