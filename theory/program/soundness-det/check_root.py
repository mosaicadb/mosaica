#!/usr/bin/env python3
"""Item 5 (b): root_up / anc_of / cut_params2 (q.rs 275-284, 921-940) against exact rationals.
A transcription [model]: f64 operations are Python floats; beta = q.p and q.m are summed as dot64v does on AVX-512
(two accumulators of 8 lanes, fused multiply-adds, then a pairwise reduction) and, as a second order, sequentially.
Claims: rho >= |q - beta p|, s1 >= |q_m|, rp >= |(q - beta p)_m|, with m-hat = m/|m| exactly and beta the computed number."""
import math, sys
from fractions import Fraction as F
import numpy as np
U64 = 2.0 ** -53
def root_up(d, slack): return math.sqrt(max(d, 0.0) + slack) * (1.0 + 1e-12)
def dot_lanes(a, b):
    n = len(a); acc = [0.0] * 16; i = 0
    while i + 16 <= n:
        for k in range(16): acc[k] = math.fma(a[i + k], b[i + k], acc[k])
        i += 16
    v = [acc[k] + acc[8 + k] for k in range(8)]
    r = ((v[0] + v[4]) + (v[2] + v[6])) + ((v[1] + v[5]) + (v[3] + v[7]))
    while i < n: r += a[i] * b[i]; i += 1
    return r
def dot_seq(a, b):
    r = 0.0
    for x, y in zip(a, b): r += x * y
    return r
def exd(a, b): return sum(F(x) * F(y) for x, y in zip(a, b))
def f16(v): return np.asarray(v, dtype=np.float64).astype(np.float16).astype(np.float64)
def scale_unit(q):
    qn = math.sqrt(dot_seq(q, q)); k = round(math.log2(qn)); return [x * 2.0 ** -k for x in q]
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
tot = bad_rho = bad_s1 = bad_rp = old_rho = old_s1 = 0
use_rho = use_s1 = use_rp = 0.0
for n in (8, 32, 64, 256, 768):
    trials = 4000 if n <= 64 else (600 if n == 256 else 150)
    for t in range(trials):
        dot = dot_lanes if t % 2 == 0 else dot_seq
        # a centre m (int8 times a scale, as f32) and its direction; the anchor p is a centre's direction (f64) or a
        # unit vector normalised in f64
        m = (rng.integers(-127, 128, n) * np.float64(rng.uniform(0.5, 1.5) / (127 * math.sqrt(n) * 0.58))).astype(np.float32).astype(np.float64)
        m2 = (rng.integers(-127, 128, n) * np.float64(1.0 / (127 * math.sqrt(n) * 0.58))).astype(np.float32).astype(np.float64)
        mn = math.sqrt(dot_seq(m, m)); mhat = [x / mn for x in m]
        kind = t % 6
        if kind in (0, 1, 2): pm_vec, pmn = m, mn            # the anchor is this cluster's direction
        else: pm_vec = m2; pmn = math.sqrt(dot_seq(m2, m2))
        p = [x / pmn for x in pm_vec]
        g = rng.standard_normal(n)
        if kind == 0: q = f16(m)                              # the query is the centre (rho and s1 near 0)
        elif kind == 1: q = f16(np.array(m) * rng.uniform(0.3, 40))
        elif kind == 2: q = f16(np.array(m) + 10.0 ** rng.uniform(-9, -2) * g)
        elif kind == 3: q = f16(np.array(p) + 10.0 ** rng.uniform(-9, -2) * g)
        elif kind == 4: q = f16(g / np.linalg.norm(g))
        else: q = f16(np.array(mhat) * 0.7 + np.array(p) * 0.7 + 1e-6 * g)
        q = scale_unit([float(x) for x in q])
        if not any(q): continue
        qn = math.sqrt(dot_seq(q, q))
        beta = dot(q, p)
        rho = root_up(qn * qn - beta * beta, (4 * n + 16) * U64 * qn * qn + 2e-12 * beta * beta)
        qm = dot(q, m); cm = qm / mn
        s1 = root_up(qn * qn - cm * cm, (4 * n + 16) * U64 * qn * qn)
        pm = dot(p, mhat); rm = cm - beta * pm
        rp = root_up(rho * rho - rm * rm, 2.0 * abs(rm) * (3 * n + 8) * U64 * qn + 6.0 * U64 * (rho * rho + rm * rm))
        # exact squares
        Q2, P2, M2 = exd(q, q), exd(p, p), exd(m, m)
        QP, QM, PM = exd(q, p), exd(q, m), exd(p, m)
        B = F(beta)
        ex_rho2 = Q2 - 2 * B * QP + B * B * P2                   # |q - beta p|^2
        ex_s12 = Q2 - QM * QM / M2                               # |q_m|^2
        qperp_m = (QM - B * PM)                                  # (q - beta p).m
        ex_rp2 = ex_rho2 - qperp_m * qperp_m / M2
        tot += 1
        bad_rho += F(rho) ** 2 < ex_rho2
        bad_s1 += F(s1) ** 2 < ex_s12
        bad_rp += F(rp) ** 2 < ex_rp2
        # the form at 8c0b316f9, for contrast
        old_rho += F(math.sqrt(max(qn * qn - beta * beta, 0.0)) * (1 + 1e-12) + 1e-12) ** 2 < ex_rho2
        old_s1 += F(math.sqrt(max(qn * qn - cm * cm, 0.0)) * (1 + 1e-12) + 1e-12) ** 2 < ex_s12
        # share of the slack that the rounding of the difference used
        sl = (4 * n + 16) * U64 * qn * qn
        use_rho = max(use_rho, float(ex_rho2 - F(qn * qn - beta * beta)) / (sl + 2e-12 * beta * beta))
        use_s1 = max(use_s1, float(ex_s12 - F(qn * qn - cm * cm)) / sl)
        slp = 2.0 * abs(rm) * (3 * n + 8) * U64 * qn + 6.0 * U64 * (rho * rho + rm * rm)
        if slp > 0: use_rp = max(use_rp, float(ex_rp2 - F(rho * rho - rm * rm)) / slp)
print(f"{tot} (query, anchor, centre) cases, n in 8..768")
print(f"rho below |q - beta p|: {bad_rho}; s1 below |q_m|: {bad_s1}; rp below |(q - beta p)_m|: {bad_rp}")
print(f"largest (exact square - computed difference) / slack: rho {use_rho:.4f}, s1 {use_s1:.4f}, rp {use_rp:.4f}")
print(f"for contrast, the form at 8c0b316f9 (root times 1 + 1e-12, plus 1e-12): rho short {old_rho}, s1 short {old_s1}")
