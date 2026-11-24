"""s4. Does Theorem 1.3 hold for a reader that adapts to the rows it has read?  (Remark (ii) of proposal 01 says yes.)

The reader here reads cells in decreasing likelihood ratio, stops as soon as it has read the answer's cell (in the
pair model the planted answer is recognisable: see (c)), and gives up below a price.  It never reads a cell because
of what it saw; it only stops.  Its recall is that of the static rule with the same price; its cost is smaller.

Three floors are compared at equal recall r:
  static floor     Sh_fl(K, rho, r)                             (Theorem 1.3)
  adaptive floor   A(K, rho, r) = integral_0^r Sh_fl(K, rho, u) du   (the referee's Theorem U (iv))
  the partition's own adaptive floor  integral_0^r F_P^-1(u) du, F_P the partition's static frontier.

(a) K = 2 half-space cells, exact arithmetic.
(b) dimension 2, sectors, grid: the static frontier, the stop-when-found reader, and the three floors.
(c) dimension 64, k-means cells, Monte Carlo with held-out planted answers, as in proposal 01's toy.
"""
import numpy as np
from scipy.special import ndtr
from scipy.integrate import quad
from sf_lib import J, floor_share, ceiling_recall, frontier, share_at, phi

RS = (0.5, 0.8, 0.9, 0.95, 0.99)


def adaptive_floor(K, rho, r, n=400):
    """integral_0^r Sh_fl(K, rho, u) du by Gauss-Legendre in u."""
    x, w = np.polynomial.legendre.leggauss(60)
    u = 0.5 * r * (x + 1)
    return float(np.sum(0.5 * r * w * np.array([floor_share(K, rho, ui) for ui in u])))


print("(a) K = 2, cells {x1 >= 0} and {x1 < 0}; read the likelier cell, stop if the answer is there, else read the other w.p. p")
for rho in (0.5, 0.8, 0.95):
    F_half = 2 * J(rho, 0.5, 0.5)                       # recall of reading the likelier half
    for p in (0.5, 0.9, 1.0):
        rec = F_half + (1 - F_half) * p
        cost = 0.5 + 0.5 * (1 - F_half) * p
        print("  rho=%.2f p=%.1f: recall %.4f, mean share %.4f | static floor %.4f | adaptive floor %.4f" % (
            rho, p, rec, cost, floor_share(2, rho, min(rec, 1 - 1e-9)), adaptive_floor(2, rho, rec)))

# ------------------------------------------------------------------ (b) dimension 2, sectors
NX, NQ = 420, 260
xg = np.linspace(-6.5, 6.5, NX); wx = phi(xg) * (xg[1] - xg[0]); wx /= wx.sum()
qg = np.linspace(-6.8, 6.8, NQ); dq = qg[1] - qg[0]
X1, X2 = np.meshgrid(xg, xg, indexing="ij"); WX = wx[:, None] * wx[None, :]
ang = np.arctan2(X2, X1) % (2 * np.pi)
print()
print("(b) dimension 2, K sectors: static optimum, stop-when-found reader, and the floors (shares)")
for rho, K in ((0.8, 8), (0.8, 32), (0.95, 32)):
    s = np.sqrt(1 - rho * rho)
    Kq = np.exp(-0.5 * ((qg[:, None] - rho * xg[None, :]) / s) ** 2); Kq /= Kq.sum(0, keepdims=True)
    lab = np.minimum((ang / (2 * np.pi) * K).astype(int), K - 1)
    eta = np.array([WX[lab == c].sum() for c in range(K)])
    P1 = np.stack([Kq @ (WX * (lab == c)) @ Kq.T for c in range(K)]).reshape(K, -1)   # joint (cell, q)
    PQ = P1.sum(0)
    P0 = eta[:, None] * PQ[None, :]
    sh, rec = frontier(P1.ravel(), P0.ravel())
    # stop-when-found reader at price lam: per q, cells in decreasing LR; cost of cell j is paid if the answer is in none
    # of the earlier cells
    LR = P1 / np.maximum(P0, 1e-300)
    o = np.argsort(-LR, axis=0)
    P1s = np.take_along_axis(P1, o, 0); LRs = np.take_along_axis(LR, o, 0); etas = eta[o]
    before = np.cumsum(P1s, 0) - P1s                                  # joint mass of the answer in earlier cells
    pay = etas * (PQ[None, :] - before)                               # eta_j * Pr[q, answer not in an earlier cell]
    # sweep the price: order all (j, q) by LR and cumulate (a price is a threshold on LR)
    oo = np.argsort(-LRs.ravel(), kind="stable")
    a_rec = np.concatenate([[0.0], np.cumsum(P1s.ravel()[oo])])
    a_sh = np.concatenate([[0.0], np.cumsum(pay.ravel()[oo])])
    print("  rho=%.2f K=%d" % (rho, K))
    for r in RS:
        st = share_at(sh, rec, r)
        ad = float(np.interp(r, a_rec, a_sh))
        # the partition's own adaptive floor: integral_0^r F_P^-1
        uu = np.linspace(0, r, 2001)
        own = float(np.trapezoid(np.interp(uu, rec, sh), uu))
        print("    r=%.2f static optimum %.4f  stop-when-found %.4f | static floor %.4f  adaptive floor %.4f  own adaptive floor %.4f"
              % (r, st, ad, floor_share(K, rho, r), adaptive_floor(K, rho, r), own))

# ------------------------------------------------------------------ (c) dimension 64, k-means, Monte Carlo
print()
print("(c) Monte Carlo, D = 64, k-means cells fitted on the rows, planted answers held out of the fit")
rng = np.random.default_rng(11)


def assign(X, C):
    lab = np.empty(len(X), dtype=np.int64); cn = (C * C).sum(1)
    for s0 in range(0, len(X), 20000):
        lab[s0:s0 + 20000] = (2 * X[s0:s0 + 20000] @ C.T - cn).argmax(1)
    return lab


def kmeans(X, K, iters=12):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        lab = assign(X, C)
        S = np.zeros_like(C); np.add.at(S, lab, X); n = np.bincount(lab, minlength=K)
        C = np.where(n[:, None] > 0, S / np.maximum(n, 1)[:, None], X[rng.integers(len(X), size=K)])
    return C, assign(X, C)


D, N, nq = 64, 80000, 6000
for K, rho in ((256, 0.8), (1024, 0.8), (256, 0.9)):
    X = rng.standard_normal((N, D)).astype(np.float32)
    C, lab = kmeans(X, K)
    sizes = np.bincount(lab, minlength=K) / N
    Xa = rng.standard_normal((nq, D)).astype(np.float32)             # planted answers, not in the fit
    Q = rho * Xa + np.sqrt(1 - rho * rho) * rng.standard_normal((nq, D)).astype(np.float32)
    own = assign(Xa, C)
    S = Q @ C.T                                                      # key: raw centre score q.m_c
    cost = ((S >= S[np.arange(nq), own][:, None]) * sizes[None, :]).sum(1)   # share read when the answer's cell is reached
    # is the planted answer recognisable?  The reader stops when it reads a row whose cosine with q is at least THR.
    THR = 0.66
    qn = Q / np.linalg.norm(Q, axis=1, keepdims=True)
    ca = (qn * (Xa / np.linalg.norm(Xa, axis=1, keepdims=True))).sum(1)
    Xn = X / np.linalg.norm(X, axis=1, keepdims=True)
    cmax = np.concatenate([np.max(qn[s0:s0 + 500] @ Xn.T, axis=1) for s0 in range(0, nq, 500)])
    recog = ca >= THR                                                # an unrecognised answer is still returned if its
    cs = np.sort(cost)                                               # cell is read, but the reader does not stop early
    print("  K=%d rho=%.1f (cv of cell sizes %.2f; stop at cosine >= %.2f: answers below it %.4f of %d, queries with another"
          " row above it %d; largest cosine of any other row %.3f)" % (
              K, rho, sizes.std() / sizes.mean(), THR, 1 - recog.mean(), nq, int((cmax >= THR).sum()), cmax.max()))
    for r in (0.9, 0.95, 0.99, 1.0):
        budget = cs[int(np.ceil(r * nq)) - 1]                         # static: every query reads mass up to this budget
        adapt = float(np.where(recog, np.minimum(cost, budget), budget).mean())   # stop when found, give up at the budget
        rr = min(r, 1 - 1e-6)
        print("    r=%.2f static (fixed budget) %.4f  stop-when-found %.4f | static floor %.4f  adaptive floor %.4f" % (
            r, budget, adapt, floor_share(K, rho, rr), adaptive_floor(K, rho, rr)))
