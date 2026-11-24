"""s2. Unequal cells: does the equal-cell floor Sh_fl(K, rho, r) of Theorem 1.3 hold for K cells of any masses?
(Conjecture 1.4 (a) of proposal 01 says yes.)

(a) K = 2, exact and realisable.  Cells A1 = {x1 >= a} (mass eta) and its complement; read regions
    R1 = {q1 >= b1}, R2 = {q1 <= b2}.  Parallel half-spaces attain Borell's inequality, so recall is
    J(eta, xi1) + J(1 - eta, xi2) and share eta xi1 + (1 - eta) xi2, exactly.  Minimise the share at a given
    recall over (eta, xi1, xi2) and compare with the equal-cell floor Sh_fl(2, rho, r).
(b) Any K, at the level of the bound r <= sum_c J(eta_c, xi_c).  With g_lam(eta) = max_xi [J(eta, xi) - lam eta xi]
    and g^ its concave hull on [0, 1] (g(0) = 0), every K-cell partition and static rule has, for every lam > 0,
        r <= K g^_lam(1/K) + lam Sh,    so    Sh >= Sh_any(K, rho, r) = sup_lam (r - K g^_lam(1/K)) / lam.
    Equal cells give the same expression with g in place of g^.  Report Sh_any / Sh_fl.
    Sh_any is the Lagrangian dual: a floor for every vector of masses, equal to Sh_fl where equal cells are
    extremal, and not claimed to be attained where it is below Sh_fl (for K = 2 part (a) gives the exact value).

Usage: python3 s2_unequal_cells.py [a | b [rho ...]]   (no argument: both parts, rho = 0.6, 0.8, 0.9; about 25 minutes).
"""
import sys
PART = sys.argv[1] if len(sys.argv) > 1 else "ab"
RHOS_B = tuple(float(x) for x in sys.argv[2:]) or (0.6, 0.8, 0.9)
import numpy as np
from scipy.optimize import minimize
from sf_lib import J, J_ab, floor_share, Phibar, Phibar_inv, ceiling_recall

if "a" in PART:
    print("(a) K = 2: least share over two half-space cells of masses (eta, 1 - eta) against the equal-cell floor")
    print("    rho   r    | equal-cell floor | best unequal: share (eta, xi1, xi2) | ratio")
for rho in ((0.5, 0.8, 0.9, 0.97) if "a" in PART else ()):
    for r in (0.1, 0.3, 0.5, 0.7, 0.9, 0.95):
        fl = floor_share(2, rho, r)
        best = (1e9, None)
        # grid over eta and xi1; xi2 solved for the recall constraint (or 0)
        for eta in np.linspace(0.02, 0.98, 97):
            for xi1 in np.concatenate([np.linspace(0.0, 1.0, 101)]):
                r1 = J(rho, eta, xi1)
                need = r - r1
                if need <= 0:
                    # shrink xi1 to hit r exactly is covered by the grid; take this point
                    sh = eta * xi1
                    if sh < best[0]:
                        best = (sh, (eta, xi1, 0.0))
                    continue
                if need > 1 - eta:
                    continue
                # solve J(1 - eta, xi2) = need by bisection
                lo, hi = 0.0, 1.0
                for _ in range(45):
                    mid = 0.5 * (lo + hi)
                    if J(rho, 1 - eta, mid) < need:
                        lo = mid
                    else:
                        hi = mid
                sh = eta * xi1 + (1 - eta) * hi
                if sh < best[0]:
                    best = (sh, (eta, xi1, hi))
        print("    %.2f %.2f | %.5f | %.5f (%.2f, %.3f, %.3f) | %.3f" % ((rho, r, fl, best[0]) + best[1] + (best[0] / fl,)))


def g_lam(rho, lam, eta):
    """max_xi [J(eta, xi) - lam eta xi]; the maximiser has dJ/dxi = lam eta, i.e. b = (a - s Phibar^-1(lam eta))/rho."""
    if lam * eta >= 1.0 or eta <= 0.0:
        return 0.0
    if eta >= 1.0:
        return max(0.0, 1.0 - lam)
    a = float(Phibar_inv(eta))
    s = np.sqrt(1 - rho * rho)
    b = (a - s * float(Phibar_inv(lam * eta))) / rho
    return max(0.0, J_ab(rho, a, b) - lam * eta * float(Phibar(b)))


def hull_at(x, eta_grid, g):
    """Concave hull of the points (eta_grid, g) and (0, 0), evaluated at x."""
    e = np.concatenate([[0.0], eta_grid])
    v = np.concatenate([[0.0], g])
    lo = e <= x
    hi = e >= x
    el, vl = e[lo][:, None], v[lo][:, None]
    eh, vh = e[hi][None, :], v[hi][None, :]
    with np.errstate(divide="ignore", invalid="ignore"):
        val = (vl * (eh - x) + vh * (x - el)) / (eh - el)
    val[~np.isfinite(val)] = -1.0
    return float(val.max())


print()
print("(b) the floor for K cells of any masses, Sh_any, over the equal-cell floor Sh_fl (1.000 = equal cells are extremal)")
eta_grid = np.unique(np.concatenate([np.exp(np.linspace(np.log(1e-9), 0.0, 1500)), np.linspace(0.001, 1.0, 600)]))
for rho in (RHOS_B if "b" in PART else ()):
    for K in (2, 16, 256, 1024, 4096):
        eg = np.unique(np.concatenate([eta_grid, [1.0 / K]]))
        # prices: the slope of the equal-cell curve runs from K down to 0
        lams = np.exp(np.linspace(np.log(0.02), np.log(K * 0.999), 260))
        Vh = np.empty(len(lams)); Ve = np.empty(len(lams))
        for i, lam in enumerate(lams):
            g = np.array([g_lam(rho, lam, e) for e in eg])
            Vh[i] = K * hull_at(1.0 / K, eg, g)
            Ve[i] = K * g_lam(rho, lam, 1.0 / K)
        out = []
        for r in (0.1, 0.3, 0.5, 0.7, 0.9, 0.95, 0.99):
            sh_any = float(np.max((r - Vh) / lams))
            sh_eq = float(np.max((r - Ve) / lams))      # equals Sh_fl up to the grid of prices
            out.append("%.3f" % (sh_any / floor_share(K, rho, r)))
            chk = sh_eq / floor_share(K, rho, r)
            assert 0.97 < chk < 1.0005, chk
        # the price above which the hull leaves g at 1/K, and the recall it corresponds to on the equal-cell curve
        bad = np.where(Vh > Ve * (1 + 1e-9) + 1e-12)[0]
        if len(bad):
            lam_star = lams[bad[0]]
            # recall on the equal-cell curve where its slope is lam_star: slope = K * Phibar((a - rho b)/s)
            a = float(Phibar_inv(1.0 / K)); s = np.sqrt(1 - rho * rho)
            b = (a - s * float(Phibar_inv(lam_star / K))) / rho
            r_star = ceiling_recall(K, rho, float(Phibar(b)))
            tail = "equal cells cease to be extremal above price %.3g, i.e. below recall %.3f" % (lam_star, r_star)
        else:
            tail = "equal cells extremal at every price tried"
        print("  rho=%.1f K=%5d  r=0.1..0.99: %s | %s" % (rho, K, " ".join(out), tail))
