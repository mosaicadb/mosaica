"""s2b. K = 2 at high recall: is the equal-cell floor beaten by two unequal half-space cells?  Exact (bivariate normal),
by a local search from many starts.  Cells {x1 >= a} (mass eta), {x1 < a}; regions {q1 >= b1}, {q1 <= b2}."""
import numpy as np
from scipy.optimize import minimize, brentq
from sf_lib import J, floor_share

for rho in (0.6, 0.8, 0.9):
    for r in (0.95, 0.99, 0.999):
        fl = floor_share(2, rho, r)
        best = (9.0, None)
        for eta in np.linspace(0.05, 0.5, 46):
            # for fixed eta minimise eta*xi1 + (1-eta)*xi2 subject to J(eta,xi1) + J(1-eta,xi2) = r, over xi1
            def share(xi1):
                need = r - J(rho, eta, xi1)
                if need <= 0: return eta * xi1
                if need >= 1 - eta: return 9.0
                xi2 = brentq(lambda x: J(rho, 1 - eta, x) - need, 1e-12, 1 - 1e-12, xtol=1e-13)
                return eta * xi1 + (1 - eta) * xi2
            xs = np.linspace(0.3, 1.0, 141)
            vals = [share(x) for x in xs]
            i = int(np.argmin(vals))
            lo, hi = xs[max(i - 1, 0)], xs[min(i + 1, len(xs) - 1)]
            for _ in range(60):                      # golden-section refinement
                m1 = hi - 0.618 * (hi - lo); m2 = lo + 0.618 * (hi - lo)
                if share(m1) < share(m2): hi = m2
                else: lo = m1
            v = share(0.5 * (lo + hi))
            if v < best[0]: best = (v, eta, 0.5 * (lo + hi))
        print("rho=%.1f r=%.3f: equal-cell floor %.6f; best over masses %.6f at eta=%.2f (xi1=%.4f); ratio %.4f" % (
            rho, r, fl, best[0], best[1], best[2], best[0] / fl))
