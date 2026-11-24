# The closed forms of proposal 01 used by tables.py (the same definitions as in analyse.py).
import numpy as np
from scipy.stats import norm


def a_K(K):
    """a_K = Phi-bar^{-1}(1/K)."""
    return norm.isf(1.0 / K)


def law12(K, rho, r):
    """Law (1.2): Sh(K, r) = Phi-bar(rho a_K - z_r sqrt(1 - rho^2))."""
    return norm.sf(rho * a_K(K) - norm.ppf(r) * np.sqrt(1 - rho ** 2))


def floor_share(K, rho, r):
    """Theorem 1.3's floor Sh_fl = Phi-bar(b), b the root of Pr[G2 >= b | G1 >= a_K] = r (equal cells)."""
    a = a_K(K)
    g = np.linspace(a, a + 12, 4001); w = norm.pdf(g); w /= w.sum()
    fn = lambda b: (w * norm.sf((b - rho * g) / np.sqrt(1 - rho ** 2))).sum() - r
    lo, hi = -15.0, 15.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if fn(mid) > 0:
            lo = mid
        else:
            hi = mid
    return norm.sf((lo + hi) / 2)
