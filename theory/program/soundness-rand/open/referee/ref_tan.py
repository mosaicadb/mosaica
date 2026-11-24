"""Referee's check of O3 (four counterexamples at HEAD) and O4 (the repaired encoder), on ref_enc.py.
True tan^2 is the exact rational of the same y and the code actually stored.  Usage: python3 ref_tan.py <n> <seed>"""
import sys, math
import numpy as np
from fractions import Fraction as Fr
from ref_enc import *

n = int(sys.argv[1]); rng = np.random.default_rng(int(sys.argv[2]))
C = {}


def cnt(pop, key, k=1):
    C.setdefault(pop, {})
    C[pop][key] = C[pop].get(key, 0) + k


def mx(pop, key, v):
    C.setdefault(pop, {})
    C[pop][key] = max(C[pop].get(key, 0.0), v)


def tau0(m):
    return math.sqrt(1e7 * (2 * m + 8) * 2.0 ** -53)


def run(pop, y, maxd, rises, chooser_h=None, chooser_r=None, table=()):
    """one block of one row through HEAD and through the repair; returns per-rise records"""
    m = len(y)
    ch = chooser_h or Chooser(m, len(rises))
    cr = chooser_r or Chooser(m, len(rises))
    code_h, dc_h = ch.choose(y, maxd, rises, repaired=False)
    code_h = list(code_h); dc_h = list(dc_h)
    code_r, dc_r = cr.choose(y, maxd, rises, repaired=True)
    yn = norm(y)
    if ch.taken == 0:
        cnt(pop, 'HEAD: no scale taken (stale code)')
    for k, r in enumerate(rises):
        cnt(pop, 'rises')
        # ---- HEAD
        dot, cn = dc_h[k]
        tanf, tneed, kappa, cosr = head_scalars(dot, cn, yn)
        dx, cx, y2x, tan2 = exact(y, code_h, r)
        allzero = y2x == 0
        if not allzero:
            esc, _ = store_tan(tneed, ())
            bad_esc = below(esc, tan2)
            bad_need = below(tneed, tan2)            # the tightest table a fit could hold
            tab, _ = store_tan(tneed, table)
            bad_tab = below(tab, tan2)
            if bad_esc: cnt(pop, 'HEAD escape < true')
            if bad_need: cnt(pop, 'HEAD need < true')
            if bad_tab: cnt(pop, 'HEAD table < true')
            if bad_need and tanf == 0.0: cnt(pop, 'HEAD computed tan = 0, true > 0')
            if cosr == cosr and cosr < 1e-9: cnt(pop, 'HEAD clamp acts')
            if tan2 is None: cnt(pop, 'HEAD no kappa exists (<o,y> <= 0)')
            if bad_need and tan2 is not None and cosr >= 1e-9 and yn >= 1e-30:
                t = math.sqrt(float(tan2))
                mx(pop, 'HEAD largest failing tan / tau0 (cos>=1e-9)', t / tau0(m))
            if bad_esc and tan2 is not None and tan2 > 0:
                mx(pop, 'HEAD largest shortfall of the escape', 1 - float(esc) / math.sqrt(float(tan2)))
            # kappa against the stored code
            if tan2 is not None and kappa == kappa and math.isfinite(kappa):
                kx = y2x / dx
                if abs(Fr(kappa) / kx - 1) > Fr(1, 10 ** 6): cnt(pop, 'HEAD kappa off the stored code by > 1e-6')
        # ---- repair
        dot, cn = dc_r[k]
        # the sums must be the row's own
        d2 = c2 = 0.0
        for p in range(m):
            v = rand_value(code_r[p], r[p]); d2 += v * y[p]; c2 += v * v
        if (d2, c2) != (dot, cn) and not (d2 != d2 and dot != dot):
            cnt(pop, 'REPAIR sums not the row\'s own')
        cls, kap, tf, tn = repaired_scalars(y, code_r, r, dot, cn, yn)
        cnt(pop, 'repair ' + cls)
        dx, cx, y2x, tan2 = exact(y, code_r, r)
        if cls == 'zero':
            assert y2x == 0
            st, how = store_tan(tn, table)
            assert float(st) >= 1e-100
        elif cls == 'degenerate':
            st, how = store_tan(tn, table)
            assert float(st) == INF and how == 'escape' and kap == 0.0
            if tan2 is not None and y2x > 0:
                # which test failed; and for the cosine test, is the exact cosine really below 1e-9 (1 + 1e-6)?
                cos2 = dx * dx / (cx * y2x)
                if 1e-30 <= yn <= 1e25 and cos2 >= Fr(1e-9 * (1 + 1e-6)) ** 2:
                    cnt(pop, 'REPAIR degenerate with exact cos >= 1e-9 (1 + 1e-6)')
        else:
            if dx <= 0: cnt(pop, 'REPAIR regular with <o,y> <= 0')
            if below(tn, tan2): cnt(pop, 'REPAIR need < true')
            for tb in ((), table):
                st, how = store_tan(tn, tb)
                if below(st, tan2): cnt(pop, 'REPAIR stored < true')
                if float(st) < tn: cnt(pop, 'REPAIR stored < need')
            with np.errstate(over='ignore', under='ignore'):
                kf = float(f32(kap))
            if not (math.isfinite(kf) and abs(kf) >= 1.1754944e-38): cnt(pop, 'REPAIR regular kappa outside f32 normal range')
            if kap != head_scalars(dot, cn, yn)[2]: cnt(pop, 'REPAIR regular kappa differs from HEAD formula')
            if tan2 is not None and tan2 > 0:
                t = math.sqrt(float(tan2))
                if t > 1e-9:
                    mx(pop, 'repair max need/tan - 1 (tan > 1e-9)', tn / t - 1)
                    C[pop]['repair min need/tan - 1 (tan > 1e-9)'] = min(C[pop].get('repair min need/tan - 1 (tan > 1e-9)', 1.0), tn / t - 1)
            # mutants
            _, _, _, tm = repaired_scalars(y, code_r, r, dot, cn, yn, fused=False)
            if below(tm, tan2): cnt(pop, 'mutant (no fused op): need < true')
            _, _, _, tm = repaired_scalars(y, code_r, r, dot, cn, yn, absterm=False)
            if below(tm, tan2): cnt(pop, 'mutant (no 1e-100): need < true')
            # HEAD's need on the same (row's own) sums, for the cost comparison
            th = head_scalars(dot, cn, yn)[1]
            if th > 1e-3 and tn > 0:
                mx(pop, 'max |repair need / HEAD need - 1| (HEAD need > 1e-3)', abs(tn / th - 1))
                if store_tan(tn, ())[0] != store_tan(th, ())[0]: cnt(pop, 'escape value differs from HEAD (need > 1e-3)')
                if f32(tn) != f32(th): cnt(pop, 'f32(need) differs from HEAD (need > 1e-3)')
                cnt(pop, 'compared with HEAD (need > 1e-3)')


def gauss(m):
    return [float(v) for v in rng.standard_normal(m)]


def code_point(m, D, tries=60):
    """a vector proportional to a decoded vector that the encoder maps to itself (Lloyd iteration)"""
    y = gauss(m)
    for _ in range(tries):
        c = Chooser(m, 1)
        code, dc = c.choose(y, [D] * m, [[D] * m], repaired=True)
        o = [rand_value(code[p], D) for p in range(m)]
        if all(Fr(a) * Fr(o[0]) == Fr(b) * Fr(y[0]) for a, b in zip(y, o)):   # y exactly proportional to o
            return o
        y = o
    return None


TAB = [f32(0.01 * 1.5 ** i) for i in range(15)]        # a plausible fitted table (first value 0.01)
TAB0 = [f32(0.0)] * 15                                  # an uncalibrated table

for it in range(n):
    # 1. generic rows: uniform direction, a part-block first rise then whole-block rises
    if it % 6 == 0:
        m = int(rng.choice([96, 288]))
        sc = 10.0 ** rng.uniform(-3, 2)
        y = [v * sc for v in gauss(m)]
        run('generic (uniform direction)', y, [4] * m, [[1] * 16 + [0] * (m - 16), [1] * m, [2] * m, [4] * m], table=TAB)
    # 2. O3.1 the clamp: coded positions of a part-block rise carry 1e-13..1e-9 of |y|
    m = int(rng.choice([32, 64, 96]))
    y = gauss(m); f = 10.0 ** rng.uniform(-13, -9)
    for p in range(16): y[p] *= f
    run('O3.1 clamp', y, [1] * m, [[1] * 16 + [0] * (m - 16)], table=TAB)
    # 3. O3.2 cancellation: within eps of a code point
    m = int(rng.choice([16, 64, 96])); D = int(rng.choice([4, 6, 8]))
    o = code_point(m, D)
    if o is None:
        cnt('O3.2 near a code point', 'no fixed point found (skipped)')
    else:
        sc = 10.0 ** rng.uniform(-3, 2)
        e = 10.0 ** rng.uniform(-17, -2); g = gauss(m)
        y = [(a + e * b) * sc for a, b in zip(o, g)]
        pop = 'O3.2 near a code point, eps 1e-17..1e-7' if e < 1e-7 else 'O3.2 near a code point, eps 1e-7..1e-2'
        run(pop, y, [D] * m, [[D] * m], table=TAB0)
        # on the code point, by an arbitrary real factor (tan is a rounding of 0), and a few ulps off
        y = [a * sc for a in o]
        run('on a code point times a real factor', y, [D] * m, [[D] * m], table=TAB0)
        for _ in range(int(rng.integers(1, 4))):
            i = int(rng.integers(0, m)); y[i] = math.nextafter(y[i], INF if rng.random() < 0.5 else -INF)
        run('ulps off a code point', y, [D] * m, [[D] * m], table=TAB0)
        # the same at the lower end of the regular range, where squares of the residual underflow
        s2 = 2.0 ** -99 * 4
        y = [a * s2 for a in o]
        i = int(rng.integers(0, m)); y[i] = math.nextafter(y[i], INF)
        run('ulps off a code point, |y| near 1e-30', y, [D] * m, [[D] * m], table=TAB0)
    # 4. O3.3 underflow of |y|^2
    m = 32; sc = 10.0 ** rng.uniform(-300, -165)
    run('O3.3 |y| below 1e-162', [v * sc for v in gauss(m)], [2] * m, [[1] * m, [2] * m], table=TAB)
    # 5. O3.4 stale code: an ordinary row, then a row whose part-block rise's positions are 0 and whose norm is large
    m = 32; rises = [[1] * 16 + [0] * 16, [2] * m]
    ch, cr = Chooser(m, 2), Chooser(m, 2)
    run('row before the stale one', gauss(m), [2] * m, rises, ch, cr, table=TAB)
    y = [0.0] * 16 + [v * 10.0 ** rng.uniform(3.6, 6) for v in gauss(16)]
    run('O3.4 stale code', y, [2] * m, rises, ch, cr, table=TAB)
    # 6. boundary of the cosine test
    m = 48; y = [abs(v) for v in gauss(16)] + gauss(32)
    tail = math.sqrt(sum(Fr(v) ** 2 for v in y[16:])); head = float(sum(Fr(v) for v in y[:16]))
    d = float(rng.choice([-1, 1])) * 10.0 ** rng.uniform(-16, -5)
    f = 1e-9 * (1 + d) * 4.0 * tail / head
    y = [v * f for v in y[:16]] + y[16:]
    run('cos within 1e-16..1e-5 of 1e-9', y, [1] * m, [[1] * 16 + [0] * 32], table=TAB)
    # 7. boundaries of |y|
    m = 32; g = gauss(m); gn = math.sqrt(sum(v * v for v in g))
    for tgt in (1e-30, 1e25):
        d = float(rng.choice([-1, 1])) * 10.0 ** rng.uniform(-16, -5)
        run('|y| within 1e-16..1e-5 of 1e-30 or 1e25', [v / gn * tgt * (1 + d) for v in g], [2] * m, [[1] * m, [2] * m], table=TAB)
    for tgt in (1e-31, 1e-100, 1e-160, 1e-320, 1e26, 1e100, 1e153, 1e160, 1e300):
        with np.errstate(all='ignore'):
            run('|y| far outside [1e-30, 1e25]', [v / gn * tgt for v in g], [2] * m, [[1] * m, [2] * m], table=TAB)
    # 8. zero block, -0, one non-zero coordinate
    if it % 10 == 0:
        run('zero block', [0.0] * 32, [2] * 32, [[1] * 16 + [0] * 16, [2] * 32], table=TAB)
        run('zero block', [-0.0] * 32, [2] * 32, [[1] * 16 + [0] * 16, [2] * 32], table=TAB0)
    z = [0.0] * 32; z[int(rng.integers(0, 32))] = float(rng.choice([-1, 1])) * 10.0 ** rng.uniform(-320, 24)
    run('one non-zero coordinate', z, [2] * 32, [[1] * 16 + [0] * 16, [2] * 32], table=TAB)
    # 9. uncoded positions far below the coded ones: the residual's squares underflow (what + 1e-100 is for)
    c = 2.0 ** -99
    y = [float(rng.choice([-1, 1])) * c * 0.5 for _ in range(16)] + [v * 10.0 ** rng.uniform(-200, -165) for v in gauss(16)]
    run('exact code on 16 positions, the rest 1e-200..1e-165, |y| = 3e-30', y, [1] * 32, [[1] * 16 + [0] * 16], table=TAB0)
    # 10. any code: random depths 0..8 per position, nested rises, outliers, tiny and -0 coordinates
    m = 40; maxd = [int(v) for v in rng.integers(0, 9, m)]
    if max(maxd) == 0: maxd[0] = 3
    r1 = [min(dd, int(rng.integers(0, 3))) for dd in maxd]; r2 = [min(dd, 4) for dd in maxd]
    y = gauss(m)
    for i in rng.integers(0, m, 3): y[int(i)] *= 10.0 ** rng.uniform(1, 6)
    for i in rng.integers(0, m, 4): y[int(i)] *= 1e-300
    y[int(rng.integers(0, m))] = -0.0
    sc = 10.0 ** rng.uniform(-20, 15)
    run('random depths 0..8, outliers, tiny, -0', [v * sc for v in y], maxd, [r1, r2, maxd], table=TAB)
    # 11. 4,096 positions
    if it % 150 == 0:
        m = 4096
        run('4,096 positions', gauss(m), [1] * m, [[1] * 16 + [0] * (m - 16), [1] * m], table=TAB)

tot = {}
for pop in C:
    print(pop)
    for k in sorted(C[pop]):
        v = C[pop][k]
        print('    %-66s %s' % (k, ('%d' % v) if isinstance(v, int) else ('%.3e' % v)))
        if isinstance(v, int): tot[k] = tot.get(k, 0) + v
print('TOTAL')
for k in sorted(tot):
    print('    %-66s %d' % (k, tot[k]))
