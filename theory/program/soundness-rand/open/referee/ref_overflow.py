"""Referee's check of O5 and O7 (d): rand_half's formulas (q.rs:1437-1496, as ../../CLAIMS.md C0 lists them) in f32,
for four coded blocks, with the stored tan the encoder can actually produce.
Fused operations are evaluated as fl(fl(a b) + c): one rounding more than the code, immaterial at this scale."""
import math, sys
import numpy as np
from ref_enc import store_tan, INF
f32 = np.float32
np.seterr(all='ignore')
ONE6 = f32(1.0) + f32(1e-6)


def rand_half(c0, h0, blocks, csgl, dial):
    """blocks: (ybar, kap, tbar, nd, A, dk, ekw, inb) as f32"""
    e = f32(c0); hpar = f32(h0); var = f32(0.0)
    for (yv, kap, th, nd, aj, dk, ekw, inb) in blocks:
        ab = f32(f32(f32(yv * th) * ONE6) * nd)
        v = f32(f32(ab * ab) * inb)
        eb = f32(kap * aj)
        e = f32(e + eb)
        hpar = f32(f32(dk * abs(eb)) + hpar)
        hpar = f32(f32(kap * ekw) + hpar)
        var = f32(var + v)
    sdv = np.sqrt(var)
    hh = f32(f32(f32(csgl * sdv) + hpar) * ONE6)
    return float(f32(e - hh)), float(f32(e + f32(hh * dial))), float(e), float(hh)


d = 4096
blk = lambda yv, kap, th, nd, A: (f32(yv), f32(kap), f32(th), f32(nd), f32(A), f32(1e-6), f32(1e-7 * nd), f32(1.0 / d))
print("O5: one of four blocks degenerate (kappa = 0, tan = +inf), the others ordinary")
ordinary = [blk(1.0, 2.0, 0.3, 0.5, 0.2)] * 3
for nd, name in ((0.5, "nd > 0"), (0.0, "nd = 0 (query and centre both vanish on the block)")):
    lb, ub, e, hh = rand_half(0.3, 1e-5, ordinary + [blk(1.0, 0.0, INF, nd, 0.2)], f32(9.18), f32(1.0))
    print("   %-52s e = %.6g  hh = %s  lb = %s  ub = %s   lb >= t: %s  ub < t: %s (any t)" % (name, e, hh, lb, ub, lb >= -1e38, ub < 1e38))
print("O7 (d): four regular blocks on a code point (tan phi = 0), |y| = 1e25, |Delta| = 1e13, kappa A* = 1e38 each, n_j = 4096")
tn = 0.0 * (1.0 + 1e-7) + 1e-100          # the repair's need for a computed tan of 0
cases = [("t = 0 exactly (what o3_overflow.py stores; the encoder cannot store it)", 0.0),
         ("the escape for the need 1e-100 (uncalibrated table of zeros)", float(store_tan(tn, [f32(0.0)] * 15)[0])),
         ("a fitted table whose first value is 0.01", float(store_tan(tn, [f32(0.01 * 1.5 ** i) for i in range(15)])[0])),
         ("a table whose first value is 1e-18", 1e-18), ("a table whose first value is 1e-19", 1e-19), ("a table whose first value is 1e-30", 1e-30)]
for name, t in cases:
    b = [blk(1e25, 1e25 / 16.0, t, 1e13, 16.0 * 1e13)] * 4      # |o| = 16, cos = 1: kappa = |y| / |o|, A* = |o| |Delta|
    lb, ub, e, hh = rand_half(0.3, 1e-5, b, f32(9.18), f32(1.0))
    print("   stored tan %-10.3g %-72s e = %s  hh = %-10.4g lb = %-5s %s" % (t, name, e, hh, lb, "DECISION AT AN OVERFLOW" if lb == INF or ub == -INF else "no decision"))
print("   threshold: ab = ybar tbar nd (1 + 2^-20) < 2^64 = %.4g needs tbar < %.3g at ybar nd = 1e38" % (2.0 ** 64, 2.0 ** 64 / 1e38))
# with every stored tan >= 2^-40: how large can |y||Delta| be with a finite half-width, and what is the sum of four estimates then?
t = 2.0 ** -40
best = 0.0
for ex in np.arange(28.0, 38.0, 0.01):
    p = 10.0 ** ex
    b = [blk(math.sqrt(p), math.sqrt(p) / 16.0, t, math.sqrt(p), 16.0 * math.sqrt(p))] * 4
    lb, ub, e, hh = rand_half(0.3, 1e-5, b, f32(9.18), f32(1.0))
    if math.isfinite(hh):
        best = max(best, p)
print("   with stored tan = 2^-40 (the escape's floor): the half-width is finite only for ybar nd <= %.3g (2^104 = %.3g); four such estimates sum to at most %.3g against f32's %.3g" % (best, 2.0 ** 104, 4 * best, 3.4028e38))
