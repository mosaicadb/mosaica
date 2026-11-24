#!/usr/bin/env python3
"""Item 3: full_err_qn (q.rs 1057-1059) against the f32 product dot_f16 (kernel.rs 80-103 AVX-512, 143-166 AVX2),
a numpy float32 transcription [model] of both summation orders, against the exact product in integers.
AVX-512: two accumulators of 16 lanes over 32 dimensions a step (fused), one more 16 into the first, their sum, a
reduction of 16 lanes taken as a pairwise tree of depth 4 (the compiler's lowering of _mm512_reduce_add_ps, not read
from a binary), then the last n mod 16 dimensions one at a time (a rounded product, then a rounded sum).
AVX2: four accumulators of 8 lanes, (s0 + s2) + (s1 + s3), hsum_ps (depth 3), the same tail.
dot_f16_x4 (kernel.rs 108-128 AVX-512, 172-193 AVX2), which decide_full_from, decide_full_packed (q.rs 2893-2952)
and topk_f16 (query.rs 134-165) use with the same bound: one accumulator of 16 lanes per row over all floor(n/16)
steps and the reduction (AVX-512), or two of 8 lanes, their sum and hsum_ps (AVX2); the same tail.
Proved: |s - q.x| <= ((1 + u)^h - 1) sum |q_i x_i|, h = ceil(floor(n/16) / 2) + 5 + n mod 16 for dot_f16 and
h4 = floor(n/16) + 4 + n mod 16 for dot_f16_x4.
Coded:  e = (floor(n/16) + 6 + n mod 16) u |q| sqrt(x2) 1.01 + 1e-12, with x2 >= |x|^2 (here x2 = |x|^2, the least)."""
import math, sys
import numpy as np
from fl32 import u, f32, fma32
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
def tree(v):                      # pairwise halves: 16 -> 8 -> 4 -> 2 -> 1 (or 8 -> 4 -> 2 -> 1)
    while len(v) > 1:
        h = len(v) // 2; v = v[:h] + v[h:]
    return v[0]
def hsum8(v):                     # kernel.rs hsum_ps
    x = v[:4] + v[4:]; x = x[:2] + x[2:]; return x[0] + x[1]
def dot512(q, x):
    n = len(q); s0 = np.zeros(16, f32); s1 = np.zeros(16, f32); i = 0
    while i + 32 <= n:
        s0 = fma32(x[i:i + 16], q[i:i + 16], s0); s1 = fma32(x[i + 16:i + 32], q[i + 16:i + 32], s1); i += 32
    while i + 16 <= n:
        s0 = fma32(x[i:i + 16], q[i:i + 16], s0); i += 16
    r = tree(s0 + s1)
    while i < n: r = r + x[i] * q[i]; i += 1
    return float(r)
def dot256(q, x):
    n = len(q); s = [np.zeros(8, f32) for _ in range(4)]; i = 0
    while i + 32 <= n:
        for k in range(4): s[k] = fma32(x[i + 8 * k:i + 8 * k + 8], q[i + 8 * k:i + 8 * k + 8], s[k])
        i += 32
    while i + 16 <= n:
        for k in range(2): s[k] = fma32(x[i + 8 * k:i + 8 * k + 8], q[i + 8 * k:i + 8 * k + 8], s[k])
        i += 16
    r = hsum8((s[0] + s[2]) + (s[1] + s[3]))
    while i < n: r = r + x[i] * q[i]; i += 1
    return float(r)
def dot512x4(q, x):
    n = len(q); s0 = np.zeros(16, f32); i = 0
    while i + 16 <= n:
        s0 = fma32(x[i:i + 16], q[i:i + 16], s0); i += 16
    r = tree(s0)
    while i < n: r = r + x[i] * q[i]; i += 1
    return float(r)
def dot256x4(q, x):
    n = len(q); s = [np.zeros(8, f32), np.zeros(8, f32)]; i = 0
    while i + 16 <= n:
        for k in range(2): s[k] = fma32(x[i + 8 * k:i + 8 * k + 8], q[i + 8 * k:i + 8 * k + 8], s[k])
        i += 16
    r = hsum8(s[0] + s[1])
    while i < n: r = r + x[i] * q[i]; i += 1
    return float(r)
def fixed(v):                     # an f16 value (as f32) times 2^40, an exact integer
    return [int(round(float(t) * 2.0 ** 40)) for t in v]
def f16(v): return np.asarray(v, np.float64).astype(np.float16).astype(f32)
def gen(n, kind):
    if kind == 0:                 # unit row, unit query
        x = rng.standard_normal(n); q = rng.standard_normal(n)
        return f16(x / np.linalg.norm(x)), f16(q / np.linalg.norm(q))
    if kind == 1:                 # query close to the row: every product positive
        x = rng.standard_normal(n); x /= np.linalg.norm(x)
        return f16(x), f16(x + 0.05 * rng.standard_normal(n) / math.sqrt(n))
    if kind == 2:                 # each lane starts at 1 and then adds products of half an ulp: every addition is a tie
        lead = 32 if rng.random() < 0.5 else 16      # 32 lanes (dot_f16) or 16 (dot_f16_x4) start at 1
        x = np.full(n, 2.0 ** -12); x[:min(lead, n)] = 1.0
        if rng.random() < 0.3: x[lead:] *= rng.choice([1.0, 1.0 + 2.0 ** -10], max(n - lead, 0))
        return f16(x), f16(x)
    if kind == 3:                 # a few large coordinates
        x = rng.standard_normal(n) * 10.0 ** rng.uniform(-3, 0, n)
        return f16(x / np.linalg.norm(x)), f16(np.abs(x) / np.linalg.norm(x))
    x = rng.standard_normal(n); q = rng.standard_normal(n)     # rows of norm up to 1.0003, queries of norm 2^-1/2..2^1/2
    return f16(x / np.linalg.norm(x) * rng.uniform(1.0, 1.0003)), f16(q / np.linalg.norm(q) * 2.0 ** rng.uniform(-0.5, 0.5))
tot = [0, 0]; bad_proved = [0, 0]; bad_coded = [0, 0]
print("  n      cases a kernel   dot_f16: error/coded, error/proved(h)   dot_f16_x4: error/coded, error/proved(h4)   (both builds of each)")
for n in (16, 31, 32, 33, 47, 48, 63, 64, 100, 255, 256, 768, 783, 1024, 2048, 4096):
    cases = 400 if n <= 256 else (120 if n <= 1024 else 30)
    wc = [0.0, 0.0]; wp = [0.0, 0.0]
    for t in range(cases):
        x, q = gen(n, t % 5 if t % 3 else 2)
        X, Q = fixed(x), fixed(q)
        exact = sum(a * b for a, b in zip(X, Q))            # times 2^-80
        sabs = sum(abs(a * b) for a, b in zip(X, Q)) * 2.0 ** -80
        qn = math.sqrt(sum(float(v) ** 2 for v in q)); x2 = sum(float(v) ** 2 for v in x)
        h = math.ceil((n // 16) / 2) + 5 + n % 16
        h4 = n // 16 + 4 + n % 16
        proved = [((1 + u) ** h - 1) * sabs, ((1 + u) ** h4 - 1) * sabs]
        coded = (n // 16 + 6 + n % 16) * u * qn * math.sqrt(x2) * 1.01 + 1e-12
        for dot, f in ((dot512, 0), (dot256, 0), (dot512x4, 1), (dot256x4, 1)):
            s = dot(q, x)
            err = abs(int(round(s * 2.0 ** 80)) - exact) * 2.0 ** -80 if abs(s) < 2.0 ** -20 else abs(float(s) - exact * 2.0 ** -80)
            # (f32 sums of multiples of 2^-80 below 2^-20 are multiples of 2^-80; otherwise f64 holds the difference to 2^-53)
            tot[f] += 1; bad_proved[f] += err > proved[f] * (1 + 1e-9) + 1e-18; bad_coded[f] += err > coded
            wc[f] = max(wc[f], err / coded); wp[f] = max(wp[f], err / proved[f] if proved[f] > 0 else 0.0)
    print(f"  {n:5d} {2 * cases:6d}           {wc[0]:.4f}, {wp[0]:.4f}                          {wc[1]:.4f}, {wp[1]:.4f}")
for f, name in ((0, "dot_f16"), (1, "dot_f16_x4")):
    print(f"{name}: {tot[f]} (row, query, build) cases; error above the proved bound: {bad_proved[f]}; above the coded bound: {bad_coded[f]}")
