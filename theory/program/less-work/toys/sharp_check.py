# Check 1: the sharp cluster cut and the sharp key bound (exact support function of
# {x : |x| <= R, x.mhat = a, lo <= x.phat <= hi}) against the built bounds of Prop 1.7.1 / Lemma 1.7.2.
import numpy as np
rng = np.random.default_rng(1)

def unit(v): return v / np.linalg.norm(v)

def built_cut(beta, rho, lo, hi, R):
    bh = max(beta*lo, beta*hi)
    return bh + rho*R

def sharp_cut(beta, rho, lo, hi, R):
    # max over u in [max(lo,-R), min(hi,R)] of beta*u + rho*sqrt(R^2-u^2)
    lo2, hi2 = max(lo, -R), min(hi, R)
    ustar = beta*R/np.hypot(beta, rho) if (beta != 0 or rho != 0) else 0.0
    u = min(max(ustar, lo2), hi2)
    return beta*u + rho*np.sqrt(max(R*R-u*u, 0.0))

def U1(qm, sq, a, R):  # annulus: qm = q.mhat, sq = |q_m|
    return qm*a + sq*np.sqrt(max(R*R-a*a, 0))

def U2(beta, lo, hi, rm, rp, a, R):  # built table + remainder
    return max(beta*lo, beta*hi) + rm*a + rp*np.sqrt(max(R*R-a*a, 0))

def Usharp(qm, b, qrest, c0, s0, lo, hi, a, R):
    # x = a mhat + tau ptil + x_rest; u = c0 a + s0 tau in [lo,hi]; |x_rest|^2 <= R^2 - a^2 - tau^2
    w2 = R*R - a*a
    if w2 < 0: return -np.inf
    w = np.sqrt(w2)
    tl, th = max((lo - c0*a)/s0, -w), min((hi - c0*a)/s0, w)
    if tl > th: return -np.inf   # no row can have this key
    den = np.hypot(b, qrest)
    ts = b*w/den if den > 0 else 0.0
    t = min(max(ts, tl), th)
    return qm*a + b*t + qrest*np.sqrt(max(w2 - t*t, 0.0))

viol = 0; dom_viol = 0; n_tot = 0; gain = []; tight_gap = []; conc_viol = 0; cut_viol = 0; cut_gain = []
for trial in range(4000):
    n = rng.integers(4, 12)
    R = 1.0
    mhat = unit(rng.normal(size=n)); phat = unit(mhat*rng.uniform(0, 2) + rng.normal(size=n))
    q = unit(phat*rng.uniform(0, 3) + rng.normal(size=n))
    c0 = mhat@phat; s0 = np.sqrt(1-c0*c0); ptil = (phat - c0*mhat)/s0
    beta = q@phat; qperp = q - beta*phat; rho = np.linalg.norm(qperp)
    qm = q@mhat; sq = np.sqrt(max(1-qm*qm, 0)); b = q@ptil
    qrest = np.sqrt(max(1 - qm*qm - b*b, 0))
    rm = qperp@mhat; rp = np.sqrt(max(rho*rho - rm*rm, 0))
    # a cluster: random points on the sphere around mhat
    X = np.array([unit(mhat*rng.uniform(0.5, 3) + rng.normal(size=n)) for _ in range(40)])
    u = X@phat; lo, hi = u.min(), u.max()
    s = X@q
    # cut
    bc, sc = built_cut(beta, rho, lo, hi, R), sharp_cut(beta, rho, lo, hi, R)
    if s.max() > sc + 1e-12: cut_viol += 1
    if sc > bc + 1e-12: cut_viol += 1
    cut_gain.append(bc - sc)
    for i in range(len(X)):
        a = X[i]@mhat
        us = Usharp(qm, b, qrest, c0, s0, lo, hi, a, R)
        ub = min(U1(qm, sq, a, R), U2(beta, lo, hi, rm, rp, a, R))
        n_tot += 1
        if s[i] > us + 1e-10: viol += 1
        if us > ub + 1e-10: dom_viol += 1
        gain.append(ub - us)
    # tightness: construct the maximiser for one key and compare
    a = X[0]@mhat
    w2 = 1 - a*a; w = np.sqrt(w2)
    tl, th = max((lo - c0*a)/s0, -w), min((hi - c0*a)/s0, w)
    den = np.hypot(b, qrest); ts = b*w/den; t = min(max(ts, tl), th)
    qr = q - qm*mhat - b*ptil
    xr = unit(qr)*np.sqrt(max(w2 - t*t, 0)) if np.linalg.norm(qr) > 1e-12 else 0*q
    x = a*mhat + t*ptil + xr
    assert abs(np.linalg.norm(x) - 1) < 1e-9 and lo - 1e-9 <= x@phat <= hi + 1e-9 and abs(x@mhat - a) < 1e-9
    tight_gap.append(Usharp(qm, b, qrest, c0, s0, lo, hi, a, R) - x@q)
    # concavity in the key on the feasible key interval
    A = np.linspace(-0.999, 0.999, 401)
    v = np.array([Usharp(qm, b, qrest, c0, s0, lo, hi, aa, R) for aa in A])
    f = np.isfinite(v)
    idx = np.where(f)[0]
    if len(idx) > 3:
        assert idx[-1] - idx[0] + 1 == len(idx)   # feasible keys form an interval
        vv = v[idx]
        d2 = vv[2:] - 2*vv[1:-1] + vv[:-2]
        if d2.max() > 1e-9: conc_viol += 1
print("rows checked", n_tot, "soundness violations", viol, "sharp above built", dom_viol)
print("cut: violations", cut_viol, "mean (built - sharp)", np.mean(cut_gain), "max", np.max(cut_gain))
print("key bound: mean (built - sharp)", np.mean(gain), "median", np.median(gain), "max", np.max(gain))
print("tightness: max |sharp - attained|", np.max(np.abs(tight_gap)))
print("concavity violations", conc_viol)
