#!/usr/bin/env python3
"""Item 1, Lemma A2: the rounding of the deterministic weights against `ewdet` (q.rs 791).
Per coordinate c, with qv, mv in f64, sig in f32, alpha = alr in f32 (all exact rationals once given):
  true  = qv sig - alpha mv sig
  wq    = fl32(fl64(qv sig))                      q.rs 479
  mv32  = fl32(mv); wm = fl32(mv32 sig)           mod.rs 1926, 1287
  wm1   = fl32(fl64(mv sig))                      mod.rs 1898 (what l1m sums, times 1.001: mod.rs 1921)
  combined tables: ideal weight wq - alpha wm (real)                     Proposition 1.6.8 (i)
  own tables:      w = fl32(wq - fl32(alpha wm))                         q.rs 788;  wbar = wq - fl32(alpha wm) (real)
Claims, checked in exact rationals:
  W1 |wq - alpha wm - true| <= 1.0001 u |wq| + 2.0001 u |alpha| |wm1|
  W2 |w - true|             <= 2.0001 u |wq| + 4.0001 u |alpha| |wm1|
  W3 |wbar - true|          <= 1.0001 u |wq| + 3.0001 u |alpha| |wm1|,   |w - wbar| <= u |w|
and the share of ewdet's per-coordinate allowance A = 12 u (|wq| + 1.001 |alpha| |wm1|) that DECODED_MAX = 3.5 leaves
per unit of decoded value, A / 3.5: the ratios  3.5 |error| / A  must be <= 1 for ewdet alone to cover the error."""
import sys
import numpy as np
from fractions import Fraction as F
from fl32 import u, f32, near_pow2
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
def gen(kind, N):
    if kind == 0:      # general
        qv = rng.standard_normal(N) * 10.0 ** rng.uniform(-6, 2, N); mv = rng.standard_normal(N) * 10.0 ** rng.uniform(-6, 2, N)
        sig = 10.0 ** rng.uniform(-4, 1, N); al = rng.standard_normal(N) * 10.0 ** rng.uniform(-3, 4, N)
    elif kind == 1:    # every factor just above a power of two; the query's weight far below the centre's
        mv = near_pow2(rng, N, 2.0 ** -9); sig = np.abs(near_pow2(rng, N, 2.0 ** -9)); al = near_pow2(rng, N, 2.0 ** -9)
        qv = mv * al * 2.0 ** -rng.integers(20, 30, N) * rng.uniform(1, 2, N) * rng.choice([-1, 1], N)
    elif kind == 2:    # the query's weight cancels the centre's (w near 0)
        mv = near_pow2(rng, N, 2.0 ** -9); sig = np.abs(near_pow2(rng, N, 2.0 ** -9)); al = near_pow2(rng, N, 2.0 ** -9)
        qv = mv * al * (1 + rng.standard_normal(N) * 10.0 ** rng.uniform(-9, -3, N))
    else:              # factors just above powers of two, the two weights of like size
        mv = near_pow2(rng, N, 2.0 ** -9); sig = np.abs(near_pow2(rng, N, 2.0 ** -9)); al = near_pow2(rng, N, 2.0 ** -9)
        qv = near_pow2(rng, N, 2.0 ** -9) * np.abs(mv * al) * 2.0 ** rng.integers(-3, 4, N)
    return qv, mv, sig.astype(f32), al.astype(f32)
def code(qv, mv, sig, al):
    s64 = sig.astype(np.float64)
    wq = (qv * s64).astype(f32)
    wm = mv.astype(f32) * sig
    wm1 = (mv * s64).astype(f32)
    p = al * wm
    w = wq - p
    return wq, wm, wm1, p, w
tot = 0; bad = [0, 0, 0, 0]; worst = [0.0, 0.0, 0.0]; arg = None
names = ["general", "factors just above powers of two, |wq| << |alpha wm|", "wq cancels alpha wm", "like sizes"]
for kind in range(4):
    best = [0.0, 0.0, 0.0]
    for rep in range(12):
        N = 400000
        qv, mv, sig, al = gen(kind, N)
        wq, wm, wm1, p, w = code(qv, mv, sig, al)
        # f64 estimate of the three ratios, to pick the cases checked exactly
        s64, a64 = sig.astype(np.float64), al.astype(np.float64)
        true = qv * s64 - a64 * mv * s64
        A = 12 * u * (np.abs(wq.astype(np.float64)) + 1.001 * np.abs(a64) * np.abs(wm1.astype(np.float64)))
        ok = A > 0
        r_own = np.where(ok, 3.5 * np.abs(w.astype(np.float64) - true) / np.where(ok, A, 1), 0)
        idx = np.concatenate([np.argsort(r_own)[-150:], rng.integers(0, N, 1500)])
        for i in idx:
            Q, M, S, AL = F(float(qv[i])), F(float(mv[i])), F(float(sig[i])), F(float(al[i]))
            T = Q * S - AL * M * S
            WQ, WM, WM1, P, W = (F(float(x[i])) for x in (wq, wm, wm1, p, w))
            e1, e2, e3 = abs(WQ - AL * WM - T), abs(W - T), abs(WQ - P - T)
            b = lambda cq, cm: F(cq) * F(u) * abs(WQ) + F(cm) * F(u) * abs(AL) * abs(WM1)
            tot += 1
            bad[0] += e1 > b(1.0001, 2.0001); bad[1] += e2 > b(2.0001, 4.0001); bad[2] += e3 > b(1.0001, 3.0001)
            bad[3] += abs(W - (WQ - P)) > F(u) * abs(W)
            Aex = 12 * F(u) * (abs(WQ) + F(1.001) * abs(AL) * abs(WM1))
            if Aex > 0:
                rr = [float(F(7, 2) * e / Aex) for e in (e1, e2, e3)]
                for k in range(3):
                    best[k] = max(best[k], rr[k])
                    if rr[k] > worst[k]:
                        worst[k] = rr[k]
                        if k == 1: arg = (float(qv[i]).hex(), float(mv[i]).hex(), float(sig[i]).hex(), float(al[i]).hex(), rr[k])
    print(f"  {names[kind]:58s} largest 3.5 |error| / A: combined {best[0]:.4f}, own (w) {best[1]:.4f}, own before the last rounding {best[2]:.4f}")
print(f"{tot} coordinates checked in exact rationals; above W1: {bad[0]}, above W2: {bad[1]}, above W3: {bad[2]}, |w - wbar| > u |w|: {bad[3]}")
print(f"largest 3.5 |error| / A overall: combined {worst[0]:.4f}, own {worst[1]:.4f}, own before the last rounding {worst[2]:.4f}")
print(f"own tables, the coordinate with the largest ratio (qv, mv as f64 hex; sig, alr as f32 values in hex): {arg}")
print("a ratio above 1 means: with a decoded value of 3.5 on that coordinate, ewdet's share for it is less than the weight's rounding error")
