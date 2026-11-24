"""Helpers for the soundness-det checks: IEEE float32 operations with one rounding each, in numpy and exact rationals.
u = 2^-24 is the unit roundoff of f32 (the code's U), ub = 2^-53 that of f64."""
import math
import numpy as np
from fractions import Fraction as F
u = 2.0 ** -24
ub = 2.0 ** -53
f32 = np.float32

def r32(x):
    """The correctly rounded f32 of a rational (or float) x, as a Python float (round to odd in f64, then to f32)."""
    fr = x if isinstance(x, F) else F(x)
    f = float(fr)
    if F(f) != fr:
        m, _ = math.frexp(f)
        if int(m * 2 ** 53) % 2 == 0:
            f = math.nextafter(f, math.inf if fr > F(f) else -math.inf)
    return float(f32(f))

def fma32(a, b, c):
    """fl32(a b + c) with a single rounding, for float32 arrays (a b is exact in f64; the sum is rounded to odd)."""
    p = np.asarray(a, np.float64) * np.asarray(b, np.float64)
    c = np.asarray(c, np.float64) + np.zeros_like(p)
    shape = np.shape(p)
    p = np.atleast_1d(p); c = np.atleast_1d(c)
    s = p + c
    bb = s - p
    e = (p - (s - bb)) + (c - bb)
    s = np.ascontiguousarray(s)
    even = (s.view(np.int64) & 1) == 0
    fix = (e != 0) & even
    s = np.where(fix, np.nextafter(s, np.where(e > 0, np.inf, -np.inf)), s)
    return s.astype(np.float32).reshape(shape)

def near_pow2(rng, size, spread=2.0 ** -10, emin=-6, emax=6):
    """float64 values whose mantissa lies just above 1 (where one rounding loses nearly u), random sign and exponent."""
    return (1.0 + rng.uniform(0, spread, size)) * 2.0 ** rng.integers(emin, emax + 1, size) * rng.choice([-1.0, 1.0], size)
