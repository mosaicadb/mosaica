#!/usr/bin/env python3
"""(check_int.py with the bounds as CLAIMS.md states them: Lemmas B3 and B4.)
Item 2: the f64 thresholds (kern.rs int_thresholds, called at q.rs 1616-1625) and the margins (q.rs 1705-1724, rtab's
`up`) against exact rationals. Python floats are IEEE f64; the operation order is the code's. [model]
Claims checked on every case:
 T1 (Lemma B4): the ceiling's argument is >= K_in/sigma and the floor's argument <= K_out/sigma;
 T2: |y - K/sigma| <= 8.03 ub |y| + ub (3.001 |a| + 2.001 (fixed + |qm|))/(s sigma), ub = 2^-53;
 M1 (Lemma B3): sigma Rin >= x + e - b - (1.01 ub |b| + 2.02 ub e), for b of either sign;
 M2: sigma Rout >= b + e + d x - 2.0004 ub (|b| + e)."""
import math, sys
from fractions import Fraction as F
import numpy as np
ub = 2.0 ** -53
EPS = 2.0 ** -46
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
def f32(x): return float(np.float32(x))
def thresholds(t, tol, fixed, qm, alr, mr, s, sigma, dmax):
    cin = t - tol + fixed - qm
    cout = t - dmax * fixed - qm
    mag = abs(t) + abs(fixed) + abs(qm)
    vinv = 1.0 / sigma; vse = EPS / sigma
    r = 1.0 / s; a = alr * mr
    slack = (mag + abs(a)) * r * vse
    yi = (cin - a) * r * vinv; yo = (cout - a) * r * vinv
    return yi, yo, yi + slack + abs(yi) * EPS, yo - slack - abs(yo) * EPS, a, slack
nT = badT1 = badT2 = 0
minspare = float("inf")
for trial in range(400000):
    s = f32(10 ** rng.uniform(-7, 1)); sigma = f32(10 ** rng.uniform(-9, -2))
    alr = f32(rng.normal() * 10 ** rng.uniform(-1, 3)); mr = f32(rng.uniform(-2.2, 0.2))
    qm = f32(rng.uniform(-1.5, 1.5)); fixed = f32(4e-6 + 10 ** rng.uniform(-7, -1))
    dmax = f32(1.0) if trial % 3 else f32(10 ** rng.uniform(0, 6))
    tol = 0.0 if trial % 2 else 10 ** rng.uniform(-9, 3)
    mode = trial % 4
    if mode == 0: t = rng.uniform(-1.5, 1.5)
    elif mode == 1:   # K_in / sigma next to an integer, stepped by a few ulps
        k = int(rng.integers(-2000000, 2000000))
        t = float(F(k) * F(sigma) * F(s) + F(tol) - F(fixed) + F(qm) + F(alr) * F(mr)); t = np.nextafter(t, math.inf if rng.random() < .5 else -math.inf) if rng.random() < .7 else t; t = float(t)
    elif mode == 2:   # K_out / sigma next to an integer
        k = int(rng.integers(-2000000, 2000000))
        t = float(F(k) * F(sigma) * F(s) + F(dmax) * F(fixed) + F(qm) + F(alr) * F(mr)); t = float(np.nextafter(t, math.inf if rng.random() < .5 else -math.inf))
    else:             # cin - a at cancellation
        t = float(F(tol) - F(fixed) + F(qm) + F(alr) * F(mr)) * (1 + rng.normal() * 1e-15)
    yi, yo, ai, ao, a, slack = thresholds(t, tol, fixed, qm, alr, mr, s, sigma, dmax)
    if not (math.isfinite(ai) and math.isfinite(ao)): continue
    A = F(alr) * F(mr)
    Kin = (F(t) - F(tol) + F(fixed) - F(qm) - A) / F(s) / F(sigma)
    Kout = (F(t) - F(dmax) * F(fixed) - F(qm) - A) / F(s) / F(sigma)
    nT += 1
    badT1 += (F(ai) < Kin) + (F(ao) > Kout)
    mag = F(abs(t)) + F(fixed) + abs(F(qm))
    bnd = lambda y: F(8.03) * F(ub) * abs(F(y)) + F(ub) * (F(3.001) * abs(A) + F(2.001) * (F(fixed) + abs(F(qm)))) / (F(s) * F(sigma))
    badT2 += (abs(F(yi) - Kin) > bnd(yi)) + (abs(F(yo) - Kout) > bnd(yo))
    den = float(bnd(yi)); 
    if den > 0: minspare = min(minspare, float(F(ai) - Kin) / den)
print(f"thresholds: {nT} cases; argument on the wrong side of K/sigma (T1): {badT1}; |y - K/sigma| above the bound of Lemma B4 (T2): {badT2}; least (argument - K_in/sigma) / (that bound): {minspare:.2f}")

def up(x): return math.ceil(x + (abs(x) + 1.0) * 1e-12)
nM = badM1 = badM2 = shortin = shortout = posb = badpos = 0
worst_in = worst_out = 0.0
for trial in range(400000):
    sg = f32(10 ** rng.uniform(-9, -3)); units = int(rng.choice([4, 8, 16, 32, 64]))
    e = units * sg / 2 * rng.uniform(1, 30) * (1 + 2e-6)
    d = 1.0 if trial % 2 else f32(rng.uniform(0.0, 3.0))
    bsign = 1 if trial % 3 == 0 else -1
    b = f32(bsign * sg * rng.uniform(0.01, 1.0) * 2 ** 20 * units / 64)        # an f32 offset widened; its f64 partial sums are also tried below
    if trial % 5 == 0: b = b + f32(b * 1e-3)                                    # a sum of two parts' offsets
    k = int(rng.integers(-3, 4)) if trial % 3 else int(rng.integers(-3000000, 3000000))
    side = trial % 2
    # place the IN quotient (side 0) or the OUT quotient (side 1) next to the integer k
    x = (k * sg - e + b) if side == 0 else ((k * sg - b - e) / d if d > 0 else rng.uniform(0, 1))
    x = x * (1 + rng.normal() * 2e-16) + rng.normal() * sg * 1e-11
    if not (x >= 0): continue
    q_in = (x + e - b) / sg; q_out = (b + e + d * x) / sg
    ex_in = (F(x) + F(e) - F(b)) / F(sg); ex_out = (F(b) + F(e) + F(d) * F(x)) / F(sg)
    rin, rout = up(q_in), up(q_out)
    nM += 1
    shortin += F(rin) < ex_in; shortout += F(rout) < ex_out
    if F(rin) < ex_in: worst_in = max(worst_in, float(ex_in - rin))
    if F(rout) < ex_out: worst_out = max(worst_out, float(ex_out - rout))
    badM1 += F(rin) * F(sg) < F(x) + F(e) - F(b) - F(1.0002) * F(ub) * abs(F(b)); posb += b >= 0; badpos += (b >= 0) and (F(rin) * F(sg) < F(x) + F(e) - F(b) - F(1.0002) * F(ub) * abs(F(b)))
    badM2 += F(rout) * F(sg) < F(b) + F(e) + F(d) * F(x) - F(2.0004) * F(ub) * (abs(F(b)) + F(e))
print(f"margins: {nM} cases, a third with B >= 0; Rin below the exact quotient: {shortin} (by at most {worst_in:.2e} steps); Rout below it: {shortout} (by at most {worst_out:.2e} steps)")
print(f"         sigma Rin below x + e - b - 1.0002 ub |b| (M1): {badM1} (of them with B >= 0: {badpos} in {posb} cases); sigma Rout below b + e + d x - 2.0004 ub (|b| + e) (M2): {badM2}")
