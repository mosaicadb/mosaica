"""Referee's check of Lemma C1 (`full_err_qn`, q.rs 1057-1059; `exact_ge2`, q.rs 1067-1081), own transcription of
`dot_f16` (kernel.rs 80-103 AVX-512, 143-166 AVX2), exact rationals, not ../fl32.py.
Orders modelled:
  'avx512'      two 16-lane fused chains over 32 dims a step, one more 16 into the first, s0 + s1, a reduction of the 16
                lanes by halves (8 + 8, 4 + 4, 2 + 2, 1 + 1: depth 4), then the last n mod 16 dims as r = fl(r + fl(x q))
  'avx512-seq'  the same with the 16 lanes reduced one after another (depth 15): NOT what the lemma assumes; it shows
                what the coded bound still covers if the intrinsic were lowered that way
  'avx2'        four 8-lane chains, (s0 + s2) + (s1 + s3), hsum (depth 3), the same tail
Checked: |s - q.x| <= e_coded = fl64((n/16 + 6 + n%16) u qn sqrt(x2) 1.01 + 1e-12), and <= the lemma's
((1+u)^h - 1) sum|q_i x_i| with h = ceil(N/2) + 5 + n%16; and the two decisions of exact_ge2 at thresholds placed on
the exact score, one f64 ulp either side of s -+ e.
Added by the referee: `dot_f16_x4` (kernel.rs 108-128, 172-193), which `decide_full_from` and `decide_full_packed`
(q.rs 2893-2952) use with the same bound: 'x4-avx512' one 16-lane chain over all N chunks, 'x4-avx2' two 8-lane chains.
Its count is h4 = N + 4 + n%16 against the coded N + 6 + n%16."""
import sys, math, random
from fractions import Fraction as Fr
import numpy as np
from rnd import f32, fma32, add32, mul32

rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
U = 2.0 ** -24

def chain(q, x, idx, acc):
    for i in idx:
        acc = [fma32(x[i + k], q[i + k], acc[k]) for k in range(len(acc))]
    return acc

def tail(r, q, x, i):
    for j in range(i, len(q)):
        r = add32(r, mul32(x[j], q[j]))
    return r

def dot_avx512(q, x, seq=False):
    n = len(q); s0 = [0.0] * 16; s1 = [0.0] * 16; i = 0
    while i + 32 <= n:
        s0 = chain(q, x, [i], s0); s1 = chain(q, x, [i + 16], s1); i += 32
    while i + 16 <= n:
        s0 = chain(q, x, [i], s0); i += 16
    v = [add32(a, b) for a, b in zip(s0, s1)]
    if seq:
        r = v[0]
        for k in range(1, 16): r = add32(r, v[k])
    else:
        w = 16
        while w > 1:
            w //= 2
            v = [add32(v[k], v[k + w]) for k in range(w)]
        r = v[0]
    return tail(r, q, x, i)

def dot_avx2(q, x):
    n = len(q); s = [[0.0] * 8 for _ in range(4)]; i = 0
    while i + 32 <= n:
        for k in range(4): s[k] = chain(q, x, [i + 8 * k], s[k])
        i += 32
    while i + 16 <= n:
        for k in range(2): s[k] = chain(q, x, [i + 8 * k], s[k])
        i += 16
    v = [add32(add32(s[0][k], s[2][k]), add32(s[1][k], s[3][k])) for k in range(8)]
    v = [add32(v[k], v[k + 4]) for k in range(4)]          # hsum_ps: lanes k and k+4
    v = [add32(v[0], v[2]), add32(v[1], v[3])]             # movehl
    r = add32(v[0], v[1])
    return tail(r, q, x, i)

def dot_x4_avx512(q, x):
    """dot_f16_x4 (kernel.rs 108-128), one row: ONE 16-lane fused chain over all N chunks, reduction by halves, tail."""
    n = len(q); v = [0.0] * 16; i = 0
    while i + 16 <= n:
        v = chain(q, x, [i], v); i += 16
    w = 16
    while w > 1:
        w //= 2
        v = [add32(v[k], v[k + w]) for k in range(w)]
    return tail(v[0], q, x, i)

def dot_x4_avx2(q, x):
    """dot_f16_x4 (kernel.rs 172-193), one row: two 8-lane chains, each over all N chunks, s0 + s1, hsum, tail."""
    n = len(q); s0 = [0.0] * 8; s1 = [0.0] * 8; i = 0
    while i + 16 <= n:
        s0 = chain(q, x, [i], s0); s1 = chain(q, x, [i + 8], s1); i += 16
    v = [add32(a, b) for a, b in zip(s0, s1)]
    v = [add32(v[k], v[k + 4]) for k in range(4)]
    v = [add32(v[0], v[2]), add32(v[1], v[3])]
    return tail(add32(v[0], v[1]), q, x, i)

def tie_x4(n):
    """The tie pattern for the single chain: lane k starts at 2^-4 (x = q = 2^-2) and adds 2^-28 at every later chunk.
    The row and the query have norm 1 up to the tail."""
    x = [0.0] * n
    for c in range(n // 16):
        for k in range(16): x[16 * c + k] = 2.0 ** -2 if c == 0 else 2.0 ** -14
    for j in range(16 * (n // 16), n): x[j] = 2.0 ** -14
    return x, list(x)

def f16(v): return [float(t) for t in np.asarray(v, np.float64).astype(np.float16)]

def tie_pattern(n, lanes_active):
    """Each active lane starts at a product 2^-4 and then adds products of exactly half an ulp of it (2^-28): every
    addition is a tie and rounds to even (down). q = x, so sum |q_i x_i| = |q| |x| (Cauchy-Schwarz is an equality)."""
    x = [0.0] * n
    N = n // 16
    for c in range(N):
        for k in range(16):
            lane = (c % 2) * 16 + k if c < N - (N % 2) else k           # chunk c feeds s0 or s1; the odd last one feeds s0
            if lane in lanes_active:
                first = c < 2 and not (c == 1 and N % 2 == 1 and N == 1)
                x[16 * c + k] = 2.0 ** -2 if c < 2 else 2.0 ** -14
    # the tail: products of half an ulp of the running sum's ulp cannot be met with f16 values in general; small values
    for j in range(16 * N, n): x[j] = 2.0 ** -14
    return x, list(x)

def run_case(q, x, kinds, res):
    n = len(q)
    exact = sum(Fr(a) * Fr(b) for a, b in zip(q, x))
    sabs = sum(abs(Fr(a) * Fr(b)) for a, b in zip(q, x))
    qn = math.sqrt(sum(a * a for a in q))
    nx = 0.0
    for a in x: nx += a * a
    x2 = 1.0 + max(nx - 1.0, 0.0) * (1.0 + 1e-9) + 1e-12
    e = (n // 16 + 6 + n % 16) * U * qn * math.sqrt(x2) * 1.01 + 1e-12
    N = n // 16; h = -(-N // 2) + 5 + n % 16
    proved = ((1 + Fr(U)) ** h - 1) * sabs
    for kind in kinds:
        s = {"avx512": dot_avx512, "avx512-seq": lambda q, x: dot_avx512(q, x, True), "avx2": dot_avx2, "x4-avx512": dot_x4_avx512, "x4-avx2": dot_x4_avx2}[kind](q, x)
        err = abs(Fr(s) - exact)
        if kind.startswith("x4"):
            h4 = N + 4 + n % 16
            proved = ((1 + Fr(U)) ** h4 - 1) * sabs
        r = res.setdefault((n, kind), [0, 0.0, 0.0, 0, 0, 0])
        r[0] += 1
        r[1] = max(r[1], float(err / Fr(e))); r[3] += err > Fr(e)
        if proved > 0:
            r[2] = max(r[2], float(err / proved)); r[4] += err > proved
        # decisions: thresholds at the exact score and next to s -+ e
        for t in (float(exact), math.nextafter(float(exact), 9.0), math.nextafter(float(exact), -9.0), s - e, math.nextafter(s - e, -9.0), s + e, math.nextafter(s + e, 9.0)):
            if s >= t + e and not exact >= Fr(t): r[5] += 1
            if s < t - e and not exact < Fr(t): r[5] += 1

res = {}
NS = [16, 31, 32, 33, 47, 48, 63, 64, 100, 255, 256, 320, 768, 783, 1024, 2048, 4096]
for n in NS:
    reps = 30 if n <= 256 else 6 if n <= 1024 else 2
    kinds = ["avx512", "avx512-seq", "avx2", "x4-avx512", "x4-avx2"]
    for rep in range(reps):
        # unit row and query; a query next to the row (all products positive); a few large coordinates; norms off 1
        x = rng.standard_normal(n); x /= np.linalg.norm(x)
        q = rng.standard_normal(n); q /= np.linalg.norm(q)
        run_case(f16(q), f16(x), kinds, res)
        run_case(f16(x * rng.choice([0.71, 1.0, 1.41])), f16(x * (1 + rng.choice([0, 3e-4]))), kinds, res)
        run_case(f16(np.abs(x)), f16(np.abs(x) + 1e-3 * np.abs(rng.standard_normal(n))), kinds, res)
        y = rng.standard_normal(n) * (rng.random(n) < 4.0 / n) + 1e-3 * rng.standard_normal(n); y /= np.linalg.norm(y)
        run_case(f16(y), f16(y), kinds, res)
    # tie patterns: all 32 lanes, the 16 lanes of the first chain, one lane
    for act in (set(range(32)), set(range(16)), {0}):
        x, q = tie_pattern(n, act)
        run_case(q, x, kinds, res)
        # the same scaled to row norm near 1 by a power of two, the query by another (still exact ties)
        nrm = math.sqrt(sum(a * a for a in x))
        sc = 2.0 ** round(-math.log2(nrm)) if nrm > 0 else 1.0
        run_case([a * sc for a in q], [a * sc for a in x], kinds, res)
    x, q = tie_x4(n)
    run_case(q, x, kinds, res)
print("    n  order        cases  largest err/e_coded  above  largest err/proved(h)  above  wrong decisions")
tot = [0, 0, 0, 0]
for n in NS:
    for kind in ("avx512", "avx2", "avx512-seq", "x4-avx512", "x4-avx2"):
        r = res[(n, kind)]
        print(f"{n:5d}  {kind:11s} {r[0]:6d}  {r[1]:.4f}               {r[3]:3d}    {r[2]:.4f}                 {r[4]:3d}    {r[5]:3d}")
        if kind in ("avx512", "avx2"):
            tot[0] += r[0]; tot[1] += r[3]; tot[2] += r[4]; tot[3] += r[5]
print(f"orders the lemma covers (avx512 by halves, avx2): {tot[0]} cases; above e_coded {tot[1]}; above the proved bound {tot[2]}; wrong decisions {tot[3]}")
x4 = [sum(res[(n, k)][j] for n in NS for k in ("x4-avx512", "x4-avx2")) for j in (0, 3, 4, 5)]
print(f"dot_f16_x4 (the kernel of decide_full_from and decide_full_packed, q.rs 2893-2952; NOT covered by Lemma C1 as stated; proved(h) here is h4 = N + 4 + n%16): {x4[0]} cases; above e_coded {x4[1]}; above the h4 bound {x4[2]}; wrong decisions {x4[3]}; largest err/e_coded {max(res[(n, k)][1] for n in NS for k in ('x4-avx512', 'x4-avx2')):.4f}")
seqbad = sum(res[(n, 'avx512-seq')][3] for n in NS); seqp = [n for n in NS if res[(n, 'avx512-seq')][4]]
print(f"sequential reduction (depth 15, outside the lemma's assumption): above e_coded {seqbad}; above the h-bound at n in {seqp}")
print("count check: coded count - (ceil(N/2) + 16 + n%16) = floor(N/2) - 10 >= 0 iff n >= 320: for n >= 320 the coded bound follows for ANY lowering of the 16-lane reduction")
