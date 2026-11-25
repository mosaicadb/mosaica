# Measurement 6: the exact modes. Rows left undecided by the cluster cut (Proposition 1.7.1) and the key's sorted range
# (Lemmas 1.7.2 to 1.7.4, exact-key form (d)) of theory/01-certificates.md, when each row's reference point is
#   parent      its 2,000-row parent's centre (prep's partition, seed 0; the parent's mean row, direction m_hat);
#   nest<b>     its nested sub-cell's exact centre (mean row), b = 500, 125, 31;
#   comp<b>     its composed centre: parent mean + shared residual codeword (compose.py's 'add', G = G_lim, raw basis,
#               refitted here the same way), cell membership by nearest codeword, b = 500, 125, 31.
# The key is recomputed against each reference direction: a_hat = x . m_hat. Arithmetic: float64 from the f32 rows, no
# rounding allowances, R^2 = the largest ||x||^2 of the corpus. Two readers: 'range' = the annulus bound (i) alone
# (no support table); 'table' = the cut and bounds (i) and (ii) with a support table whose anchors are the 2,000-row
# parents' centre directions (the same anchors for every arrangement), the query's anchor its nearest one, the table's
# extremes exact per cell. A cell is 'cut' if Proposition 1.7.1 decides it; a cell is 'whole' if none of its rows is
# undecided; 'ranges' = cells not cut, each needing its key range located (table reader), or every cell holding a row
# (range reader). Thresholds per query: t = tau_10 (exact k-NN, the true 10th best), and t such that 0.01% and 1% of
# the corpus scores >= t. IDEALISED (exact arithmetic), not the library's kernel.
#   python3 exact.py <name> [nq per kind] -> WORK/<name>/m6_s0.csv
import csv, sys
import numpy as np
from common import WORK, PREP, K_ANS, log, corpus_mm, corpus_chunks, test_sets, kmeans, argmax_chunked

name = sys.argv[1]
NQ = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
seed = 0
mm = corpus_mm(name); N, n = mm.shape
ts = test_sets(name); kinds = list(ts)
Q = np.concatenate([ts[k][0][:NQ] for k in kinds]).astype(np.float64)
qkind = np.concatenate([[k] * min(NQ, len(ts[k][0])) for k in kinds])
nQ = len(Q)
part = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")
a1, Cp = part["assign"], part["C"].astype(np.float64)
K1 = len(Cp)
Ahat = Cp / np.linalg.norm(Cp, axis=1, keepdims=True)                 # anchors
Mp = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")["m"].astype(np.float64)

# ---------------------------------------------------------------- thresholds: 0.01% and 1% answers
kk = {"t0.01%": max(1, round(1e-4 * N)), "t1%": max(1, round(1e-2 * N))}
kmax = max(kk.values())
top = np.full((nQ, kmax), -np.inf, np.float32)
R2 = 0.0
Qf = Q.astype(np.float32)
for st, X in corpus_chunks(name, 10000):
    R2 = max(R2, float((X.astype(np.float64) ** 2).sum(1).max()))
    S = X @ Qf.T
    allv = np.concatenate([top, S.T], 1)
    top = -np.partition(-allv, kmax - 1, axis=1)[:, :kmax]
thr = {k: np.sort(top, 1)[:, ::-1][:, v - 1].astype(np.float64) for k, v in kk.items()}
truth = np.concatenate([np.load(f"{PREP}/{name}/truth_q_{k}.npz")["scores"][:NQ, K_ANS - 1] for k in kinds])
thr = {"knn_tau10": truth.astype(np.float64), **thr}
log("thresholds", {k: float(v.mean()) for k, v in thr.items()}, "R2", R2)
del top

# ---------------------------------------------------------------- arrangements: per row (cell id), per cell direction
arrs = [("parent", 2000, a1.astype(np.int64), Mp)]
for b in (500, 125, 31):
    d = np.load(f"{WORK}/{name}/acc_nest_pc{b}_s{seed}.npz")
    arrs.append((f"nest", b, np.load(f"{WORK}/{name}/nest_pc{b}_s{seed}.npz")["sub"].astype(np.int64),
                 d["m"].astype(np.float64)))
G = max(1, round(N / (0.5 * n * n)))
grp = np.zeros(K1, np.int64) if G == 1 else argmax_chunked(Cp.astype(np.float32),
                                                           kmeans(Cp.astype(np.float32), G, np.random.default_rng(77 + G)))
rng = np.random.default_rng(606)
samp = np.sort(rng.choice(N, 200_000, replace=False))
Xs = np.asarray(mm[samp]).astype(np.float32); Rs = Xs - Mp[a1[samp]].astype(np.float32); gs = grp[a1[samp]]


def nearest(X, C):
    h = 0.5 * (C * C).sum(1)
    return np.concatenate([(X[i:i + 20000] @ C.T - h).argmax(1) for i in range(0, len(X), 20000)])


def ekm(X, K, iters=12):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        a = nearest(X, C); M = np.zeros_like(C); np.add.at(M, a, X); c = np.bincount(a, minlength=K)
        M[c > 0] /= c[c > 0, None]; M[c == 0] = X[rng.choice(len(X), int((c == 0).sum()))]; C = M
    return C


for b in (500, 125, 31):
    K2 = int(round(2000 / b))
    W = np.stack([ekm(Rs[gs == g], K2) for g in range(G)])
    cell = np.empty(N, np.int64)
    for st, X in corpus_chunks(name, 20000):
        c = a1[st:st + len(X)]; R = X - Mp[c].astype(np.float32); g = grp[c]; j = np.empty(len(X), np.int64)
        for gg in np.unique(g):
            sel = g == gg; j[sel] = nearest(R[sel], W[gg])
        cell[st:st + len(X)] = c * K2 + j
    cen = (Mp[:, None, :] + W[grp].astype(np.float64)).reshape(K1 * K2, n)
    arrs.append(("comp", b, cell, cen))
    log("composed", b, "G", G, "K2", K2)
del Xs, Rs

out = []
for aname, b, cell, cen in arrs:
    K = len(cen)
    Mh = cen / np.maximum(np.linalg.norm(cen, axis=1, keepdims=True), 1e-300)
    key = np.empty(N); lo = np.full((K, K1), np.inf); hi = np.full((K, K1), -np.inf)
    for st, X in corpus_chunks(name, 10000):
        X = X.astype(np.float64); c = cell[st:st + len(X)]
        key[st:st + len(X)] = np.einsum("ij,ij->i", X, Mh[c])
        P = X @ Ahat.T
        o = np.argsort(c, kind="stable"); co = c[o]; s0 = np.concatenate([[0], np.flatnonzero(np.diff(co)) + 1])
        u = co[s0]
        lo[u] = np.minimum(lo[u], np.minimum.reduceat(P[o], s0, axis=0))
        hi[u] = np.maximum(hi[u], np.maximum.reduceat(P[o], s0, axis=0))
    ncell = np.bincount(cell, minlength=K); occ = ncell > 0
    sq = np.sqrt(np.maximum(R2 - key ** 2, 0))
    MA = Mh @ Ahat.T                                                          # K x K1: m_hat . p_hat
    res = {}
    for qi in range(nQ):
        q = Q[qi]; qn2 = q @ q
        cm = Mh @ q
        a2r = np.sqrt(np.maximum(qn2 - cm ** 2, 0))
        p = int(np.argmax(Ahat @ q)); beta = Ahat[p] @ q
        bl, bh = np.minimum(beta * lo[:, p], beta * hi[:, p]), np.maximum(beta * lo[:, p], beta * hi[:, p])
        qp2 = max(qn2 - beta ** 2, 0.0); rp = np.sqrt(qp2)
        a1c = cm - beta * MA[:, p]
        a2c = np.sqrt(np.maximum(qp2 - a1c ** 2, 0))
        cmr, a2rr, a1r, a2r_t, blr, bhr = cm[cell], a2r[cell], a1c[cell], a2c[cell], bl[cell], bh[cell]
        U1 = cmr * key + a2rr * sq; L1 = cmr * key - a2rr * sq
        U2 = bhr + a1r * key + a2r_t * sq; L2 = blr + a1r * key - a2r_t * sq
        U = np.minimum(U1, U2); L = np.maximum(L1, L2)
        for tname, tv in thr.items():
            t = tv[qi]
            und_r = (U1 >= t) & (L1 < t)
            und_t = (U >= t) & (L < t)
            cut = occ & ((bl - rp * np.sqrt(R2) >= t) | (bh + rp * np.sqrt(R2) < t))
            ur = np.bincount(cell[und_r], minlength=K); ut = np.bincount(cell[und_t], minlength=K)
            k_ = (qkind[qi], tname)
            v = np.array([und_r.sum(), und_t.sum(), cut.sum(), (occ & (ut == 0)).sum(), (occ & (ur == 0)).sum(),
                          (occ & ~cut).sum(), (ut > 0).sum(), (ur > 0).sum()], np.float64)
            res.setdefault(k_, []).append(v)
    for (kind, tname), vs in res.items():
        v = np.mean(vs, 0)
        out.append(dict(dataset=name, kind=kind, threshold=tname, arrangement=aname, size=b, cells=int(occ.sum()),
                        rows_undecided_range=v[0], rows_undecided_table=v[1], share_range=v[0] / N,
                        share_table=v[1] / N, cells_cut=v[2], cells_whole_table=v[3], cells_whole_range=v[4],
                        ranges_table=v[5], cells_with_undecided_table=v[6], cells_with_undecided_range=v[7],
                        queries=len(vs)))
    log(aname, b, [(o_["kind"], o_["threshold"], round(o_["share_table"], 4), round(o_["share_range"], 4))
                   for o_ in out[-len(res):]])
with open(f"{WORK}/{name}/m6_s0.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
log("written")
