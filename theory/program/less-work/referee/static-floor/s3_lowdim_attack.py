"""s3. A numerical attack on Theorem 1.3 (and on the referee's extension to unequal correlations) in dimensions 1 and 2.

For a partition {A_c} of R^D the joint law of (cell of the answer, query) is computed on a grid, and the *optimal*
static router is applied: read (c, q) in decreasing P(c | q)/eta_c at one price (Proposition 1.1 with Theorem 6.2.4).
So the curve printed is the least share any static rule can reach on that partition, to grid accuracy, and it is
compared with the floor.  A ratio below 1 would refute the theorem.

Partitions tried: slabs; combs (each cell a union of m intervals: non-convex); sectors; interleaved sectors
(non-convex); rings; product grids; random Voronoi cells (unequal masses, tested against the general bound
sum_c J(eta_c, xi_c)); and, for a pair with unequal correlations (rho1, rho2), slabs along the direction of rho1,
tested against the floor at rho1 (the referee's extension) and at the root-mean-square correlation (which is not a
floor).
"""
import numpy as np
from scipy.special import ndtr
from sf_lib import J, floor_share, frontier, share_at, Phibar, phi, kl_bin

RS = (0.3, 0.5, 0.7, 0.9, 0.95, 0.99)


def report(name, K, rho_floor, sh, rec, extra=""):
    ratios = []
    for r in RS:
        ratios.append(share_at(sh, rec, r) / floor_share(K, rho_floor, r))
    print("  %-46s K=%3d  share/floor at r=%s : %s  min %.3f %s" % (
        name, K, "/".join("%.2f" % r for r in RS), " ".join("%.3f" % x for x in ratios), min(ratios), extra))
    return min(ratios)


# ---------------------------------------------------------------- dimension 1 (exact in x, grid in q)
def dim1(rho, cells_u, K):
    """cells_u: list over cells of lists of (u_lo, u_hi) intervals in u = Phi(x).  Returns the frontier."""
    from scipy.special import ndtri
    q = np.linspace(-9.0, 9.0, 6001)
    wq = phi(q) * (q[1] - q[0])
    wq /= wq.sum()
    s = np.sqrt(1 - rho * rho)
    P = np.zeros((K, len(q)))
    eta = np.zeros(K)
    for c, ivs in enumerate(cells_u):
        for lo, hi in ivs:
            xl = -np.inf if lo <= 0 else ndtri(lo)
            xh = np.inf if hi >= 1 else ndtri(hi)
            P[c] += ndtr((xh - rho * q) / s) - ndtr((xl - rho * q) / s)
            eta[c] += hi - lo
    p1 = (P * wq[None, :]).ravel()
    p0 = (eta[:, None] * wq[None, :]).ravel()
    info = float(np.sum(p1 * np.log(np.maximum(p1, 1e-300) / np.maximum(p0, 1e-300))))
    return frontier(p1, p0) + (info,)


print("dimension 1, equal cells, optimal static router")
worst = 9.0
for rho in (0.5, 0.8, 0.95):
    for K in (2, 8, 64):
        slabs = [[(c / K, (c + 1) / K)] for c in range(K)]
        sh, rec, info = dim1(rho, slabs, K)
        worst = min(worst, report("rho=%.2f slabs" % rho, K, rho, sh, rec, "I(C;Q)=%.3f" % info))
        for m in (2, 5):
            comb = [[((j * K + c) / (K * m), (j * K + c + 1) / (K * m)) for j in range(m)] for c in range(K)]
            sh, rec, info = dim1(rho, comb, K)
            worst = min(worst, report("rho=%.2f comb of %d intervals a cell" % (rho, m), K, rho, sh, rec))
        if K >= 2:
            # symmetric two-tail cells: cell c = pieces c and 2K-1-c of 2K equal pieces
            tt = [[(c / (2 * K), (c + 1) / (2 * K)), ((2 * K - 1 - c) / (2 * K), (2 * K - c) / (2 * K))] for c in range(K)]
            sh, rec, info = dim1(rho, tt, K)
            worst = min(worst, report("rho=%.2f symmetric two-interval cells" % rho, K, rho, sh, rec))
print("  smallest ratio in dimension 1: %.4f" % worst)


# ---------------------------------------------------------------- dimension 2 (grid in x and q)
NX, NQ = 420, 260
xg = np.linspace(-6.5, 6.5, NX)
wx = phi(xg) * (xg[1] - xg[0]); wx /= wx.sum()
qg = np.linspace(-6.8, 6.8, NQ)
dq = qg[1] - qg[0]
X1, X2 = np.meshgrid(xg, xg, indexing="ij")
WX = wx[:, None] * wx[None, :]


def kern(rho):
    s = np.sqrt(1 - rho * rho)
    Kq = np.exp(-0.5 * ((qg[:, None] - rho * xg[None, :]) / s) ** 2) / (s * np.sqrt(2 * np.pi)) * dq
    return Kq / Kq.sum(0, keepdims=True)          # each x sends unit mass to the q grid


def dim2(lab, K, rho1, rho2):
    """lab: integer array (NX, NX) of cell labels on the x grid.  Returns frontier, masses, joint."""
    K1, K2 = kern(rho1), kern(rho2)
    eta = np.array([WX[lab == c].sum() for c in range(K)])
    P1 = np.empty((K, NQ, NQ))
    for c in range(K):
        P1[c] = K1 @ (WX * (lab == c)) @ K2.T
    PQ = P1.sum(0)                                  # the query law on the grid (the same discretised model)
    P0 = eta[:, None, None] * PQ[None]
    sh, rec = frontier(P1.ravel(), P0.ravel())
    return sh, rec, eta, P1, PQ


def borell_per_cell(P1, PQ, eta, rho, lam):
    """At price lam: per cell, joint mass captured and J(eta_c, xi_c).  Returns max over cells of captured - J."""
    worst = -1.0
    tot_cap = 0.0; tot_J = 0.0; share = 0.0
    for c in range(len(eta)):
        R = P1[c] > lam * eta[c] * PQ
        cap = float(P1[c][R].sum()); xi = float(PQ[R].sum())
        Jc = J(rho, float(eta[c]), xi)
        worst = max(worst, cap - Jc)
        tot_cap += cap; tot_J += Jc; share += eta[c] * xi
    return worst, tot_cap, tot_J, share


ang = np.arctan2(X2, X1) % (2 * np.pi)
rad = np.hypot(X1, X2)
print()
print("dimension 2, optimal static router (grid %d^2 in x, %d^2 in q)" % (NX, NQ))
worst2 = 9.0
for rho in (0.8,):
    for K in (8, 32):
        lab = np.minimum((ang / (2 * np.pi) * K).astype(int), K - 1)
        sh, rec, eta, P1, PQ = dim2(lab, K, rho, rho)
        worst2 = min(worst2, report("rho=%.2f sectors (cv of masses %.4f)" % (rho, eta.std() / eta.mean()), K, rho, sh, rec))
        lab = np.minimum((ang / (2 * np.pi) * K * 3).astype(int), 3 * K - 1) % K
        sh, rec, eta, P1, PQ = dim2(lab, K, rho, rho)
        worst2 = min(worst2, report("rho=%.2f interleaved sectors, 3 a cell" % rho, K, rho, sh, rec))
        # rings of equal mass: radius^2/2 is exponential, so the c-th ring is -ln(1 - c/K) .. in r^2/2
        u = 1 - np.exp(-0.5 * rad ** 2)
        lab = np.minimum((u * K).astype(int), K - 1)
        sh, rec, eta, P1, PQ = dim2(lab, K, rho, rho)
        worst2 = min(worst2, report("rho=%.2f rings (cv %.4f)" % (rho, eta.std() / eta.mean()), K, rho, sh, rec))
    for k1, k2 in ((4, 4), (8, 4), (16, 2)):
        K = k1 * k2
        l1 = np.minimum((ndtr(X1) * k1).astype(int), k1 - 1); l2 = np.minimum((ndtr(X2) * k2).astype(int), k2 - 1)
        sh, rec, eta, P1, PQ = dim2(l1 * k2 + l2, K, rho, rho)
        worst2 = min(worst2, report("rho=%.2f product grid %dx%d" % (rho, k1, k2), K, rho, sh, rec))
    # random Voronoi cells: unequal masses; test each cell against Borell's bound and the sum against sum_c J
    rng = np.random.default_rng(3)
    for K in (12, 40):
        C = rng.standard_normal((K, 2)) * 1.2
        d = (X1[..., None] - C[:, 0]) ** 2 + (X2[..., None] - C[:, 1]) ** 2
        lab = d.argmin(-1)
        sh, rec, eta, P1, PQ = dim2(lab, K, rho, rho)
        for lam in (0.5, 1.5, 5.0):
            w, cap, tj, share = borell_per_cell(P1, PQ, eta, rho, lam)
            print("  rho=%.2f random Voronoi K=%2d (masses %.4f..%.3f) price %.1f: recall %.4f <= sum_c J = %.4f at share %.4f;"
                  " largest (captured - J) over cells %.2e" % (rho, K, eta.min(), eta.max(), lam, cap, tj, share, w))
        r_eq = report("  the same cells against the EQUAL-cell floor", K, rho, sh, rec)
print("  smallest ratio in dimension 2, equal cells: %.4f" % worst2)

print()
print("dimension 2, unequal correlations (rho1, rho2) = (0.9, 0.3): cells aligned with the correlation structure")
rho1, rho2 = 0.9, 0.3
rms = np.sqrt(0.5 * (rho1 ** 2 + rho2 ** 2))
for K in (8, 32):
    lab = np.minimum((ndtr(X1) * K).astype(int), K - 1)          # slabs along the direction of rho1
    sh, rec, eta, P1, PQ = dim2(lab, K, rho1, rho2)
    report("slabs along rho1; floor at rho1 = 0.9", K, rho1, sh, rec)
    report("slabs along rho1; 'floor' at rms rho = %.3f" % rms, K, rms, sh, rec)
    lab = np.minimum((ndtr(X2) * K).astype(int), K - 1)          # slabs along the direction of rho2
    sh, rec, eta, P1, PQ = dim2(lab, K, rho1, rho2)
    report("slabs along rho2; floor at rho1 = 0.9", K, rho1, sh, rec)
    lab = np.minimum((ang / (2 * np.pi) * K).astype(int), K - 1)
    sh, rec, eta, P1, PQ = dim2(lab, K, rho1, rho2)
    report("sectors; floor at rho1 = 0.9", K, rho1, sh, rec)
