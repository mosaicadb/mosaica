# Check 5 [model]: rows returned by |Q| token-level threshold queries whose thresholds must sum to a given bound T
# (so that every unseen document has MaxSim below T). Equal counts per query token (the XTR-style top-k') against
# the allocation that equalises the score densities at the thresholds (the Lagrange condition).
import numpy as np
from math import erf, sqrt, pi
rng = np.random.default_rng(0)
Phi_bar = lambda z: 0.5*(1 - np.vectorize(erf)(z/sqrt(2)))
phi = lambda z: np.exp(-z*z/2)/sqrt(2*pi)
def run(nq, sd_log, N=1e7, zbar=3.5, tail="gauss"):
    mu = rng.normal(0.15, 0.03, nq); sg = 0.06*np.exp(sd_log*rng.normal(size=nq))
    # equal counts: common z
    T = np.sum(mu + zbar*sg)
    w_eq = N*nq*float(Phi_bar(np.array([zbar]))[0])
    # optimum: phi(z_i)/sg_i = lam, sum(mu + z_i sg_i) = T ; bisection on lam
    def zs(lam):
        v = lam*sg*sqrt(2*pi)
        return np.sqrt(np.maximum(-2*np.log(np.minimum(v, 1.0)), 0))
    lo, hi = 1e-300, 1e3
    for _ in range(200):
        mid = sqrt(lo*hi)
        if np.sum(mu + zs(mid)*sg) > T: lo = mid
        else: hi = mid
    z = zs(sqrt(lo*hi))
    w_opt = N*np.sum(Phi_bar(z))
    return w_eq, w_opt, z.min(), z.max()
print("log-sd of token spreads | rows, equal counts | rows, equal densities | ratio | z range at the optimum")
for sd in (0.0, 0.2, 0.4, 0.6):
    r = np.array([run(32, sd) for _ in range(20)])
    print("   %.1f   %10.0f   %10.0f   %.2f   %.2f to %.2f" % (sd, r[:, 0].mean(), r[:, 1].mean(), (r[:, 0]/r[:, 1]).mean(), r[:, 2].mean(), r[:, 3].mean()))
