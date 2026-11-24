"""T4: nd[j] >= |Delta_j| (cluster_q2w, q.rs:761-784).

Delta_j is the query's weight on block j in real arithmetic: Delta_j[p] = (qv_c - al mv_c) dt_c, c = ridx[p], with qv
and mv the f64 values the code holds, dt the f32 weights and al the f32 centre correction.  The code computes
  a2 = sum (qv dt)^2 in f64 (q.rs:507), b2 = sum (mv dt)^2 in f64 (mod.rs:1909),
  ab = dot32(mv32, qdt2[j]) with qdt2 = fl32(qv dt^2), mv32 = fl32(mv)  (q.rs:510, 769; dot32 q.rs:730-753, AVX-512),
  v = a2 - 2 a ab + a^2 b2 + 2 |a| e sqrt(a2 b2),  e = max(n / 64 + 8, 70) u,
  nd = fl32(sqrt(max(v, 0) + 1e-12 a2) (1 + 1e-7)).
The check is exact: F(nd)^2 >= sum_p Delta_j[p]^2 in rationals.  al is the code's alr = fl32(sum_j ab_j / btot) or an
arbitrary f32 (the claim does not depend on which).
Usage: python3 t4_nd.py <configs> <seed>
"""
import sys
import math
import numpy as np
from fractions import Fraction as Fr
from flib import f32, f64, U, fma32, F


def dot32(a, b):
    n = len(a)
    acc = [np.zeros(16, f32) for _ in range(4)]
    i = 0
    while i + 64 <= n:
        for k in range(4):
            acc[k] = fma32(a[i + 16 * k:i + 16 * k + 16], b[i + 16 * k:i + 16 * k + 16], acc[k])
        i += 64
    while i + 16 <= n:
        acc[0] = fma32(a[i:i + 16], b[i:i + 16], acc[0])
        i += 16
    a4 = ((acc[0] + acc[1]).astype(f32) + (acc[2] + acc[3]).astype(f32)).astype(f32)
    r = float(np.sum(a4[:8].astype(f64) + a4[8:].astype(f64)))
    while i < n:
        r += float(a[i]) * float(b[i])
        i += 1
    return r


def run_config(rng):
    n = int(rng.choice([128, 256, 768, 1000]))
    cuts = sorted(set([0, n] + [int(n * f) // 8 * 8 for f in (1 / 8, 7 / 24, 5 / 8)]))
    J = len(cuts) - 1
    ridx = rng.permutation(n)
    dt = (10.0 ** rng.uniform(-1.5, 1.5, n)).astype(f32)
    regime = rng.choice(['generic', 'near', 'near', 'uneven'])
    mv = rng.standard_normal(n) * 10.0 ** rng.uniform(-3, 0)
    if regime == 'uneven':
        mv *= 10.0 ** rng.uniform(-4, 4, n)
    al0 = rng.choice([-1, 1]) * 10.0 ** rng.uniform(-2, 1)
    if regime == 'near':
        qv = al0 * mv * (1 + 10.0 ** rng.uniform(-9, -1) * rng.standard_normal(n))
    else:
        qv = rng.standard_normal(n) * 10.0 ** rng.uniform(-3, 0)
        if regime == 'uneven':
            qv *= 10.0 ** rng.uniform(-4, 4, n)
    dtd = dt.astype(f64)
    mv32 = mv.astype(f32)
    a2, b2, ab = [], [], []
    for j in range(J):
        s = 0.0
        t = 0.0
        qd = np.zeros(n, f32)
        for pp in range(cuts[j], cuts[j + 1]):
            c = ridx[pp]
            x = qv[c] * dtd[c]
            s += x * x
            y = mv[c] * dtd[c]
            t += y * y
            qd[c] = f32(qv[c] * (dtd[c] * dtd[c]))
        a2.append(s)
        b2.append(t)
        ab.append(dot32(mv32, qd))
    btot = sum(b2)
    out = []
    for which in ('alr', 'any'):
        alr = f32(sum(ab) / btot) if which == 'alr' else f32(al0 * (1 + rng.standard_normal() * 10.0 ** rng.uniform(-8, 0)))
        a = float(alr)
        e = max(float(n // 64 + 8), 70.0) * U
        for j in range(J):
            v = a2[j] - 2.0 * a * ab[j] + a * a * b2[j] + 2.0 * abs(a) * e * math.sqrt(a2[j] * b2[j])
            nd = f32(math.sqrt(max(v, 0.0) + 1e-12 * a2[j]) * (1.0 + 1e-7))
            tr = Fr(0)
            for pp in range(cuts[j], cuts[j + 1]):
                c = ridx[pp]
                tr += ((F(qv[c]) - F(alr) * F(mv[c])) * F(dt[c])) ** 2
            ok = F(nd) ** 2 >= tr
            ratio = float(nd) / math.sqrt(float(tr)) if tr > 0 else float('inf')
            out.append((str(regime), ok, ratio))
    return out


if __name__ == "__main__":
    ncfg = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    tot = {}
    for _ in range(ncfg):
        for (r, ok, ratio) in run_config(rng):
            a = tot.get(r, [0, 0, float('inf'), 0.0])
            a[0] += 1
            a[1] += (not ok)
            a[2] = min(a[2], ratio)
            a[3] = max(a[3], ratio if ratio < 1e300 else 0.0)
            tot[r] = a
    print("regime     blocks  violations  least nd/|Delta_j| - 1    largest nd/|Delta_j|")
    for r in sorted(tot):
        print(f"{r:8s} {tot[r][0]:7d} {tot[r][1]:8d}      {tot[r][2] - 1:.3e}             {tot[r][3]:.3e}")
