# Where the tail comes from, beyond per-row scales: the score standardised within finer units of the cluster.
#   gauss      the cluster's own mean and spread (as pass.py; a check)
#   keyshell8  each of 8 equal-count key shells' own mean and spread (contiguous key ranges)
#   sub16      each of gate A's 16 k-means sub-cells' own mean and spread (directional sub-structure; seed 0)
#   p64        location mu_c + q.P64 r_i (the cluster's top-64 principal directions), the rest's pair spread
#   excl100    as gauss, but the query's true 100 nearest rows removed from the histogram (is the tail the
#              neighbourhood of q itself?)
# Histograms by query set and the cluster's static rank stratum, as pass.py. IDEALISED (exact unit statistics).
#   python3 tailsrc.py <name> <pc>   (seed 0)  -> WORK/<name>/tailsrc_pc<pc>.npz
import sys
import numpy as np
from common import PREP, GA, WORK, STRATA_EDGES, ZLO, ZW, ZNB, log, meta, part_path, query_sets, ranks_of

name, pc = sys.argv[1], int(sys.argv[2])
qs = query_sets(name)
names = list(qs)
Qall = np.concatenate([qs[k][0] for k in names]).astype(np.float32)
nQ, n = Qall.shape; nsets = len(names)
sid = np.concatenate([np.full(len(qs[k][0]), i) for i, k in enumerate(names)])
selfid = np.concatenate([qs[k][4] if qs[k][4] is not None else np.full(len(qs[k][0]), -1) for k in names])
P = np.load(part_path(name, pc, 0)); C = P["C"].astype(np.float32); assign = P["assign"].astype(np.int64)
K = len(C)
sub = np.load(f"{GA}/{name}/sub_pc{pc}_s0.npz")["sub"].astype(np.int64)
A = np.load(f"{GA}/{name}/acc_pc{pc}_s0.npz")
rk, _ = ranks_of(A["mu"].astype(np.float64) + 3 * A["sig"].astype(np.float64))
cs = (sid[:, None] * 6 + np.digitize(rk, STRATA_EDGES)).astype(np.int64)
# the 100 nearest rows of each query (truth has 100)
t_q, t_row = [], []
o = 0
for k in names:                    # training pseudo-queries have only their 10 nearest rows
    T_ = qs[k][1][:, :100].astype(np.int64)
    t_q.append(np.repeat(np.arange(o, o + len(T_)), T_.shape[1])); t_row.append(T_.ravel()); o += len(T_)
t_q = np.concatenate(t_q); t_row = np.concatenate(t_row); t_c = assign[t_row]
t_ord = np.argsort(t_c, kind="stable"); t_st = np.searchsorted(t_c[t_ord], np.arange(K + 1))
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
perm = np.argsort(assign, kind="stable"); cst = np.searchsorted(assign[perm], np.arange(K + 1))
VAR = ["gauss", "keyshell8", "sub16", "p64", "excl100"]
hist = np.zeros((len(VAR), nsets * 6 * ZNB), np.int64)
# per row: how many queries of each set put it at z >= 3 and z >= 4 in its own cluster (a learned per-row propensity
# when counted over training queries)
events = np.zeros((nsets, 2, len(assign)), np.int32)


def addh(vi, Z, csc, mask=None):
    b = np.clip(((Z - ZLO) / ZW).astype(np.int64), 0, ZNB - 1)
    code = csc[:, None] * ZNB + b
    if mask is not None:
        code = code[mask]
    hist[vi] += np.bincount(code.ravel(), minlength=nsets * 6 * ZNB)


def within(S, groups):
    Z = np.empty_like(S)
    for g in np.unique(groups):
        cols = np.nonzero(groups == g)[0]
        if len(cols) < 2:
            Z[:, cols] = 0; continue
        x = S[:, cols]
        Z[:, cols] = (x - x.mean(1, keepdims=True)) / (x.std(1, keepdims=True) + 1e-12)
    return Z


for c in range(K):
    idx = perm[cst[c]:cst[c + 1]]; nc_ = len(idx)
    Xc = np.asarray(X[idx], dtype=np.float32)
    S = Qall @ Xc.T
    sl = np.nonzero(np.isin(selfid, idx))[0]
    if len(sl):
        li = np.searchsorted(idx, selfid[sl])
        S[sl, li] = (S[sl].sum(1) - S[sl, li]) / max(nc_ - 1, 1)
    csc = cs[:, c]
    mu = S.mean(1, keepdims=True); sd = S.std(1, keepdims=True) + 1e-12
    Z0 = (S - mu) / sd
    addh(0, Z0, csc)
    for si in range(nsets):
        zz = Z0[sid == si]
        events[si, 0, idx] = (zz >= 3).sum(0); events[si, 1, idx] = (zz >= 4).sum(0)
    a = Xc @ C[c]; ko = np.argsort(a, kind="stable")
    shell = np.empty(nc_, np.int64)
    for j, p in enumerate(np.array_split(ko, 8)):
        shell[p] = j
    addh(1, within(S, shell), csc)
    addh(2, within(S, sub[idx]), csc)
    R = Xc - Xc.mean(0)
    if nc_ > 65:
        ev, V = np.linalg.eigh((R.T @ R).astype(np.float64)); V = V[:, -64:].astype(np.float32)
        Y = S - mu - (Qall @ V) @ (R @ V).T
        addh(3, (Y - Y.mean(1, keepdims=True)) / (Y.std(1, keepdims=True) + 1e-12), csc)
    mask = np.ones_like(S, bool)
    tt = t_ord[t_st[c]:t_st[c + 1]]
    mask[t_q[tt], np.searchsorted(idx, t_row[tt])] = False
    addh(4, Z0, csc, mask)
    if c % 100 == 0:
        log(name, pc, "cluster", c, "/", K)
np.savez(f"{WORK}/{name}/tailsrc_pc{pc}.npz", names=np.array(names), variants=np.array(VAR),
         hist=hist.reshape(len(VAR), nsets, 6, ZNB), events=events)
log("done")
