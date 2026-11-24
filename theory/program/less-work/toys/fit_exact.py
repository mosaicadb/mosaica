# Fit the exact Borell-floor form share = Phibar(b), P(G2 >= b | G1 >= a_K) = r, to the same table; and sensitivities.
import math, numpy as np
from math import erfc, sqrt, log
def Phibar(x): return 0.5 * erfc(x / sqrt(2.0))
def Phibar_inv(p):
    lo, hi = -12.0, 12.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if Phibar(mid) > p: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)
vPhibar = np.vectorize(Phibar)
def exact_share(K, rho, r):
    a = Phibar_inv(1.0 / K)
    g = np.linspace(a, a + 10.0, 801); w = np.exp(-0.5 * g * g); w /= w.sum()
    lo, hi = -10.0, 10.0
    for _ in range(50):
        b = 0.5 * (lo + hi)
        if float((w * vPhibar((b - rho * g) / sqrt(1 - rho * rho))).sum()) > r: lo = b
        else: hi = b
    return Phibar(0.5 * (lo + hi))
def closed(K, rho, r):
    return Phibar(rho * Phibar_inv(1.0 / K) - Phibar_inv(1 - r) * sqrt(1 - rho * rho))
tab = {
    "glove N":      (1183514, [(250, 51054), (1000, 98086), (4000, 173545), (16000, 278369)]),
    "yahoo N":      (677305,  [(250, 7543), (1000, 18235), (4000, 41637), (16000, 96938)]),
    "LAION text N": (1000448, [(250, 18052), (1000, 38978), (4000, 78395), (16000, 175216)]),
    "sift N":       (1000000, [(250, 13278), (1000, 23193), (4000, 45632), (16000, 94975)]),
}
for name, (N, pts) in tab.items():
    best = None
    for rho in np.linspace(0.5, 0.97, 95):
        err = sum((log(exact_share(N / nb, rho, 0.95)) - log(rows / N)) ** 2 for nb, rows in pts)
        if best is None or err < best[0]: best = (err, rho)
    err, rho = best
    print("%-13s exact-floor form: rho_eff=%.3f rms log err %.3f | " % (name, rho, sqrt(err / 4)) + "; ".join("K=%d x%.2f" % (N / nb, exact_share(N / nb, rho, 0.95) / (rows / N)) for nb, rows in pts))
print()
print("sensitivity of the closed form at recall 0.95: share at K, rho")
for K in (1000, 16000, 500000):
    print("K=%d: " % K + ", ".join("rho %.2f -> %.5f" % (rho, closed(K, rho, 0.95)) for rho in (0.75, 0.80, 0.85, 0.88, 0.90, 0.95)))
print("exact floor at the same points")
for K in (1000, 16000):
    print("K=%d: " % K + ", ".join("rho %.2f -> %.5f" % (rho, exact_share(K, rho, 0.95)) for rho in (0.75, 0.80, 0.85, 0.88, 0.90, 0.95)))
