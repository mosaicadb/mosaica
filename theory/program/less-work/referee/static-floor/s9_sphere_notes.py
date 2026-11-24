"""s9. Three small computations for the report.

(a) Caps are not extremal for a fixed-angle pair on the sphere S^2 (so the cap form of Theorem 1.3 fails for the
    law "the answer is at exactly angle theta from the query" in low dimension): closed forms.
(b) Proposal 02's cap law at its own toy's radii against the Gaussian floor at rho = cos(theta_N): the comparison
    the two proposals did not make.
(c) The adaptive floor against the static floor at the sizes of proposal 01's table.
"""
import numpy as np
from scipy.special import betainc
from sf_lib import floor_share, closed_share

print("(a) S^2, answer at angle theta = 1.0 from the query, cell = cap of angular radius 0.2")
th, al = 1.0, 0.2
eta = (1 - np.cos(al)) / 2
ann = (np.cos(th - al) - np.cos(th + al)) / 2
cap_all = (1 - np.cos(th + al)) / 2
print("  cell mass %.5f; the annulus of query directions at angle [%.1f, %.1f] from the cell's centre has mass %.4f and"
      " holds every query whose answer is in the cell;" % (eta, th - al, th + al, ann))
print("  a cap about the same centre needs mass %.4f to do so.  A concentric cap of the annulus's mass %.4f has"
      " angular radius %.3f < theta + alpha." % (cap_all, ann, np.arccos(1 - 2 * ann)))


def cap_tail(n, y):
    """Pr[U >= y], U one coordinate of a uniform unit vector in R^n."""
    if y <= -1: return 1.0
    if y >= 1: return 0.0
    t = 0.5 * betainc((n - 1) / 2.0, 0.5, 1 - y * y)
    return t if y >= 0 else 1 - t


print("(b) proposal 02's toy (sphere of R^20, recall 0.95): counted share, its cap law, and the Gaussian floor at rho = cos theta_N")
rows = [(16000, 125, 3783, 0.657, 0.521), (64000, 500, 13631, 0.676, 0.453), (256000, 125, 13489, 0.500, 0.392),
        (256000, 500, 24730, 0.591, 0.392), (256000, 2000, 43129, 0.683, 0.392)]
n = 20
for N, nbar, counted, sK2, sN2 in rows:
    K = N / nbar
    cK, cN = np.sqrt(1 - sK2), np.sqrt(1 - sN2)
    y = cN * cK - 1.6449 * np.sqrt(sN2 * sK2) / np.sqrt(n - 1)
    print("  N=%6d K=%5d: counted %.4f  cap law %.4f  Gaussian floor(K, cos theta_N = %.3f) %.4f  Law (1.2) at that rho %.4f" % (
        N, K, counted / N, cap_tail(n, y), cN, floor_share(K, cN, 0.95), closed_share(K, cN, 0.95)))

print("(c) adaptive floor A(r) = int_0^r Sh_fl(u) du against the static floor Sh_fl(r)")
x, w = np.polynomial.legendre.leggauss(80)
for K, rho in ((256, 0.8), (1024, 0.8), (500, 0.85), (592, 0.777), (339, 0.896)):
    out = []
    for r in (0.9, 0.95, 0.99):
        u = 0.5 * r * (x + 1)
        A = float(np.sum(0.5 * r * w * np.array([floor_share(K, rho, ui) for ui in u])))
        out.append("r=%.2f: %.4f against %.4f (ratio %.1f)" % (r, A, floor_share(K, rho, r), floor_share(K, rho, r) / A))
    print("  K=%4d rho=%.3f  %s" % (K, rho, "; ".join(out)))
