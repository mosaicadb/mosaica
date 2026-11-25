# Which part of the fitted Gibbs router carries its gain?  prep's 2,000-row partition (seed given), build pairs = 30,000
# corpus rows with their approximate ten neighbours (cand.py's graph).  Keys compared on the test queries:
#   mean          q.m_c
#   scale+offset  beta q.m_c + b_c, (beta, b) fitted (K + 1 numbers: the cells' means kept, one stored scalar a cell)
#   full          q.v_c + b_c, (V, b) fitted from v_c = 40 m_c (cand.py's `route`)
#   python3 route_ablate.py <name> <seed>
import sys, json
import numpy as np
from scipy.optimize import minimize
import scipy.sparse as sp
from p09lib import *

name, seed = sys.argv[1], int(sys.argv[2])
meta = json.load(open(f"{PREP}/{name}/meta.json"))
a = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N, n = mm.shape
r = cell_means(name, {"p": a}); M, nc = r["p"]; K = len(nc); leta = np.log(nc / nc.sum())
nbr = np.load(f"{W9}/{name}/knn10.npz")["nbr"]
rng = np.random.default_rng(5 + seed)
qi = np.sort(rng.choice(N, 30000, replace=False)); Q = np.asarray(mm[qi]).astype(np.float64); lab = a[nbr[qi]]
nqt = len(Q)
Cnt = sp.csr_matrix((np.full(lab.size, 0.1), (np.repeat(np.arange(nqt), 10), lab.ravel())), shape=(nqt, K)).toarray()
S = Q @ M.T.astype(np.float64)
S[np.arange(nqt), a[qi]] = (S[np.arange(nqt), a[qi]] * nc[a[qi]] - 1) / (nc[a[qi]] - 1)        # the row leaves its own mean


def f_sb(p):
    beta, b = p[0], p[1:]
    Z = beta * S + b + leta; Z -= Z.max(1, keepdims=True); P = np.exp(Z); P /= P.sum(1, keepdims=True)
    L = -(Cnt * np.log(np.maximum(P, 1e-300))).sum() / nqt
    D = (P - Cnt) / nqt
    return L, np.concatenate([[(D * S).sum()], D.sum(0)])


res = {}
for b0 in (10.0, 40.0):
    r1 = minimize(f_sb, np.concatenate([[b0], np.zeros(K)]), jac=True, method="L-BFGS-B", options=dict(maxiter=300))
    res[b0] = r1
r1 = min(res.values(), key=lambda r_: r_.fun)
beta, b = r1.x[0], r1.x[1:]
print(f"{name} seed {seed}: scale+offset fit: loss {f_sb(np.concatenate([[40.0], np.zeros(K)]))[0]:.4f} (beta 40, b 0) -> {r1.fun:.4f}; beta {beta:.1f}; "
      f"sd of b_c/beta {np.std(b / beta):.4f}; corr(b_c, 1 - |m_c|^2) {np.corrcoef(b, 1 - (M.astype(np.float64) ** 2).sum(1))[0, 1]:+.2f}; "
      f"corr(b_c, ln n_c) {np.corrcoef(b, np.log(nc))[0, 1]:+.2f}; least-squares slope of b_c/beta on 1 - |m_c|^2 "
      f"{np.polyfit(1 - (M.astype(np.float64) ** 2).sum(1), b / beta, 1)[0]:.3f} (sd of 1 - |m_c|^2 over cells "
      f"{np.std(1 - (M.astype(np.float64) ** 2).sum(1)):.4f})")
rad2 = 1 - (M.astype(np.float64) ** 2).sum(1)
for kind in meta["kinds"]:
    Qt = np.load(f"{PREP}/{name}/q_{kind}.npy"); t = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    Y0 = (Qt @ M.T).astype(np.float64)
    out = {}
    sbar = float(t["scores"][:, :10].mean())
    for tag, Y in (("mean", Y0), ("scale+offset", Y0 + (b + leta)[None, :] / beta), ("offset without ln eta", Y0 + b[None, :] / beta),
                   (f"mean + 0.5 rad^2", Y0 + 0.5 * rad2[None, :]), (f"mean + sbar rad^2 (sbar {sbar:.2f}, nothing fitted)", Y0 + sbar * rad2[None, :]),
                   ("mean + rad^2", Y0 + rad2[None, :])):
        ev = evaluate(None, nc, a, None, t["ids"], t["scores"], Ypre=Y, betas=BETAS[:1])
        out[tag] = [rows_at(ev, x) for x in (0.9, 0.95, 0.99)]
    print(f"  {kind}: " + "; ".join(f"{k}: " + " / ".join(f"{v:,.0f}" for v in vals) for k, vals in out.items()))
