# Theorem 6.20.2 (chapter 6) with one leaf per parent: the model's floor on the share of a cluster's rows that must
# pass a stage explaining a share th of the cluster's score variance, to keep a share r of the rows above height zeta.
import numpy as np
from math import erf, sqrt
def Phibar(x): return 0.5 * (1 - np.vectorize(erf)(x / sqrt(2)))
x = np.linspace(-12, 12, 480001); dx = x[1] - x[0]
phi = np.exp(-x * x / 2) / sqrt(2 * np.pi)
print("th  zeta  r   share passing (floor)  rows of 2,000  targets per 2,000 rows")
for th in (0.2, 0.72, 0.81, 0.84, 0.91, 0.94):
    for zeta in (3.0, 4.0):
        # A = sqrt(th) * x ; P(U >= zeta | A) = Phibar((zeta - A) / sqrt(1 - th))
        w = phi * Phibar((zeta - sqrt(th) * x) / sqrt(1 - th)) * dx
        tail = np.cumsum(w[::-1])[::-1]            # P(A > a, U >= zeta) as a function of a = sqrt(th) x
        tot = float(Phibar(np.array([zeta]))[0])
        for r in (0.9, 0.95, 0.98):
            i = np.searchsorted(-tail, -r * tot)   # first index where tail < r * tot
            share = float(Phibar(np.array([x[i]]))[0])
            print(f"{th:4.2f} {zeta:3.1f} {r:4.2f}  {share:10.3e}  {2000*share:8.2f}  {2000*tot:6.2f}")
