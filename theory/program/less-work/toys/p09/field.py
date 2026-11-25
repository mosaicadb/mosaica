# The field's shape over the range of the answers' keys (Model 3.3): the pooled regression of ln U on the answer cell's
# standardised key Z = (a - ybar_q)/sd_q over pairs with U in [3/K, 0.2], linear and quadratic, and the local hazard.
#   python3 field.py <name> <substring...>
import glob, sys
import numpy as np
from p09lib import *

name = sys.argv[1]
fs = sorted(glob.glob(f"{W9}/{name}/ev_*.npz"))
for sub in sys.argv[2:]:
    fs = [f for f in fs if sub in f]
print("file,K,pairs used,chi per sd (linear fit),R2 linear,R2 quadratic,chi per unit score,mean Z,ln U at mean Z,chi at Z lower decile,chi at Z upper decile")
for f in fs:
    E = np.load(f); K = int(E["K"]); U = E["U"].astype(np.float64); a = E["a"].astype(np.float64)
    Z = (a - E["ybar"][:, None]) / E["ysd"][:, None]
    ok = np.isfinite(Z) & (U >= 3.0 / K) & (U <= 0.2)
    z = Z[ok]; l = np.log(U[ok])
    p1 = np.polyfit(z, l, 1); p2 = np.polyfit(z, l, 2)
    r1 = 1 - np.var(l - np.polyval(p1, z)) / np.var(l); r2 = 1 - np.var(l - np.polyval(p2, z)) / np.var(l)
    zl, zu = np.quantile(z, 0.1), np.quantile(z, 0.9)
    print(f"{f.split('/ev_')[1][:-4]},{K},{ok.sum()},{-p1[0]:.3f},{r1:.3f},{r2:.3f},{-p1[0] / E['ysd'].mean():.1f},{z.mean():.2f},"
          f"{np.polyval(p2, z.mean()):.2f},{-(2 * p2[0] * zl + p2[1]):.3f},{-(2 * p2[0] * zu + p2[1]):.3f}")
