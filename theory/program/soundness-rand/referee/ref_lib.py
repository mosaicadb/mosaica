"""Referee's own transcription of the arithmetic of the randomised levels (crates/liminal at HEAD 7fd1f08, code under
crates/ identical to 91f0520).  Written from the Rust source, not from the track's flib.py / t*.py.

f32 values are held as Python floats that are exactly f32-representable.  Every f32 operation is done in exact
integer arithmetic and rounded once, to nearest even, by `rnd` (no numpy, no double rounding).  f64 operations of the
encoder are Python float operations (IEEE doubles) in the source's order.
"""
import math
from fractions import Fraction as Fr

U = Fr(1, 1 << 24)
INF = float('inf')


# ---------------- f32, exactly ----------------

def _split(x):
    """float -> (n, k) with x = n / 2^k exactly"""
    n, d = x.as_integer_ratio()
    return n, d.bit_length() - 1


def rnd(n, k):
    """nearest f32 (ties to even) of the integer n times 2^-k; subnormals and overflow as IEEE"""
    if n == 0:
        return 0.0
    sg = -1.0 if n < 0 else 1.0
    a = -n if n < 0 else n
    e = a.bit_length() - 1 - k            # floor(log2 |x|)
    q = e - 23
    if q < -149:
        q = -149
    sh = k + q                            # x = a 2^-k = m 2^q with m = a 2^-(k+q)
    if sh <= 0:
        m = a << (-sh)
    else:
        m = a >> sh
        rem = a & ((1 << sh) - 1)
        half = 1 << (sh - 1)
        if rem > half or (rem == half and (m & 1)):
            m += 1
    if m.bit_length() + q > 128:
        return sg * INF
    return sg * math.ldexp(float(m), q)


def r32(fr):
    """nearest f32 of a Fraction or float"""
    fr = Fr(fr)
    if fr == 0:
        return 0.0
    n, d = fr.numerator, fr.denominator
    if d & (d - 1) == 0:
        return rnd(n, d.bit_length() - 1)
    # general rational: scale so that the quotient has > 30 bits, keep a sticky bit
    sg = -1 if n < 0 else 1
    a = abs(n)
    sh = max(0, 40 + d.bit_length() - a.bit_length())
    # widen until 2^-sh is far below the subnormal step
    sh = max(sh, 200)
    qq, rr = divmod(a << sh, d)
    qq = (qq << 1) | (1 if rr else 0)     # sticky
    return rnd(sg * qq, sh + 1)


def add(a, b):
    (an, ak), (bn, bk) = _split(a), _split(b)
    k = max(ak, bk)
    return rnd((an << (k - ak)) + (bn << (k - bk)), k)


def sub(a, b):
    return add(a, -b)


def mul(a, b):
    (an, ak), (bn, bk) = _split(a), _split(b)
    return rnd(an * bn, ak + bk)


def fma(a, b, c):
    """fl32(a b + c), one rounding"""
    (an, ak), (bn, bk), (cn, ck) = _split(a), _split(b), _split(c)
    pk = ak + bk
    k = max(pk, ck)
    return rnd(((an * bn) << (k - pk)) + (cn << (k - ck)), k)


def div(a, b):
    return r32(Fr(a) / Fr(b))


def sqrt32(a):
    """correctly rounded f32 square root of a non-negative f32"""
    if a == 0.0:
        return 0.0
    n, k = _split(a)
    if k % 2:
        n, k = n << 1, k + 1
    sh = 80                                # root with > 60 extra bits; sticky from the remainder
    s = math.isqrt(n << (2 * sh))
    sticky = 1 if s * s != (n << (2 * sh)) else 0
    return rnd((s << 1) | sticky, k // 2 + sh + 1)


def f32c(x):
    """`as f32` of an f64"""
    return rnd(*_split(float(x)))


def next_up(x):
    """the next f32 above a finite f32"""
    import struct
    if x == 0.0:
        return math.ldexp(1.0, -149)
    b = struct.unpack('I', struct.pack('f', x))[0]
    return struct.unpack('f', struct.pack('I', b + 1 if x > 0 else b - 1))[0]


ONE6 = add(1.0, f32c(1e-6))                # `1.0 + 1e-6` in f32
U16 = f32c(16.0 * 2.0 ** -24)              # `(16.0 * U) as f32`
assert Fr(ONE6) == 1 + 16 * U and Fr(U16) == 16 * U


def selftest():
    """rnd and the operations against a slow independent definition: the nearest of the f32 neighbours found
    through struct, compared in exact rationals (ties to the even mantissa)"""
    import random
    import struct
    rng = random.Random(7)
    f = lambda v: struct.unpack('f', struct.pack('f', v))[0]
    bits = lambda v: struct.unpack('I', struct.pack('f', v))[0]
    frombits = lambda b: struct.unpack('f', struct.pack('I', b))[0]

    def nearest_slow(fr):
        x = f(float(fr))
        b = bits(x)
        cands = {x, 0.0, math.ldexp(1.0, -149), -math.ldexp(1.0, -149)}
        for bb in (b - 1, b + 1):
            if 0 <= bb < 0x7f800000 or 0x80000000 <= bb < 0xff800000:
                cands.add(frombits(bb))
        return min(cands, key=lambda c: (abs(Fr(c) - fr), bits(c) & 1))
    n = bad = 0
    for _ in range(40000):
        a = f(rng.gauss(0, 1) * 10 ** rng.uniform(-8, 8))
        b = f(rng.gauss(0, 1) * 10 ** rng.uniform(-8, 8))
        c = f(-a * b * (1 + rng.gauss(0, 1) * 10 ** rng.uniform(-9, 0)))
        for got, ex in ((fma(a, b, c), Fr(a) * Fr(b) + Fr(c)), (add(a, b), Fr(a) + Fr(b)), (mul(a, b), Fr(a) * Fr(b)), (div(a, b), Fr(a) / Fr(b))):
            n += 1
            bad += got != nearest_slow(ex)
        x = abs(a)
        s = sqrt32(x)
        dn, up = frombits(bits(s) - 1), frombits(bits(s) + 1)
        n += 1
        bad += not (((Fr(s) + Fr(dn)) / 2) ** 2 <= Fr(x) <= ((Fr(s) + Fr(up)) / 2) ** 2)
    for _ in range(20000):                 # exact ties
        m = rng.randrange(1 << 23, 1 << 24)
        x = math.ldexp(float(m), rng.randrange(-60, 40))
        ulp = Fr(x) / m
        n += 2
        bad += r32(Fr(x) + ulp / 2) != (x if m % 2 == 0 else float(Fr(x) + ulp))
        bad += fma(x, 1.0, float(ulp / 2)) != (x if m % 2 == 0 else float(Fr(x) + ulp))
        assert next_up(x) == float(Fr(x) + ulp) or m == (1 << 24) - 1
    return n, bad


# ---------------- the encoder (mod.rs:372-445, 1662-1669, 1773-1878), f64 as in the source ----------------

LAMS = [2.0, 2.3, 2.6, 3.0, 3.5, 4.2]


def cell_of(v, depth):
    """mod.rs:390-397: the cell of v on the grid of step 2^(1 - depth) over [-1, 1), clamped"""
    half = float(1 << (depth - 1))
    c = math.floor(v * half) + half
    c = min(max(c, 0.0), 2.0 * half - 1.0)
    return int(c)


def code_value(cell, maxd, d):
    """Decoded value of the first d bits of the code of `cell` (a cell at depth maxd).  RAND_TABLES: the code's bit b
    is the cell index's bit maxd-1-b, and the value is sum_{b<d} +-2^-(b+1); as a Fraction."""
    v = Fr(0)
    for b in range(d):
        bit = (cell >> (maxd - 1 - b)) & 1
        v += Fr(1, 1 << (b + 1)) if bit else -Fr(1, 1 << (b + 1))
    return v


def rand_choose(y, maxd, rises):
    """mod.rs:409-445.  y: list of f64; maxd[p]; rises: list of per-position depth lists.
    Returns cells[p] (at depth maxd[p]; None when maxd[p] == 0) and per rise (dot, cn) as the code computes them."""
    m = len(y)
    yn2 = 0.0
    for v in y:
        yn2 += v * v
    rms = max(math.sqrt(yn2 / m), 1e-300)
    best = INF
    out = None
    dc = None
    for lam in LAMS:
        cells = [cell_of(y[p] / (lam * rms), maxd[p]) if maxd[p] > 0 else None for p in range(m)]
        dot = [0.0] * len(rises)
        cn = [0.0] * len(rises)
        for p in range(m):
            for k, r in enumerate(rises):
                d = r[p]
                v = float(code_value(cells[p], maxd[p], d)) if d > 0 else 0.0
                dot[k] += v * y[p]
                cn[k] += v * v
        obj = 0.0
        for k in range(len(rises)):
            obj += math.log(max(cn[k] * yn2 - dot[k] * dot[k], 1e-300) / max(dot[k] * dot[k], 1e-300))
        if obj < best:
            best, out, dc = obj, cells, list(zip(dot, cn))
    return out, dc


def roundup_abs(v, steps, floor_log):
    lv = math.log2(max(v, 2.0 ** floor_log))
    r = 2.0 ** (math.ceil(lv * steps) / steps)
    while r < v:
        r *= 2.0 ** (1.0 / steps)
    return r


def eta_steps(steps):
    return 2.0 ** (0.5 / steps) * (1.0 + 1e-6) - 1.0


def enc_ynorm(y):
    s = 0.0
    for v in y:
        s += v * v
    return math.sqrt(s)


def enc_y(yn, pr, ytab, ystep):
    """mod.rs:1785-1810: the stored |y| as the query decodes it (an f32).  pr = fl32(ypredw * s); ytab f32 values."""
    need = yn * (1.0 + 1e-7)
    code = int(max(math.ceil((math.log2(max(yn, 1e-30) / pr) - math.log2(ytab[0])) * ystep), 0.0))
    while code <= 254 and mul(pr, ytab[code]) < need:
        code += 1
    if code <= 254:
        return mul(pr, ytab[code]), code
    v = f32c(roundup_abs(need + 1e-30, 4096.0, -60.0))
    while v < need:
        v = mul(v, add(1.0, f32c(2e-7)))
    return v, 255


def enc_tan(dot, cn, yn, ttab):
    """mod.rs:1829-1830, 1841-1852: (cos before the clamp, tanf, stored tan as decoded, 'table' | 'escape')"""
    cosr = dot / (math.sqrt(cn) * yn + 1e-300)
    cosf = min(max(cosr, 1e-9), 1.0)
    tanf = math.sqrt(max(1.0 - cosf * cosf, 0.0)) / cosf
    tneed = tanf * (1.0 + 1e-7)
    for c in range(15):
        if ttab[c] >= tneed:
            return cosr, tanf, ttab[c], 'table'
    v = f32c(roundup_abs(tneed, 20.0, -40.0))
    while v < tneed:
        v = mul(v, add(1.0, f32c(2e-7)))
    return cosr, tanf, v, 'escape'


def enc_kappa(dot, yn, yd32, ktab, ks, kmaxc):
    """mod.rs:1831, 1858-1873: (decoded kappa (f32), eta, 'grid' | 'escape')"""
    kappa = yn * yn / max(dot, 1e-300)
    eta = eta_steps(ks)
    base = int(round((math.log2(kappa / yd32) - math.log2(ktab[0])) * ks)) if kappa > 0 and math.isfinite(kappa) and yd32 > 0 else -10
    for cand in (base, base - 1, base + 1):
        if 0 <= cand <= kmaxc:
            v = mul(yd32, ktab[cand])
            if abs(v / kappa - 1.0) <= eta * 0.999:
                return v, eta, 'grid'
    return f32c(kappa), eta, 'escape'


# ---------------- the tables (kern.rs:33-94, 833-893, 952-1042), step = None ----------------

def build_lut(units):
    """units: list of units, each a list of (w (f32), dl (f32 = 2^-(depth+1))) in bit order off = 0, 1, ...
    Entry e of a unit: sum over its fields of +-w dl by bit `off` of e."""
    nu = len(units)
    tabs = []
    rmax = 0.0
    sabs = 0.0
    off = 0.0
    for fs in units:
        t = [0.0] * 16
        sa = lo = hi = 0.0
        for o, (w, dl) in enumerate(fs):
            for e in range(16):
                t[e] = fma(w, dl if (e >> o) & 1 else -dl, t[e])
            a, b = mul(w, -dl), mul(w, dl)
            lo = add(lo, min(a, b))
            hi = add(hi, max(a, b))
            sa = add(sa, mul(abs(w), dl))
        rmax = max(rmax, sub(hi, lo))
        sabs += sa
        off += lo
        tabs.append([sub(x, lo) for x in t])
    scale = div(rmax, 65535.0) if rmax > 0.0 else f32c(1e-30)
    inv = div(1.0, scale)
    th = []
    for t in tabs:
        row = []
        for x in t:
            v = mul(x, inv)
            qv = round(Fr(v))                 # Fraction.__round__: half to even, as cvtps_epi32
            row.append(min(max(qv, 0), 65535))
        th.append(row)
    err = nu * scale * 0.5 * (1.0 + 1e-6) + (48.0 + 2.0 * nu) * 2.0 ** -24 * sabs + 1e-30
    return dict(th=th, off=f32c(off), off64=off, scale=scale, err=f32c(err))


def group_tab(units):
    ts = []
    errs_sabs = 0.0
    for fs in units:
        t = [0.0] * 16
        for o, (w, dl) in enumerate(fs):
            for e in range(16):
                t[e] = fma(w, dl if (e >> o) & 1 else -dl, t[e])
            errs_sabs += abs(w) * dl
        ts.append(t)
    return dict(t=ts, tmin=[min(t) for t in ts], tmax=[max(t) for t in ts], err=8.0 * 2.0 ** -24 * errs_sabs * (1.0 + 1e-6))


def combine_lut(gt, ct, alpha):
    nu = len(gt['t'])
    sm = ct['scale']
    am = mul(alpha, sm)
    vs, los, his = [], [], []
    rmax = 0.0
    for u in range(nu):
        v = [fma(-float(ct['th'][u][e]), am, gt['t'][u][e]) for e in range(16)]     # fnmadd(m, am, tq) = tq - m am
        lo, hi = min(v), max(v)
        vs.append(v)
        los.append(lo)
        his.append(hi)
        rmax = max(rmax, sub(hi, lo))
    sc = max(div(rmax, 65533.0), f32c(1e-30))
    inv = div(1.0, sc)
    off = 0.0
    ey = 0.0
    asm = abs(alpha * sm)
    th = []
    for u in range(nu):
        lo, hi = los[u], his[u]
        off += lo
        mag = (max(abs(gt['tmin'][u]), abs(gt['tmax'][u])) + asm * max(ct['th'][u]) + max(abs(lo), abs(hi))) / sc
        ey += 4.0 * 2.0 ** -24 * mag + 3.0 * 2.0 ** -24 * 65536.0
        row = []
        for e in range(16):
            y = mul(sub(vs[u][e], lo), inv)
            row.append(min(max(round(Fr(y)), 0), 65535))                           # packus: saturating to u16
        th.append(row)
    # centre_tab keeps `pl.off as f64` and `pl.err as f64` of the f32 fields
    off -= alpha * ct['off']
    err = gt['err'] + abs(alpha) * ct['err'] + sc * (nu * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * 2.0 ** -24 * abs(off) + 1e-30
    return dict(th=th, off=f32c(off), scale=sc, err=f32c(err))


if __name__ == "__main__":
    print("ONE6 = 1 + 16u:", Fr(ONE6) == 1 + 16 * U, " U16 = 16u:", Fr(U16) == 16 * U)
    print("f32 self-test (cases, mismatches):", selftest())
