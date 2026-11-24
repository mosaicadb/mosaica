"""Exact emulation helpers for the f32 arithmetic of crates/liminal/src/v2/{q.rs,kern.rs} (HEAD 91f0520).
numpy float32 operations are IEEE round-to-nearest-even; fma32 is a correctly rounded fused multiply-add
(exact product in f64, TwoSum, round-to-odd, one rounding to f32)."""
import numpy as np
from fractions import Fraction as Fr
f32 = np.float32
f64 = np.float64
U = 2.0 ** -24          # q.rs:12, kern.rs:10
ONE6 = f32(1.0) + f32(1e-6)   # `_mm512_set1_ps(1.0 + 1e-6)`: f32 arithmetic, = 1 + 2^-20
U16 = f32(16.0 * U)     # (16.0 * U) as f32 = 2^-20


def rodd_add(p, c):
    """round-to-odd of the exact sum of two f64 arrays"""
    p = np.asarray(p, dtype=f64)
    c = np.asarray(c, dtype=f64)
    s = p + c
    bb = s - p
    err = (p - (s - bb)) + (c - bb)
    shp = np.shape(s)
    s = np.ascontiguousarray(s).reshape(-1)
    err = np.asarray(err).reshape(-1)
    odd = (s.view(np.int64) & 1) == 1
    adj = (err != 0) & ~odd
    return np.where(adj & (err > 0), np.nextafter(s, np.inf), np.where(adj & (err < 0), np.nextafter(s, -np.inf), s)).reshape(shp)


def fma32(a, b, c):
    """fl32(a*b + c), one rounding"""
    a = np.asarray(a, dtype=f32).astype(f64)
    b = np.asarray(b, dtype=f32).astype(f64)
    c = np.asarray(c, dtype=f32).astype(f64)
    return rodd_add(a * b, c).astype(f32)


def rn32(fr):
    """Fraction -> nearest f32 (ties to even), exact; reference for the self-test"""
    if fr == 0:
        return f32(0)
    sgn = -1 if fr < 0 else 1
    a = abs(fr)
    e = a.numerator.bit_length() - a.denominator.bit_length()
    if Fr(2) ** e > a:
        e -= 1
    e = max(e - 23, -149)
    m = a / Fr(2) ** e
    fl = m.numerator // m.denominator
    rem = m - fl
    if rem > Fr(1, 2) or (rem == Fr(1, 2) and fl % 2 == 1):
        fl += 1
    return f32(sgn * float(Fr(fl) * Fr(2) ** e))


def F(x):
    return Fr(float(x))


def selftest(n=200000, seed=1):
    rng = np.random.default_rng(seed)
    a = (rng.standard_normal(n) * 10.0 ** rng.uniform(-6, 6, n)).astype(f32)
    b = (rng.standard_normal(n) * 10.0 ** rng.uniform(-6, 6, n)).astype(f32)
    c = (-(a.astype(f64) * b.astype(f64)) * (1 + rng.standard_normal(n) * 10.0 ** rng.uniform(-9, 0, n))).astype(f32)
    # ties: make a*b + c land exactly half way between two f32 in a share of the cases
    r = fma32(a, b, c)
    bad = 0
    for i in range(0, n, 37):
        if rn32(F(a[i]) * F(b[i]) + F(c[i])) != r[i]:
            bad += 1
    # constructed ties and near-ties
    k = 20000
    x = (1 + rng.integers(0, 2 ** 23, k) * 2.0 ** -23).astype(f32)
    t = np.zeros(k, f32)
    half = f32(2.0 ** -24)
    y = fma32(x, f32(1.0), half)            # x + half ulp: a tie
    tiny = f32(2.0 ** -60)
    y2 = fma32(half, f32(1.0) + tiny, x)   # x + half ulp exactly again
    y3 = fma32(f32(2.0 ** -12), f32(2.0 ** -12) + f32(2.0 ** -35), x)  # just above the tie
    for i in range(0, k, 7):
        if rn32(F(x[i]) + F(half)) != y[i] or rn32(F(half) * F(f32(1.0) + tiny) + F(x[i])) != y2[i]:
            bad += 1
        if rn32(F(f32(2.0 ** -12)) * F(f32(2.0 ** -12) + f32(2.0 ** -35)) + F(x[i])) != y3[i]:
            bad += 1
    return n // 37 + 1 + 2 * (k // 7 + 1), bad


if __name__ == "__main__":
    assert float(ONE6) == 1 + 2.0 ** -20 and float(U16) == 2.0 ** -20
    print("ONE6 - 1 =", float(ONE6) - 1, "= 16 U:", float(ONE6) - 1 == 16 * U)
    print("fma32 self-test (checked, mismatches):", selftest())
