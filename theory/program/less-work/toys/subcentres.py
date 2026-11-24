"""Spread of ln p_c between clusters that share zeta but differ in their sub-centres' realised offsets along q.
J sub-populations of equal weight, offsets d_j ~ N(0, s^2) spreads (centred within the cluster), common within
spread w = sqrt(1 - s^2), so the cluster's variance along q is 1 on average. numpy only."""
import math
import numpy as np
rng = np.random.default_rng(3)
pb = np.vectorize(lambda z: 0.5 * math.erfc(z / math.sqrt(2)))
for J in (16,):
    for s in (0.3, 0.5, 0.65, 0.8):
        w = math.sqrt(1 - s * s)
        for zeta in (3.0, 4.0, 5.0):
            d = s * rng.standard_normal((20000, J))
            d -= d.mean(axis=1, keepdims=True)
            sd_c = np.sqrt(w * w + (d ** 2).mean(axis=1))          # the cluster's realised spread along q
            p = pb((zeta * sd_c[:, None] - d) / w).mean(axis=1)    # threshold at zeta realised spreads
            lr = np.log(p) - math.log(pb(zeta))
            q = np.quantile(lr, [0.1, 0.5, 0.9])
            print(f"J={J} rms offset {s:.2f} zeta {zeta}: sd of ln p_c {lr.std():.2f}; 10/50/90% of ln(p_c/Phibar(zeta)) {q[0]:+.2f} {q[1]:+.2f} {q[2]:+.2f}")
# single sub-population lower bound of Proposition 3.1
for d, w in ((1.0, 0.87), (1.5, 0.87), (2.0, 0.87)):
    print(f"one sixteenth at offset {d}, w {w}, zeta 4: factor >= {pb((4-d)/w)/16/pb(4.0):.2f}")
