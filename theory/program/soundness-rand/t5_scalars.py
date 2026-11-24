"""T5: the stored scalars of a randomised level against their true values (encode_cluster, mod.rs:1773-1878).

Emulates in f64 (Python floats are IEEE doubles; sums in the code's order) rand_encode (mod.rs:390-397), rand_choose
(409-445), and for each rise  cosf, tanf, kappa (1829-1831), the stored |y| (1785-1810), the stored tan(phi)
(1841-1855, both the 15-value table and the escape) and the stored kappa (1858-1873).  True values are exact
rationals of the same y:  |y|^2 = sum y_p^2,  kappa = |y|^2 / <o, y>,  tan^2(phi) = (|o|^2 |y|^2 - <o, y>^2) / <o, y>^2.

Populations:
  haar     y Gaussian (a uniform direction), blocks of 96 to 288 positions, rises at depths 1, 2, 4, 6 (and 8)
  subbit   as haar, the first rise coding only the first 16 or 32 positions at depth 1
  near     y within eps of a point all of whose coordinates sit at cell centres (tan(phi) about eps), eps 1e-7..1e-2
  clamp    a sub-bit rise whose coded coordinates carry almost none of |y|, so that cos(phi) < 1e-9
Checks: stored |y| >= |y|; stored tan >= tan(phi); |decoded kappa / kappa - 1| <= eta_steps(ks).
Usage: python3 t5_scalars.py <items per population> <seed>
"""
import sys
import math
import numpy as np
from fractions import Fraction as Fr
from flib import f32, f64, F

LAMS = [2.0, 2.3, 2.6, 3.0, 3.5, 4.2]


def value(code, d):
    return sum((0.5 ** (b + 1)) if (code >> b) & 1 else -(0.5 ** (b + 1)) for b in range(d))


def rand_encode(v, depth):
    if depth == 0:
        return 0
    half = float(1 << (depth - 1))
    cell = int(min(max(math.floor(v * half) + half, 0.0), 2.0 * half - 1.0))
    return int(format(cell, '0%db' % depth)[::-1], 2)      # reverse_bits(cell) >> (8 - depth)


def rand_choose(y, maxd, rises):
    m = len(y)
    yn2 = 0.0
    for v in y:
        yn2 += v * v
    rms = max(math.sqrt(yn2 / m), 1e-300)
    best, out, dc = float('inf'), None, None
    for lam in LAMS:
        tmp = [rand_encode(y[p] / (lam * rms), maxd[p]) for p in range(m)]
        dot = [0.0] * len(rises)
        cn = [0.0] * len(rises)
        for p in range(m):
            for k, r in enumerate(rises):
                v = value(tmp[p], r[p])
                dot[k] += v * y[p]
                cn[k] += v * v
        obj = 0.0
        for k in range(len(rises)):
            obj += math.log(max(cn[k] * yn2 - dot[k] * dot[k], 1e-300) / max(dot[k] * dot[k], 1e-300))
        if obj < best:
            best, out, dc = obj, tmp, list(zip(dot, cn))
    return out, dc


def roundup_abs(v, steps, floor_log):
    lv = math.log2(max(v, 2.0 ** floor_log))
    r = 2.0 ** (math.ceil(lv * steps) / steps)
    while r < v:
        r *= 2.0 ** (1.0 / steps)
    return r


def eta_steps(steps):
    return 2.0 ** (0.5 / steps) * (1.0 + 1e-6) - 1.0


def stored(y, maxd, rises, ttab, pr, ytab, ystep, ktab, ks):
    """One block of one item: returns per rise (true tan^2, stored tan by table, by escape, true kappa, decoded
    kappa or None for an escape, cos clamped?) and (true |y|^2, stored |y|)."""
    m = len(y)
    code, dc = rand_choose(y, maxd, rises)
    s = 0.0
    for v in y:
        s += v * v
    yn = math.sqrt(s)
    need = yn * (1.0 + 1e-7)
    c = int(max(math.ceil((math.log2(max(yn, 1e-30) / float(pr)) - math.log2(float(ytab[0]))) * ystep), 0.0))
    while c <= 254 and float(f32(pr * ytab[c])) < need:
        c += 1
    if c <= 254:
        yhv = f32(pr * ytab[c])
    else:
        yhv = f32(roundup_abs(need + 1e-30, 4096.0, -60.0))
        while float(yhv) < need:
            yhv = f32(yhv * f32(1.0 + 2e-7))
    yx = [F(v) for v in y]
    yn2x = sum(v * v for v in yx)
    res = []
    for k, r in enumerate(rises):
        dot, cn = dc[k]
        cosr = dot / (math.sqrt(cn) * yn + 1e-300)
        cosf = min(max(cosr, 1e-9), 1.0)
        tanf = math.sqrt(max(1.0 - cosf * cosf, 0.0)) / cosf
        kappa = yn * yn / max(dot, 1e-300)
        tneed = tanf * (1.0 + 1e-7)
        t_tab = next((t for t in ttab if float(t) >= tneed), None)
        v = f32(roundup_abs(tneed, 20.0, -40.0))
        while float(v) < tneed:
            v = f32(v * f32(1.0 + 2e-7))
        t_esc = v
        ox = [F(value(code[p], r[p])) for p in range(m)]
        dotx = sum(a * b for a, b in zip(ox, yx))
        cnx = sum(a * a for a in ox)
        tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx) if dotx != 0 else None
        kapx = yn2x / dotx if dotx != 0 else None
        # kappa: nearest on the grid, else an escape (the f32 nearest kappa)
        kdec = None
        eta = eta_steps(ks)
        if kappa > 0 and math.isfinite(kappa):
            base = int(round((math.log2(kappa / float(yhv)) - math.log2(float(ktab[0]))) * ks))
            for cand in (base, base - 1, base + 1):
                if 0 <= cand <= 254:
                    vv = float(f32(yhv * ktab[cand]))
                    if abs(vv / kappa - 1.0) <= eta * 0.999:
                        kdec = vv
                        break
            if kdec is None:
                kdec = float(f32(kappa))
        res.append((tan2, t_tab, t_esc, kapx, kdec, cosr < 1e-9, eta))
    return yn2x, yhv, res


def grids(rng):
    ystep = float(rng.uniform(20, 60))
    ytab = [f32(f32(2.0 ** (-4.0 + (16 * (c >> 4)) / ystep)) * f32(2.0 ** ((c & 15) / ystep))) for c in range(256)]
    ks = float(rng.choice([256.0, 60.0, 23.0, 12.0]))
    ktab = [f32(f32(2.0 ** (-8.0 + (16 * (c >> 4)) / ks)) * f32(2.0 ** ((c & 15) / ks))) for c in range(256)]
    ttab = sorted(f32(x * (1.0 + 1e-6)) for x in 10.0 ** rng.uniform(-3.0, 0.3, 15))
    return ytab, ystep, ktab, ks, ttab


def tally(T, pop, yn2x, yhv, res):
    a = T.setdefault(pop, dict(items=0, rises=0, y_bad=0, tan_tab_bad=0, tan_esc_bad=0, kap_bad=0, clamped=0, clamp_bad=0, worst=0.0, example=None))
    a['items'] += 1
    if F(yhv) ** 2 < yn2x:
        a['y_bad'] += 1
    for (tan2, t_tab, t_esc, kapx, kdec, clamped, eta) in res:
        a['rises'] += 1
        if tan2 is None:
            continue
        if clamped:
            a['clamped'] += 1
        for name, t in (('tan_tab_bad', t_tab), ('tan_esc_bad', t_esc)):
            if t is not None and F(t) ** 2 < tan2:
                a[name] += 1
                short = 1 - float(t) / math.sqrt(float(tan2))
                if clamped:
                    a['clamp_bad'] += 1
                elif short > a['worst']:
                    a['worst'] = short
                    a['example'] = (name, float(t), math.sqrt(float(tan2)))
        if kdec is not None and kapx is not None and abs(Fr(kdec) / kapx - 1) > Fr(eta):
            a['kap_bad'] += 1


if __name__ == "__main__":
    n = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    T = {}
    brk = None
    for it in range(n):
        ytab, ystep, ktab, ks, ttab = grids(rng)
        pr = f32(10.0 ** rng.uniform(-3, 0))
        # haar
        m = int(rng.choice([96, 128, 256, 288]))
        y = list(rng.standard_normal(m) * float(pr) * 10.0 ** rng.uniform(-1.5, 1.5) / math.sqrt(m))
        deps = [1, 2, 4, 6] + ([8] if rng.random() < 0.3 else [])
        rises = [[d] * m for d in deps]
        tally(T, 'haar', *stored(y, [deps[-1]] * m, rises, ttab, pr, ytab, ystep, ktab, ks))
        # sub-bit first rise
        k1 = int(rng.choice([16, 32]))
        rises = [[1] * k1 + [0] * (m - k1), [1] * m, [2] * m]
        tally(T, 'subbit', *stored(y, [2] * m, rises, ttab, pr, ytab, ystep, ktab, ks))
        # near a point of the code
        m2 = int(rng.choice([16, 64]))
        D = int(rng.choice([4, 6, 8]))
        cells = rng.integers(0, 1 << D, m2)
        v = (2.0 * cells + 1.0) / (1 << D) - 1.0
        v *= 1.0                                         # cell centres
        lam = 2.0
        # rescale the pattern so that lam * rms(v) is close to 1 (the code of v / (lam rms) is then v itself)
        tgt = 1.0 / lam
        for _ in range(2000):
            rmsv = math.sqrt(float(np.mean(v * v)))
            if abs(rmsv - tgt) / tgt < 0.2 * 2.0 ** -D:
                break
            i = int(rng.integers(0, m2))
            c = cells[i]
            cells[i] = min((1 << D) - 1, c + 1) if (rmsv < tgt) == (v[i] > 0) else max(0, c - 1)
            v = (2.0 * cells + 1.0) / (1 << D) - 1.0
        eps = 10.0 ** rng.uniform(-7, -2)
        g = rng.standard_normal(m2)
        yy = list((v + eps * g) * float(pr))
        rn = stored(yy, [D] * m2, [[D] * m2], ttab, pr, ytab, ystep, ktab, ks)
        tally(T, 'near', *rn)
        (tan2, t_tab, t_esc, kapx, kdec, clamped, eta) = rn[2][0]
        if tan2 is not None and not clamped and F(t_esc) ** 2 < tan2 and (brk is None or m2 < brk[0]):
            brk = (m2, D, [float(x).hex() for x in yy], float(t_esc), math.sqrt(float(tan2)))
        # clamp: a sub-bit rise whose coded coordinates are tiny
        yc = list(np.concatenate([rng.standard_normal(16) * 10.0 ** rng.uniform(-13, -9), rng.standard_normal(m - 16)]) * float(pr) / math.sqrt(m))
        rises = [[1] * 16 + [0] * (m - 16)]
        r = stored(yc, [1] * m, rises, ttab, pr, ytab, ystep, ktab, ks)
        tally(T, 'clamp', *r)
    print("population items  rises  |y| low  tan low (table)  tan low (escape)  kappa off   cos clamped  of which tan low   largest shortfall of tan outside the clamp")
    for p in ('haar', 'subbit', 'near', 'clamp'):
        a = T[p]
        print(f"{p:8s} {a['items']:6d} {a['rises']:6d} {a['y_bad']:6d} {a['tan_tab_bad']:10d} {a['tan_esc_bad']:16d} {a['kap_bad']:12d} {a['clamped']:12d} {a['clamp_bad']:12d}        {a['worst']:.3e}  {a['example']}")
    if brk is not None:
        print("a breaking input for 'stored tan >= tan(phi)' (escape path), block of", brk[0], "positions, every position at depth", brk[1])
        print("  stored tan", repr(brk[3]), "true tan", repr(brk[4]), "shortfall", 1 - brk[3] / brk[4])
        print("  y (hex doubles):", brk[2])
