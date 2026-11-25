"""O3, O4: the stored tan(phi) of a randomised rise, at HEAD and with the repair of CODE-REPAIR.md.

HEAD (mod.rs:1829-1830):  cosf = clamp(dot / (sqrt(cn) yn + 1e-300), 1e-9, 1);  tanf = sqrt(max(1 - cosf^2, 0)) / cosf
Repair:                   zero    (every y_p == 0):                      kappa = 0, tan = 0
                          regular (cosr >= 1e-9, 1e-30 <= yn <= 1e25):   kappa = yn^2 / dot,
                                    tanf = sqrt(sum_p fma(kappa, o_p, -y_p)^2) / yn,  tneed = tanf (1 + 1e-7) + 1e-100
                          otherwise (degenerate):                        kappa = 0 (escape), tan = +inf (escape)
Stored value in both: the first of 15 table values >= tneed, else the escape roundup_abs(tneed, 20, -40) as f32,
raised by steps of 1 + 2e-7 until >= tneed (mod.rs:1841-1848).  Both paths are checked for every rise.
True value: tan^2(phi) = (|o|^2 |y|^2 - <o,y>^2) / <o,y>^2 in exact rationals, from the same y and the chosen code.
The check is  stored^2 >= tan^2  exactly.  It is made on the stored value (table and
escape) and, more strictly, on the need tneed itself.  Mutants of the repair: 'nofma' (kappa * o_p - y_p in two
rounded operations), 'noabs' (no + 1e-100).
The encoder (rand_encode, rand_choose, the grids) is t5_scalars.py's transcription, imported unchanged.
Usage: python3 o1_tan.py <items per population> <seed>
"""
import sys, os, math
import numpy as np
from fractions import Fraction as Fr
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from flib import f32, F
from t5_scalars import value, rand_encode, roundup_abs, grids, LAMS

STALE = [0]
STATE = {}       # per block shape: the code and the sums the previous row left (Rust: `rp` and `dc` are reused)


def rmax(a, b):
    """Rust's f64::max: a NaN operand is dropped (Python's max would keep it)"""
    if a != a:
        return b
    if b != b:
        return a
    return max(a, b)


def rand_choose(y, maxd, rises):
    """mod.rs:409-445, with Rust's semantics.  Returns (head_code, head_dc, code, dc, stale).
    HEAD: a scale is taken only if `obj < best`, best starting at +inf.  If the objective is +inf for all six scales
    none is taken and `out`, `dc` keep what the previous call left: the previous row's code of this block and the
    previous block's sums (here: the previous item of the same shape; zeros before any).  That stale state is
    returned as (head_code, head_dc).  Repair (CODE-REPAIR.md): the first scale is always taken: (code, dc)."""
    m = len(y)
    key = (m, len(rises))
    yn2 = 0.0
    for v in y:
        yn2 += v * v
    rms = rmax(math.sqrt(yn2 / m), 1e-300)
    best_h, best_r = float('inf'), float('inf')
    head = STATE.get(key, ([0] * m, [(0.0, 0.0)] * len(rises)))
    taken = False
    rep = None
    for li, lam in enumerate(LAMS):
        tmp = [rand_encode(y[p] / (lam * rms), maxd[p]) for p in range(m)]
        dc = []
        for r in rises:
            dot = cn = 0.0
            for p in range(m):
                v = value(tmp[p], r[p])
                dot += v * y[p]
                cn += v * v
            dc.append((dot, cn))
        obj = 0.0
        for (dot, cn) in dc:
            q = rmax(cn * yn2 - dot * dot, 1e-300) / rmax(dot * dot, 1e-300)
            obj += math.log(q) if q != float('inf') else float('inf')
        if obj < best_h:
            best_h, head, taken = obj, (tmp, dc), True
        if li == 0 or obj < best_r:
            best_r, rep = obj, (tmp, dc)
    STALE[0] += not taken
    STATE[key] = head
    return head[0], head[1], rep[0], rep[1], not taken


INF = float('inf')
np.seterr(all='ignore')


def store(tneed, ttab):
    """(table value or None, escape value) as f32, for a need tneed (mod.rs:1841-1848)"""
    if tneed == INF:
        return None, f32(INF)
    t_tab = next((t for t in ttab if float(t) >= tneed), None)
    v = f32(roundup_abs(tneed, 20.0, -40.0))
    while float(v) < tneed:
        v = f32(v * f32(1.0 + 2e-7))
    return t_tab, v


def head_tan(dot, cn, yn):
    cosr = dot / (math.sqrt(cn) * yn + 1e-300)
    cosf = min(max(cosr, 1e-9), 1.0)
    return math.sqrt(max(1.0 - cosf * cosf, 0.0)) / cosf * (1.0 + 1e-7), cosr


def repaired_tan(y, o, dot, cn, yn, mutant=None):
    """returns (class, kappa, tneed)"""
    if all(v == 0.0 for v in y):
        return 'zero', 0.0, 0.0
    cosr = dot / (math.sqrt(cn) * yn + 1e-300)
    if not (cosr >= 1e-9 and 1e-30 <= yn <= 1e25):
        return 'degenerate', 0.0, INF
    kappa = yn * yn / dot
    s = 0.0
    for op, yp in zip(o, y):
        d = (kappa * op - yp) if mutant == 'nofma' else math.fma(kappa, op, -yp)
        s += d * d
    tanf = math.sqrt(s) / yn
    if mutant == 'max40':       # the referee's variant: a floor of 2^-40 in place of + 1e-100
        return 'regular', kappa, max(tanf * (1.0 + 1e-7), 2.0 ** -40)
    return 'regular', kappa, tanf * (1.0 + 1e-7) + (0.0 if mutant == 'noabs' else 1e-100)


def one(y, maxd, rises, ttab, T, pop, keep=None):
    m = len(y)
    hcode, hdc, code, dc, stale = rand_choose(y, maxd, rises)
    s = 0.0
    for v in y:
        s += v * v
    yn = math.sqrt(s)
    yx = [F(v) for v in y]
    yn2x = sum(v * v for v in yx)
    a = T.setdefault(pop, dict(rises=0, head_bad=0, head_worst=0.0, rep_bad=0, zero=0, degen=0, regular=0, nofma_bad=0,
                               noabs_bad=0, rep_need_bad=0, nofma_need_bad=0, noabs_need_bad=0, nofma_worst=0.0, ratio_max=0.0, ratio_min=INF, kap_bad=0, head_clamped=0, undefined=0,
                               head_need_bad=0, head_zero=0, head_maxtan=0.0, stale=0, stale_bad=0, max40_need_bad=0))
    a['stale'] += stale * len(rises)
    for k, r in enumerate(rises):
        a['rises'] += 1
        dot, cn = dc[k]
        o = [value(code[p], r[p]) for p in range(m)]
        ox = [F(v) for v in o]
        dotx = sum(p * q for p, q in zip(ox, yx))
        cnx = sum(p * p for p in ox)
        tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx) if dotx > 0 else None   # None: no kappa exists
        # HEAD: its own (possibly stale) code and sums; the true tan of the code HEAD stores
        hdot, hcn = hdc[k]
        if stale:
            hx = [F(value(hcode[p], r[p])) for p in range(m)]
            hdotx = sum(p * q for p, q in zip(hx, yx))
            hcnx = sum(p * p for p in hx)
            htan2 = (hcnx * yn2x - hdotx * hdotx) / (hdotx * hdotx) if hdotx > 0 else None
        else:
            htan2 = tan2
        th, cosr = head_tan(hdot, hcn, yn)
        if cosr < 1e-9:
            a['head_clamped'] += 1
        cls, kappa, tn = repaired_tan(y, o, dot, cn, yn)
        a[{'zero': 'zero', 'degenerate': 'degen', 'regular': 'regular'}[cls]] += 1
        if tan2 is None:
            a['undefined'] += 1
        # HEAD: is the stored value below the true one?  (zero block: e = 0, nothing to bound)
        if yn2x != 0:
            for t in store(th, ttab):
                if t is not None and (htan2 is None or F(t) ** 2 < htan2):
                    a['head_bad'] += 1
                    a['stale_bad'] += stale
                    if htan2 is not None and htan2 > 0:
                        a['head_worst'] = max(a['head_worst'], 1 - float(t) / math.sqrt(float(htan2)))
                    if keep is not None and not keep:
                        keep.append((float(t), htan2))
                    break
            # HEAD's need itself (the tightest table a fit could hold), a computed tan of exactly 0, the largest failing tan
            if htan2 is not None and F(th) ** 2 < htan2:
                a['head_need_bad'] += 1
                a['head_zero'] += th == 0.0
                if cosr >= 1e-9 and yn >= 1e-30 and not stale:
                    a['head_maxtan'] = max(a['head_maxtan'], math.sqrt(float(htan2)))
        # repair
        if cls == 'regular':
            for t in store(tn, ttab):
                if t is not None and (tan2 is None or F(t) ** 2 < tan2):
                    a['rep_bad'] += 1
                    break
            if tan2 is None or F(tn) ** 2 < tan2:       # the need itself, before the table or the escape rounds it up
                a['rep_need_bad'] += 1
            kf = float(f32(kappa))
            if not (math.isfinite(kf) and kf >= 1.1754944e-38):
                a['kap_bad'] += 1
            if tan2 is not None and tan2 > 0:
                rt = tn / math.sqrt(float(tan2))
                if float(tan2) > 1e-18:            # where the two rules can be compared: tan above 1e-9
                    a['ratio_max'] = max(a['ratio_max'], rt)
                a['ratio_min'] = min(a['ratio_min'], rt)
            _, _, t40 = repaired_tan(y, o, dot, cn, yn, 'max40')
            a['max40_need_bad'] += tan2 is None or F(t40) ** 2 < tan2
            for mut in ('nofma', 'noabs'):
                _, _, tm = repaired_tan(y, o, dot, cn, yn, mut)
                for t in store(tm, ttab):
                    if t is not None and (tan2 is None or F(t) ** 2 < tan2):
                        a[mut + '_bad'] += 1
                        break
                if tan2 is None or F(tm) ** 2 < tan2:
                    a[mut + '_need_bad'] += 1
                    if mut == 'nofma' and tan2 > 0:
                        a['nofma_worst'] = max(a['nofma_worst'], 1 - tm / math.sqrt(float(tan2)))
        elif cls == 'degenerate':
            assert store(tn, ttab)[1] == INF
        else:
            assert yn2x == 0
    return a


def near_point(rng, m2, D, pr, eps):
    """t5_scalars.py's 'near' population: y within eps of a point all of whose coordinates are cell centres"""
    cells = rng.integers(0, 1 << D, m2)
    v = (2.0 * cells + 1.0) / (1 << D) - 1.0
    tgt = 0.5
    for _ in range(2000):
        rmsv = math.sqrt(float(np.mean(v * v)))
        if abs(rmsv - tgt) / tgt < 0.2 * 2.0 ** -D:
            break
        i = int(rng.integers(0, m2))
        c = cells[i]
        cells[i] = min((1 << D) - 1, c + 1) if (rmsv < tgt) == (v[i] > 0) else max(0, c - 1)
        v = (2.0 * cells + 1.0) / (1 << D) - 1.0
    g = rng.standard_normal(m2)
    return list((v + eps * g) * float(pr)), v


HEX16 = ['0x1.ff9fcd5f2a754p-13', '-0x1.5fbdd03219654p-9', '0x1.4fc0dea546852p-8', '0x1.17cb564ae8617p-7', '0x1.47c25f35cee43p-7', '0x1.d7a743687a89cp-7', '-0x1.1fc9e93ae4186p-9', '-0x1.77b95d3764703p-7', '0x1.0fccdad2f301bp-8', '-0x1.ff9fc3e7beb32p-13', '0x1.97b35180e16fdp-7', '-0x1.1fc9c7be782a5p-9', '-0x1.ff9dbe54294fdp-13', '-0x1.87b652c48063cp-7', '-0x1.efa2d772b75e2p-8', '-0x1.cfa8caddabf6ep-8']

if __name__ == "__main__":
    n = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    T = {}
    # 0. the breaking input of t5_scalars.out (16 positions, depth 6)
    y = [float.fromhex(h) for h in HEX16]
    _, _, _, _, ttab = grids(np.random.default_rng(0))
    keep = []
    one(y, [6] * 16, [[6] * 16], [], T, 't5 input', keep)
    _, _, code, dc, _ = rand_choose(y, [6] * 16, [[6] * 16])
    o = [value(code[p], 6) for p in range(16)]
    yn = math.sqrt(sum(v * v for v in y))
    cls, kap, tn = repaired_tan(y, o, dc[0][0], dc[0][1], yn)
    print("the breaking input of t5_scalars.out: true tan %.10e, HEAD stores %.10e, the repair stores %.10e (%s)" % (
        math.sqrt(float(keep[0][1])), keep[0][0], float(store(tn, [])[1]), cls))
    for it in range(n):
        ytab, ystep, ktab, ks, ttab = grids(rng)
        pr = f32(10.0 ** rng.uniform(-3, 0))
        m = int(rng.choice([96, 128, 256, 288]))
        y = list(rng.standard_normal(m) * float(pr) * 10.0 ** rng.uniform(-1.5, 1.5) / math.sqrt(m))
        if it % 4 == 0:   # the encoder is slow in Python: a quarter of the items for the two generic populations
            deps = [1, 2, 4, 6] + ([8] if rng.random() < 0.3 else [])
            one(y, [deps[-1]] * m, [[d] * m for d in deps], ttab, T, 'haar')
            k1 = int(rng.choice([16, 32]))
            one(y, [2] * m, [[1] * k1 + [0] * (m - k1), [1] * m, [2] * m], ttab, T, 'subbit')
        # near a code point, eps 1e-7..1e-2 (t5's population) and 1e-17..1e-7 (deeper)
        for pop, lo, hi in (('near 1e-7..1e-2', -7, -2), ('near 1e-17..1e-7', -17, -7)):
            m2 = int(rng.choice([16, 64]))
            D = int(rng.choice([4, 6, 8]))
            yy, _ = near_point(rng, m2, D, pr, 10.0 ** rng.uniform(lo, hi))
            one(yy, [D] * m2, [[D] * m2], ttab, T, pop)
        # the referee's shape (referee-1.md section 3.3): 96 positions, depths 4, 6, 8, within 1e-9..1e-3
        if it % 3 == 0:
            D = int(rng.choice([4, 6, 8]))
            yy, _ = near_point(rng, 96, D, pr, 10.0 ** rng.uniform(-9, -3))
            one(yy, [D] * 96, [[D] * 96], ttab, T, 'near, 96 positions, 1e-9..1e-3')
        # exactly on a code point, and one or two ulps off it in a few coordinates
        m2 = int(rng.choice([16, 64]))
        D = int(rng.choice([1, 4, 8]))
        yy, v = near_point(rng, m2, D, pr, 0.0)
        c = float(pr) if it % 2 else 2.0 ** int(rng.integers(-20, 20))
        yy = [c * float(x) for x in v]
        one(yy, [D] * m2, [[D] * m2], ttab, T, 'on a code point')
        for _ in range(int(rng.integers(1, 4))):
            i = int(rng.integers(0, m2))
            yy[i] = float(np.nextafter(yy[i], INF if rng.random() < 0.5 else -INF))
        one(yy, [D] * m2, [[D] * m2], ttab, T, 'ulps off a code point')
        # the clamp: a sub-bit rise whose coded coordinates carry 1e-13..1e-9 of |y| (t5's), and 1e-9..1e-5 (large tan, regular)
        for pop, lo, hi in (('clamp (t5)', -13, -9), ('cos 1e-9..1e-5', -9.5, -5)):
            yc = list(np.concatenate([rng.standard_normal(16) * 10.0 ** rng.uniform(lo, hi), rng.standard_normal(m - 16)]) * float(pr) / math.sqrt(m))
            one(yc, [1] * m, [[1] * 16 + [0] * (m - 16)], ttab, T, pop)
        # boundary: cos within 1e-6 (relative) of 1e-9 on either side.  depth 1, 16 coded of m: cos = |y_c|_1 / (4 |y|)
        yc = np.concatenate([np.abs(rng.standard_normal(16)), rng.standard_normal(m - 16)])
        yc[:16] *= 1e-9 * (1 + rng.uniform(-1e-6, 1e-6)) * 4.0 * math.sqrt(float(np.sum(yc[16:] ** 2))) / float(np.sum(yc[:16]))
        one(list(yc * float(pr)), [1] * m, [[1] * 16 + [0] * (m - 16)], ttab, T, 'cos within 1e-6 (relative) of 1e-9')
        # boundary: |y| at 1e-30 and 1e25, either side, and far outside; a zero block; a block of one tiny coordinate
        g = rng.standard_normal(32)
        g /= math.sqrt(float(np.sum(g * g)))
        for sc in (1e-30 * (1 + rng.uniform(-1e-6, 1e-6)), 1e25 * (1 + rng.uniform(-1e-6, 1e-6)), 1e-200, 1e-160, 1e120, 1e-31, 1e26):
            one(list(g * sc), [2] * 32, [[1] * 32, [2] * 32], ttab, T, '|y| at and beyond 1e-30, 1e25')
        one([0.0] * 32, [2] * 32, [[1] * 32, [2] * 32], ttab, T, 'zero block')
        z = [0.0] * 32
        z[int(rng.integers(0, 32))] = float(rng.choice([-1, 1])) * 10.0 ** rng.uniform(-320, 20)
        one(z, [2] * 32, [[1] * 16 + [0] * 16, [2] * 32], ttab, T, 'one non-zero coordinate')
        # the referee's input for the constant 1e-100 (referee/referee-1.md, O4): on a depth-1 code in the 16 coded
        # positions (each +-2^-100, so that kappa = 2^-99 exactly), the other 16 at 1e-200..1e-165: every squared residual underflows
        zc = [float(rng.choice([-1, 1])) * 2.0 ** -100 for _ in range(16)] + [float(rng.choice([-1, 1])) * 10.0 ** rng.uniform(-200, -165) for _ in range(16)]
        one(zc, [1] * 16 + [0] * 16, [[1] * 16 + [0] * 16], ttab, T, 'on a code, residual 1e-200..1e-165')
        # the stale code: the coded positions of a part-block rise all 0, |y| above 6,708 (one row in three follows a
        # generic row of the same shape, as in a cluster)
        if it % 3 == 0:
            one(list(rng.standard_normal(32) * 3.0), [2] * 32, [[1] * 16 + [0] * 16, [2] * 32], ttab, T, 'generic rows before the stale ones')
        zs = [0.0] * 16 + list(rng.standard_normal(16) * 10.0 ** rng.uniform(4.3, 8))
        one(zs, [2] * 32, [[1] * 16 + [0] * 16, [2] * 32], ttab, T, 'stale code at HEAD (coded positions 0, large norm)')
        # outliers (positions clamped at the grid's ends), and coordinates 1e-300 of the rest with either sign
        yo = rng.standard_normal(64)
        yo[rng.integers(0, 64, 3)] *= 10.0 ** rng.uniform(1, 6)
        yo[rng.integers(0, 64, 5)] *= 1e-300
        yo[rng.integers(0, 64, 2)] = -0.0
        one(list(yo * float(pr)), [8] * 64, [[1] * 64, [4] * 64, [8] * 64], ttab, T, 'outliers, tiny and -0 coordinates')
        if it % 50 == 0:
            ybig = list(rng.standard_normal(4096) * float(pr))
            one(ybig, [1] * 4096, [[1] * 16 + [0] * 4080, [1] * 4096], ttab, T, '4,096 positions')
    print("population                            rises   HEAD: stored < true  (largest shortfall)  cos<1e-9 | repair: zero  degenerate  regular  stored < true  need < true  kappa not f32 | tneed/tan: min, max where tan > 1e-9 | mutants, stored < true / need < true: nofma (largest shortfall of the need), noabs")
    for p, a in T.items():
        print(f"{p:36s} {a['rises']:6d} {a['head_bad']:10d}            {a['head_worst']:.3e}     {a['head_clamped']:6d} | {a['zero']:6d} {a['degen']:8d} {a['regular']:9d} {a['rep_bad']:8d} {a['rep_need_bad']:10d} {a['kap_bad']:10d}        | {a['ratio_min']:.9f} {a['ratio_max']:.9f} | {a['nofma_bad']:5d} / {a['nofma_need_bad']:5d} ({a['nofma_worst']:.2e})  {a['noabs_bad']:5d} / {a['noabs_need_bad']:5d}")
    tot = {k: sum(a[k] for a in T.values()) for k in ('rises', 'head_bad', 'rep_bad', 'rep_need_bad', 'nofma_bad', 'nofma_need_bad', 'noabs_need_bad', 'zero', 'degen', 'regular', 'undefined')}
    print("total", tot)
    print("HEAD, the need tneed itself below the true tan (the tightest table): population, rows, of which computed tan = 0, largest true tan among them (cos >= 1e-9, |y| >= 1e-30)")
    for p, a in T.items():
        if a['head_need_bad']:
            print(f"   {p:36s} {a['head_need_bad']:6d} {a['head_zero']:6d}   {a['head_maxtan']:.3e}")
    print("rows for which rand_choose at HEAD takes no scale (objective +inf six times) and keeps the previous row's code and sums:", STALE[0])
    print("   their rises, and those with HEAD's stored tan below the true tan of the code HEAD stores (or no kappa for it):", sum(a['stale'] for a in T.values()), sum(a['stale_bad'] for a in T.values()))
    print("the referee's variant (tneed = max(tanf (1 + 1e-7), 2^-40)): regular needs below the true tan:", sum(a['max40_need_bad'] for a in T.values()))
