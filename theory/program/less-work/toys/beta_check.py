# Check 6: the sharp bounds are the built bounds with the best beta.  Prop 1.7.1 and Lemma 1.7.2 (ii) hold for any beta.
#   cut:  min over beta of  max(beta lo, beta hi) + |q - beta p| R   =  sharp cut
#   key:  min over beta of  max(beta lo, beta hi) + ((q - beta p).mhat) a + |(q - beta p)_m| sqrt(R^2 - a^2)  =  U_sharp(a)
import numpy as np
rng = np.random.default_rng(5)
unit = lambda v: v/np.linalg.norm(v)
B = np.linspace(-3, 3, 240001)
e1 = e2 = e3 = 0
for trial in range(400):
    n = int(rng.integers(4, 10)); R = 1.0
    mhat = unit(rng.normal(size=n)); p = unit(mhat*rng.uniform(0, 2) + rng.normal(size=n)); q = unit(p*rng.uniform(0, 3) + rng.normal(size=n))
    X = np.array([unit(mhat*rng.uniform(0.5, 3) + rng.normal(size=n)) for _ in range(30)])
    u = X@p; lo, hi = u.min(), u.max()
    b0 = q@p; rho = np.sqrt(1 - b0*b0)
    # cut
    cutB = np.maximum(B*lo, B*hi) + np.sqrt(rho*rho + (b0 - B)**2)*R
    us = b0*R/np.hypot(b0, rho); uu = min(max(us, lo), hi); sharp = b0*uu + rho*np.sqrt(R*R - uu*uu)
    e1 = max(e1, abs(cutB.min() - sharp))
    # closed-form beta* when the hi end binds
    if us > hi and hi > 0:
        bs = b0 - rho*hi/np.sqrt(R*R - hi*hi)
        if bs >= 0: e3 = max(e3, abs(bs*hi + np.sqrt(rho*rho + (b0-bs)**2)*R - sharp))
    # key bound at a few keys
    c0 = mhat@p; s0 = np.sqrt(1 - c0*c0); pt = (p - c0*mhat)/s0
    qm = q@mhat; b = q@pt; qrest = np.sqrt(max(1 - qm*qm - b*b, 0))
    for a in (X@mhat)[:5]:
        w = np.sqrt(R*R - a*a)
        tl, th = max((lo - c0*a)/s0, -w), min((hi - c0*a)/s0, w)
        t = min(max(b*w/np.hypot(b, qrest), tl), th)
        ush = qm*a + b*t + qrest*np.sqrt(max(w*w - t*t, 0))
        rm = qm - B*c0; nrm2 = rho*rho + (b0 - B)**2 - rm*rm
        U2 = np.maximum(B*lo, B*hi) + rm*a + np.sqrt(np.maximum(nrm2, 0))*w
        e2 = max(e2, abs(U2.min() - ush))
print("max |min_beta cut - sharp cut| %.1e ; max |min_beta U2 - U_sharp| %.1e ; closed-form beta* error %.1e" % (e1, e2, e3))
