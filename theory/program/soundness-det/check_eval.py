#!/usr/bin/env python3
"""Item 1, Lemma A5: the f32 evaluation of a deterministic interval (q.rs 1939-1962), against exact rationals.
Inputs, all f32: qm, alr, mr, s, A (= adet), R (= rho), dwa, fixed, e2 (= fl32(edet + ewdet)), dial.  The code:
  P = fma(alr, mr, qm); sa = s A; est = P + sa; fl = 16u (|P| + |sa|)
  hh = (dwa R) c6 + (fixed + fma(s, e2, fl)),  c6 = fl32(1 + 1e-6);  lb = est - hh;  ub = est + hh dial
Claim: with est* = qm + alr mr + s A and G = dwa R c6 + fixed + s e2 (reals),
  lb <= est* - (1 - 4u) G - 11 u (|P| + |sa|)    and, for dial >= 1,    ub >= est* + (1 - 4u) G + 11 u (|P| + |sa|).
Cases with an f32 underflow or overflow in any operation are left out (the lemma excludes them) and counted."""
import sys
import numpy as np
from fractions import Fraction as F
from fl32 import u, f32, fma32, near_pow2
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 9)
c6 = f32(1.0 + 1e-6)
tiny = float(np.finfo(np.float32).tiny)
def run(qm, alr, mr, s, A, R, dwa, fixed, e2, dial):
    P = fma32(alr, mr, qm); sa = s * A; est = P + sa
    fl = f32(16 * u) * (np.abs(P) + np.abs(sa))
    hh = (dwa * R) * c6 + (fixed + fma32(s, e2, fl))
    return P, sa, est, fl, hh, est - hh, est + hh * dial
tot = skipped = bad_lb = bad_ub = 0; worst = -1e9
names = ["general", "qm + alr mr cancels", "P + s A cancels", "est near hh", "mantissas just above powers of two", "small and large magnitudes"]
for kind in range(6):
    N = 40000
    lg = lambda a, b: 10.0 ** rng.uniform(a, b, N)
    sgn = lambda: rng.choice([-1.0, 1.0], N)
    qm = rng.uniform(-1.6, 1.6, N); alr = sgn() * lg(-2, 3); mr = rng.uniform(-2.3, 0.2, N); s = lg(-6, 1)
    A = sgn() * lg(-3, 3); R = lg(-9, 1); dwa = lg(-4, 3); fixed = 4e-6 + lg(-8, -1); e2 = lg(-12, -3)
    dial = np.where(rng.random(N) < 0.5, 1.0, 1 + lg(-7, 1))
    if kind == 1: qm = -alr.astype(f32).astype(np.float64) * mr.astype(f32) * (1 + rng.standard_normal(N) * lg(-8, -5))
    if kind == 2:
        qm = rng.uniform(-1.6, 1.6, N); alr = sgn() * lg(-2, 1)
        A = -(qm + alr * mr) / s * (1 + rng.standard_normal(N) * lg(-8, -5))
    if kind == 3:
        R = lg(-3, 0); dwa = np.abs(qm + alr * mr + s * A) / R * (1 + rng.standard_normal(N) * lg(-8, -4))
    if kind == 4:
        qm, alr, mr, s, A, R, dwa = (near_pow2(rng, N, 2.0 ** -9, -3, 3) for _ in range(7)); s, R, dwa = np.abs(s), np.abs(R), np.abs(dwa)
        fixed = np.abs(near_pow2(rng, N, 2.0 ** -9, -18, -4)); e2 = np.abs(near_pow2(rng, N, 2.0 ** -9, -30, -8))
    if kind == 5:
        qm = sgn() * lg(-20, 0); alr = sgn() * lg(-6, 6); mr = sgn() * lg(-12, 0.3); s = lg(-9, 2); A = sgn() * lg(-12, 6)
        R = lg(-20, 2); dwa = lg(-10, 6); fixed = 4e-6 + lg(-12, 2); e2 = lg(-25, 0)
    v = [x.astype(f32) for x in (qm, alr, mr, s, A, R, dwa, fixed, e2, dial)]
    with np.errstate(all="ignore"):
        P, sa, est, fl, hh, lb, ub = run(*v)
        inter = [P, sa, est, fl, hh, lb, ub, v[1] * v[2], v[6] * v[5], v[3] * v[8], hh * v[9]]
        good = np.ones(N, bool)
        for x in inter: good &= np.isfinite(x) & ((x == 0) | (np.abs(x) >= tiny))
    good &= (v[1].astype(np.float64) * v[2].astype(np.float64) == 0) | (np.abs(v[1].astype(np.float64) * v[2].astype(np.float64)) >= tiny)
    wk = 0.0
    for i in np.nonzero(good)[0]:
        Fq = [F(float(x[i])) for x in v]
        QM, AL, MR, S, AA, RR, DW, FX, E2, DL = Fq
        ests = QM + AL * MR + S * AA
        G = DW * RR * F(float(c6)) + FX + S * E2
        extra = 11 * F(u) * (abs(F(float(P[i]))) + abs(F(float(sa[i]))))
        need = (1 - 4 * F(u)) * G + extra
        tot += 1
        b1 = F(float(lb[i])) > ests - need; b2 = F(float(ub[i])) < ests + need
        bad_lb += b1; bad_ub += b2
        hf = F(float(hh[i]))
        if hf > 0: wk = max(wk, float(need / hf))
    skipped += int((~good).sum()); worst = max(worst, wk)
    print(f"  {names[kind]:40s} cases {int(good.sum()):6d}; largest ((1 - 4u) G + 11 u (|P| + |sa|)) / hh: {wk:.9f}")
print(f"{tot} cases in exact rationals ({skipped} left out for an f32 underflow or overflow); lb above est* - need: {bad_lb}; ub below est* + need (dial >= 1): {bad_ub}")
