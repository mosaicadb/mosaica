"""Referee's own transcription of the randomised encoder's scalar path (crates/liminal/src/v2/mod.rs at HEAD):
RAND_TABLES (372-385), rand_encode (390-397), rand_value (399-401), rand_choose (409-445, with its persistent
`out` / `dc` buffers), roundup_abs (1662-1669), the tan/kappa lines (1829-1831, 1841-1848), and the same lines as
changed by open/CODE-REPAIR.md.  Written from the Rust source, not from the author's scripts.
Rust semantics kept: left-to-right f64 sums (no Python sum() on floats, which is compensated since 3.12);
f64::max / f64::min ignore a NaN operand; f64::clamp propagates NaN; `as usize` saturates and sends NaN to 0;
`v *= 1.0 + 2e-7` on an f32 is an f32 product with the f32 constant."""
import math
import numpy as np
from fractions import Fraction as Fr

INF = float('inf')
NAN = float('nan')
f32 = np.float32
LAMS = [2.0, 2.3, 2.6, 3.0, 3.5, 4.2]

VALUE = [[0.0] * 256 for _ in range(9)]
CODE = [[0] * 256 for _ in range(9)]
for _d in range(9):
    for _p in range(256):
        s = 0.0
        for _b in range(_d):
            s += 0.5 ** (_b + 1) if (_p >> _b) & 1 else -(0.5 ** (_b + 1))
        VALUE[_d][_p] = s
    for _cell in range(1 << _d):
        CODE[_d][_cell] = 0 if _d == 0 else (int('{:08b}'.format(_cell)[::-1], 2) >> (8 - _d))


def rmax(a, b):
    """f64::max: a NaN operand is ignored"""
    if a != a:
        return b
    if b != b:
        return a
    return a if a > b else b


def rln(x):
    if x != x:
        return NAN
    if x == 0.0:
        return -INF
    if x < 0:
        return NAN
    if x == INF:
        return INF
    return math.log(x)


def rsqrt(x):
    if x != x or x < 0:
        return NAN
    if x == INF:
        return INF
    return math.sqrt(x)


def rdiv(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        if a != a or a == 0.0:
            return NAN
        neg = (math.copysign(1.0, a) < 0) != (math.copysign(1.0, b) < 0)
        return -INF if neg else INF


def rlog2(x):
    if x != x or x < 0:
        return NAN
    if x == 0.0:
        return -INF
    if x == INF:
        return INF
    return math.log2(x)


def rand_encode(v, depth):
    if depth == 0:
        return 0
    half = float(1 << (depth - 1))
    t = v * half
    if t != t:
        return CODE[depth][0]                      # NaN.clamp = NaN, as usize = 0
    fl = t if math.isinf(t) else float(math.floor(t))
    c = fl + half
    c = min(max(c, 0.0), 2.0 * half - 1.0)
    return CODE[depth][int(c)]


def rand_value(p, depth):
    return VALUE[depth][p & ((1 << depth) - 1)]


class Chooser:
    """rand_choose with the caller's buffers: `out` (the block's slice of rp, kept from the previous row) and `dc`
    (shared by all blocks and rows).  repaired=True takes the first scale unconditionally (CODE-REPAIR.md)."""

    def __init__(self, m, nr):
        self.out = [0] * m
        self.dc = [(0.0, 0.0)] * nr
        self.taken = 0

    def choose(self, y, maxd, rises, repaired=False):
        m, nr = len(y), len(rises)
        yn2 = 0.0
        for v in y:
            yn2 += v * v
        rms = rmax(rsqrt(yn2 / m), 1e-300)
        best = INF
        self.taken = 0
        for li, lam in enumerate(LAMS):
            tmp = [rand_encode(rdiv(y[p], lam * rms), maxd[p]) for p in range(m)]
            dot = [0.0] * nr
            cn = [0.0] * nr
            for p in range(m):
                t, yp = tmp[p], y[p]
                for k in range(nr):
                    d = rises[k][p]
                    v = VALUE[d][t & ((1 << d) - 1)]
                    dot[k] += v * yp
                    cn[k] += v * v
            obj = 0.0
            for k in range(nr):
                obj += rln(rdiv(rmax(cn[k] * yn2 - dot[k] * dot[k], 1e-300), rmax(dot[k] * dot[k], 1e-300)))
            if (repaired and li == 0) or obj < best:
                best = obj
                self.out = tmp
                self.dc = [(dot[k], cn[k]) for k in range(nr)]
                self.taken += 1
        return self.out, self.dc


def roundup_abs(v, steps, floor_log):
    lv = rlog2(rmax(v, 2.0 ** floor_log))
    if lv == INF:
        return INF
    r = 2.0 ** (math.ceil(lv * steps) / steps)
    st = 2.0 ** (1.0 / steps)
    while r < v:
        r *= st
    return r


def store_tan(tneed, ttab):
    """the value the query will read: the first table value >= tneed, else the escape (mod.rs:1841-1848)"""
    for t in ttab:
        if float(t) >= tneed:
            return f32(t), 'table'
    with np.errstate(over='ignore'):
        v = f32(roundup_abs(tneed, 20.0, -40.0))
        c = f32(1.0) + f32(2e-7)
        while float(v) < tneed:
            v = f32(v * c)
    return v, 'escape'


def norm(y):
    s = 0.0
    for v in y:
        s += v * v
    return rsqrt(s)


def head_scalars(dot, cn, yn):
    """mod.rs:1829-1831, 1841: (tanf, tneed, kappa, computed cosine before the clamp)"""
    cosr = rdiv(dot, rsqrt(cn) * yn + 1e-300)
    cosf = cosr if cosr != cosr else min(max(cosr, 1e-9), 1.0)
    num = rmax(1.0 - cosf * cosf, 0.0)
    tanf = rdiv(rsqrt(num), cosf)
    kappa = rdiv(yn * yn, rmax(dot, 1e-300))
    return tanf, tanf * (1.0 + 1e-7), kappa, cosr


def repaired_scalars(y, code, depths, dot, cn, yn, fused=True, absterm=True):
    """the changed lines of CODE-REPAIR.md: (class, kappa, tanf, tneed)"""
    zero = all(v == 0.0 for v in y)
    cosr = rdiv(dot, rsqrt(cn) * yn + 1e-300)
    regular = (not zero) and cosr >= 1e-9 and yn >= 1e-30 and yn <= 1e25
    kappa = yn * yn / dot if regular else 0.0
    if regular:
        s = 0.0
        for p in range(len(y)):
            o = rand_value(code[p], depths[p])
            d = math.fma(kappa, o, -y[p]) if fused else (kappa * o - y[p])
            s += d * d
        tanf = math.sqrt(s) / yn
    elif zero:
        tanf = 0.0
    else:
        tanf = INF
    tneed = tanf * (1.0 + 1e-7) + (1e-100 if absterm else 0.0)
    return ('regular' if regular else 'zero' if zero else 'degenerate'), kappa, tanf, tneed


def exact(y, code, depths):
    """exact <o,y>, |o|^2, |y|^2 and tan^2 (None when <o,y> <= 0: no kappa exists)"""
    yx = [Fr(v) for v in y]
    ox = [Fr(rand_value(code[p], depths[p])) for p in range(len(y))]
    dot = sum(a * b for a, b in zip(ox, yx))
    cn = sum(a * a for a in ox)
    yn2 = sum(a * a for a in yx)
    tan2 = (cn * yn2 - dot * dot) / (dot * dot) if dot > 0 else None
    return dot, cn, yn2, tan2


def below(stored, tan2):
    """is the stored value (a float, possibly inf) below the true tan?  tan2 None: only +inf is not below"""
    s = float(stored)
    if s == INF:
        return False
    if s != s:
        return True
    if tan2 is None:
        return True
    return Fr(s) ** 2 < tan2
