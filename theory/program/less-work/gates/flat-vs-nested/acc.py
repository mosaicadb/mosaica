# Per-cell statistics for every partition this measurement reads, for one (dataset, seed): the gate's accum.py
# (mean score mu_c = q.m_c, spread sigma_c = sd of q.x over the cell's rows, mean vector m_c), in one pass over the
# corpus, for the tags whose file does not exist in the gate's working directory or ours. Accumulated in float64.
#   python3 acc.py <name> <seed>  -> WORK/<name>/acc_<flat|nest>_pc<M>_s<seed>.npz {nc, mu, sig, m, kinds, [parent]}
import os, sys
import numpy as np
from fvn_common import WORK, PREP, FLAT_SIZES, NEST_SIZES, log, corpus_chunks, kinds, acc_path, flat_part_path, nest_part_path

name, seed = sys.argv[1], int(sys.argv[2])
ks = kinds(name)
Q = np.concatenate([np.load(f"{PREP}/{name}/q_{k}.npy") for k in ks]).astype(np.float32); nQ = len(Q)
P = []
for pc in FLAT_SIZES:
    tag = f"flat_pc{pc}"
    if not os.path.exists(acc_path(name, tag, seed)):
        P.append(dict(tag=tag, assign=np.load(flat_part_path(name, pc, seed))["assign"]))
for pc in NEST_SIZES:
    tag = f"nest_pc{pc}"
    if not os.path.exists(acc_path(name, tag, seed)):
        d = np.load(nest_part_path(name, pc, seed))
        P.append(dict(tag=tag, assign=d["sub"], parent=d["parent"]))
if not P:
    log("nothing to do"); sys.exit(0)
for p in P:
    p["K"] = int(p["assign"].max()) + 1
    p["s1"] = np.zeros((p["K"], nQ)); p["s2"] = np.zeros((p["K"], nQ)); p["m"] = np.zeros((p["K"], Q.shape[1]))
log(name, seed, [(p["tag"], p["K"]) for p in P])
for s, X in corpus_chunks(name, 10000):
    S = (X @ Q.T).astype(np.float64)
    S2 = S * S
    for p in P:
        a = p["assign"][s:s + len(X)]
        o = np.argsort(a, kind="stable"); ao = a[o]
        st = np.concatenate([[0], np.flatnonzero(np.diff(ao)) + 1]); u = ao[st]
        p["s1"][u] += np.add.reduceat(S[o], st, axis=0)
        p["s2"][u] += np.add.reduceat(S2[o], st, axis=0)
        p["m"][u] += np.add.reduceat(X[o].astype(np.float64), st, axis=0)
    if s % 200000 == 0:
        log(s)
for p in P:
    nc = np.bincount(p["assign"], minlength=p["K"]).astype(np.float64)
    mu = p["s1"] / nc[:, None]
    sig = np.sqrt(np.maximum(p["s2"] / nc[:, None] - mu * mu, 0))
    extra = {"parent": p["parent"]} if "parent" in p else {}
    out = f"{WORK}/{name}/acc_{p['tag']}_s{seed}.npz"
    np.savez(out + ".tmp.npz", nc=nc, mu=np.ascontiguousarray(mu.T, dtype=np.float32), sig=np.ascontiguousarray(sig.T, dtype=np.float32),
             m=(p["m"] / nc[:, None]).astype(np.float32), kinds=np.array(ks), **extra)
    os.replace(out + ".tmp.npz", out)
    del p["s1"], p["s2"]
    log("wrote", out)
