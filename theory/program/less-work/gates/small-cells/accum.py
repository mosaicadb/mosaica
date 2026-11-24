# One pass over the corpus per (dataset, seed): for every cell of every partition (flat and nested) and every test
# query, the exact mean score mu_c = q.m_c (m_c the mean of the cell's rows) and the exact spread sigma_c(q) (sd of
# q.x over the cell's rows), and the cell's mean vector m_c.
#   python3 accum.py <name> <seed> [flat|nest|both]
#   -> WORK/<name>/acc_<flat|nest>_pc<M>_s<seed>.npz {nc, mu (nQ x K), sig (nQ x K), m (K x n), parent (nested)}
import os, sys
import numpy as np
from common import WORK, PREP, SIZES, log, corpus_chunks, test_sets

name, seed = sys.argv[1], int(sys.argv[2])
which = sys.argv[3] if len(sys.argv) > 3 else "both"
ts = test_sets(name)
Q = np.concatenate([ts[k][0] for k in ts]).astype(np.float32)
nQ = len(Q)
P = []
for pc in SIZES:
    if which in ("flat", "both") or (which == "nest" and pc == 2000):
        f = f"{PREP}/{name}/part_pc{pc}_s{seed}.npz" if pc >= 1000 else f"{WORK}/{name}/flat_pc{pc}_s{seed}.npz"
        P.append(dict(tag=f"flat_pc{pc}", assign=np.load(f)["assign"]))
    if which in ("nest", "both") and pc < 2000:
        d = np.load(f"{WORK}/{name}/nest_pc{pc}_s{seed}.npz")
        P.append(dict(tag=f"nest_pc{pc}", assign=d["sub"], parent=d["parent"]))
for p in P:
    p["K"] = int(p["assign"].max()) + 1
    p["s1"] = np.zeros((p["K"], nQ), np.float32); p["s2"] = np.zeros((p["K"], nQ), np.float32)
    p["m"] = np.zeros((p["K"], Q.shape[1]), np.float64)
log(name, seed, [(p["tag"], p["K"]) for p in P])
for s, X in corpus_chunks(name, 10000):
    S = X @ Q.T
    S2 = S * S
    for p in P:
        a = p["assign"][s:s + len(X)]
        o = np.argsort(a, kind="stable"); ao = a[o]
        st = np.concatenate([[0], np.flatnonzero(np.diff(ao)) + 1])
        u = ao[st]
        p["s1"][u] += np.add.reduceat(S[o], st, axis=0)
        p["s2"][u] += np.add.reduceat(S2[o], st, axis=0)
        p["m"][u] += np.add.reduceat(X[o].astype(np.float64), st, axis=0)
    if s % 100000 == 0:
        log(s)
for p in P:
    nc = np.bincount(p["assign"], minlength=p["K"]).astype(np.float64)
    mu = p["s1"] / nc[:, None].astype(np.float32)
    var = p["s2"] / nc[:, None].astype(np.float32) - mu * mu
    extra = {"parent": p["parent"]} if "parent" in p else {}
    np.savez(f"{WORK}/{name}/acc_{p['tag']}_s{seed}.npz", nc=nc, mu=np.ascontiguousarray(mu.T),
             sig=np.ascontiguousarray(np.sqrt(np.maximum(var, 0)).T), m=(p["m"] / nc[:, None]).astype(np.float32),
             kinds=np.array(list(ts)), **extra)
    del p["s1"], p["s2"]
log("done")
