"""Referee's own exact rounding helpers (independent of ../fl32.py): IEEE-754 round-to-nearest-even of an exact rational
to binary32 / binary64, implemented with integers only. Every f32 operation of the transcriptions is an exact rational
operation followed by one call of f32()."""
from fractions import Fraction as Fr
import math

def rne_to(x, p, emin):
    """x: Fraction. Nearest value with p significant bits and quantum >= 2^emin, ties to even; returned as a float."""
    if x == 0:
        return 0.0
    a, d = abs(x.numerator), x.denominator
    e = a.bit_length() - d.bit_length()          # 2^(e-1) < a/d < 2^(e+1)
    if (a >> e if e >= 0 else a << -e) < d:       # a/d < 2^e
        e -= 1
    q = max(e - p + 1, emin)                      # quantum exponent
    # n = round_half_even(a / (d 2^q))
    if q >= 0:
        num, den = a, d << q
    else:
        num, den = a << -q, d
    n, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and n & 1):
        n += 1
    v = math.ldexp(n, q)
    return -v if x < 0 else v

def f32(x):
    x = x if isinstance(x, Fr) else Fr(x)
    v = rne_to(x, 24, -149)
    assert abs(v) < 3.5e38
    return v

def f64(x):
    return rne_to(x if isinstance(x, Fr) else Fr(x), 53, -1074)

def add32(a, b): return f32(Fr(a) + Fr(b))
def sub32(a, b): return f32(Fr(a) - Fr(b))
def mul32(a, b): return f32(Fr(a) * Fr(b))
def div32(a, b): return f32(Fr(a) / Fr(b))
def fma32(a, b, c): return f32(Fr(a) * Fr(b) + Fr(c))
def sqrt32(a):
    """Correctly rounded f32 square root of an f32 value a >= 0 (exact comparison of squares)."""
    if a == 0:
        return 0.0
    c = f32(math.sqrt(a))
    for _ in range(4):
        lo, hi = math.nextafter(c, 0.0), None
        # f32 neighbours of c
        ulp = Fr(math.ulp(c)) * (1 << 29)
        cm, cp = Fr(c) - ulp, Fr(c) + ulp
        if cm > 0 and (Fr(c) + cm) ** 2 / 4 > Fr(a):
            c = float(cm); continue
        if (Fr(c) + cp) ** 2 / 4 < Fr(a):
            c = float(cp); continue
        break
    return c
U = Fr(1, 1 << 24)
UB = Fr(1, 1 << 53)

if __name__ == "__main__":
    import numpy as np, random
    rng = random.Random(1)
    bad = 0
    for _ in range(200000):
        x = Fr(rng.getrandbits(80) - (1 << 79), 1 << rng.randrange(0, 120))
        if abs(x) < Fr(1, 1 << 120) or abs(x) > 1e38: continue
        if f64(x) != float(x): bad += 1
        # numpy: f64 -> f32 is one rounding when x is an f64
        y = float(x)
        if f32(Fr(y)) != float(np.float32(y)): bad += 1
    for _ in range(100000):
        a = float(np.float32(rng.uniform(0, 1) * 2.0 ** rng.randrange(-30, 30)))
        if sqrt32(a) != float(np.sqrt(np.float32(a))): bad += 1
        b = float(np.float32(rng.gauss(0, 1))); c = float(np.float32(rng.gauss(0, 1) * 2.0 ** rng.randrange(-30, 5)))
        if add32(b, c) != float(np.float32(b) + np.float32(c)): bad += 1
        if mul32(b, c) != float(np.float32(b) * np.float32(c)): bad += 1
    print("self-test against Python float() and numpy float32: mismatches", bad)
