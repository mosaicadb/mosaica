"""s1. Theorem 1.3's numbers recomputed independently, and the steps of its proof checked numerically.

(a) the floor Sh_fl and Law (1.2) at configurations of proposal 01's tables;
(b) Remark (iii): Sh_fl <= Law (1.2) everywhere on a grid;
(c) the concavity of xi -> J_rho(eta, xi) used in the Jensen step, by second differences;
(d) the monotonicity of eta -> J_rho(eta, xi)/eta (smaller cells are better per unit of mass), used by the referee's
    statement for unequal cells;
(e) the hypercontractive (Andoni-Laarhoven-Razenshteyn-Waingarten, Lemma 6.2) form r^q K^(-(t + rho^2)/(1 + t)) against
    the sharp floor;
(f) the floor's defining equation by two other quadratures, and what proposal 01's printed values give.
"""
import numpy as np
from sf_lib import J, floor_share, closed_share, Phibar, Phibar_inv

print("(a) floor and law (1.2) at recall 0.9 / 0.95; proposal 01 prints floor 0.0609/0.0934, 0.0301/0.0491, 0.0214/0.0317")
for K, rho in [(256, 0.8), (1024, 0.8), (256, 0.9), (4096, 0.8)]:
    print("  K=%5d rho=%.2f  floor %.4f / %.4f   law(1.2) %.4f / %.4f   floor at 0.99: %.4f" % (
        K, rho, floor_share(K, rho, 0.9), floor_share(K, rho, 0.95), closed_share(K, rho, 0.9),
        closed_share(K, rho, 0.95), floor_share(K, rho, 0.99)))

print("(b) max over a grid of floor/law(1.2) (must be <= 1)")
worst = 0.0
for K in (2, 8, 64, 512, 4096, 65536):
    for rho in (0.3, 0.6, 0.8, 0.9, 0.97):
        for r in (0.05, 0.3, 0.5, 0.9, 0.95, 0.99):
            worst = max(worst, floor_share(K, rho, r) / closed_share(K, rho, r))
print("  max ratio %.6f" % worst)

print("(c) concavity of xi -> J(eta, xi): largest second difference over grids (must be <= 0 up to quadrature error)")
worst = -1.0
xis = np.linspace(0.002, 0.998, 250)
for rho in (0.2, 0.6, 0.8, 0.95):
    for eta in (0.5, 0.1, 1 / 256, 1e-4):
        v = np.array([J(rho, eta, x) for x in xis])
        worst = max(worst, float(np.max(v[2:] - 2 * v[1:-1] + v[:-2])))
print("  largest second difference %.3e" % worst)

print("(d) eta -> J(eta, xi)/eta is non-increasing in eta: largest increase over grids (must be <= 0)")
worst = -1.0
etas = np.exp(np.linspace(np.log(1e-6), np.log(0.999), 200))
for rho in (0.2, 0.6, 0.8, 0.95):
    for xi in (1e-4, 0.01, 0.1, 0.5, 0.9):
        v = np.array([J(rho, e, xi) / e for e in etas])
        worst = max(worst, float(np.max(np.diff(v))))
print("  largest increase %.3e" % worst)

print("(e) hypercontractive floor  sup_t r^q K^-(t+rho^2)/(1+t), q = 1 + rho^2/t,  against the sharp floor")
for K, rho, r in [(256, 0.8, 0.9), (1024, 0.8, 0.95), (4096, 0.9, 0.9), (65536, 0.8, 0.9)]:
    ts = np.exp(np.linspace(np.log(1e-3), np.log(50), 4000))
    hc = np.max(r ** (1 + rho * rho / ts) * K ** (-(ts + rho * rho) / (1 + ts)))
    print("  K=%6d rho=%.2f r=%.2f  hypercontractive %.5f   sharp %.5f   K^-rho^2 %.5f" % (
        K, rho, r, hc, floor_share(K, rho, r), K ** (-rho * rho)))

print("(f) the floor's defining equation by two other quadratures (scipy's bivariate normal; scipy quad), and the")
print("    conditional probability that proposal 01's printed floor values give")
from scipy.stats import multivariate_normal, norm
from scipy.integrate import quad
for K, rho, r, printed in [(256, 0.8, 0.9, 0.0609), (256, 0.8, 0.95, 0.0934), (1024, 0.8, 0.9, 0.0301), (256, 0.9, 0.9, 0.0214)]:
    a = float(Phibar_inv(1.0 / K))
    sh = floor_share(K, rho, r); b = float(Phibar_inv(sh))
    mv = multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]]).cdf([-a, -b]) * K
    qd = quad(lambda g: norm.pdf(g) * norm.sf((b - rho * g) / np.sqrt(1 - rho * rho)), a, np.inf, epsabs=1e-14)[0] * K
    bp = float(Phibar_inv(printed))
    qp = quad(lambda g: norm.pdf(g) * norm.sf((bp - rho * g) / np.sqrt(1 - rho * rho)), a, np.inf, epsabs=1e-14)[0] * K
    print("  K=%4d rho=%.1f r=%.2f: floor %.5f; conditional probability there: %.12f (bivariate normal), %.12f (quad);"
          " at the printed %.4f it is %.4f" % (K, rho, r, sh, mv, qd, printed, qp))
