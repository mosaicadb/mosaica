# Closed-form read law: predicted rows-read ratio against 2,000-row clusters at N = 0.96M, and seed sensitivity.
import math
from fit_exact import Phibar, Phibar_inv, closed
N = 960000
for rho in (0.80, 0.85, 0.90):
    for r in (0.9, 0.95, 0.99):
        base = closed(N / 2000, rho, r)
        print("rho %.2f recall %.2f: rows relative to 2,000-row clusters at 1000/1500/2356/3000/4000/8000 rows a cluster: " % (rho, r)
              + " / ".join("%.2f" % (closed(N / s, rho, r) / base) for s in (1000, 1500, 2356, 3000, 4000, 8000))
              + "   | clusters read at 2,000: %.1f, at 1,000: %.1f" % (base * N / 2000, closed(N / 1000, rho, r) * N / 1000))
print()
for K in (480, 2412, 4823):
    for rho in (0.80, 0.85, 0.90):
        e = 1e-4
        d = (math.log(closed(K, rho + e, 0.95)) - math.log(closed(K, rho - e, 0.95))) / (2 * e)
        print("K=%d rho=%.2f: d ln(share)/d rho = %.1f ; a 2%% .. 9%% spread of rows is a spread of rho of %.4f .. %.4f" % (K, rho, d, 0.02 / -d, 0.09 / -d))
