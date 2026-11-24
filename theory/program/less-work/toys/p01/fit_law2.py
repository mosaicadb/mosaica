# Two-parameter (rho, D) "Shannon form": share = Phibar(rho*sqrt(D*(1-K^(-2/D))) - z_r*sqrt(1-rho^2))
import math, numpy as np
from fit_law import Phibar, Phibar_inv, tab
def share2(K, rho, D, r):
    A = math.sqrt(D * (1.0 - K ** (-2.0 / D)))
    return Phibar(rho * A - Phibar_inv(1 - r) * math.sqrt(1 - rho * rho))
r = 0.95
for name in ["glove N", "yahoo N", "LAION text N", "sift N"]:
    N, pts = tab[name]
    best = None
    for D in [4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64, 128, 1e6]:
        for rho in np.linspace(0.3, 0.995, 696):
            err = sum((math.log(share2(N / nb, rho, D, r)) - math.log(rows / N)) ** 2 for nb, rows in pts)
            if best is None or err < best[0]:
                best = (err, rho, D)
    err, rho, D = best
    print("%-13s rho=%.3f D=%g rms log err=%.3f |" % (name, rho, D, math.sqrt(err / len(pts))),
          "; ".join("K=%d x%.2f" % (N / nb, share2(N / nb, rho, D, r) / (rows / N)) for nb, rows in pts))
