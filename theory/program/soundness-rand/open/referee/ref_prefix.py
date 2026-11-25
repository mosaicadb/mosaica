"""Referee's check of O6: the f32 deterministic prefix with combined tables (kern.rs:840-874 group_tab, 33-94
build_lut for the centre, 877-893 centre_tab, 952-1042 combine_lut; q.rs:1701 edet, 1926-1928 pv, 1940 adet).
Own transcription from the Rust.  f32 +, -, x, / are done in f64 and rounded once to f32 (double rounding is
innocuous for these: 53 >= 2*24 + 2); a fused operation is evaluated exactly and rounded once.
Checked per row, exactly:  |adet - s_hat| <= edet.
Checked per configuration: the proof's ledger (Steps 1-3 of O6) with the actual numbers:
   need = sum over levels of [Step 1's bound on |X - L|] + 6u (sum T + |alpha| sum s^m + err)  <=  edet (the f32 sum),
and the two inequalities of Step 2 per (row, level).  Field tables: both signs / one sign / one sign and nearly
constant (the step is then tiny and the float terms, not the grid, dominate the allowance)."""
import sys, math
import numpy as np
from fractions import Fraction as Fr

U = 1.0 / 16777216.0
f32 = np.float32


def r32(x):
    return float(f32(x))


def rnd32(x):
    """a rational rounded to the nearest f32, ties to even (normal range)"""
    if x == 0:
        return 0.0
    s = -1 if x < 0 else 1
    x = abs(x)
    e = x.numerator.bit_length() - x.denominator.bit_length()
    if Fr(2) ** e > x:
        e -= 1
    e -= 23
    q = x / Fr(2) ** e
    n = q.numerator // q.denominator
    rem = q - n
    if rem > Fr(1, 2) or (rem == Fr(1, 2) and n % 2 == 1):
        n += 1
    return s * float(Fr(n) * Fr(2) ** e)


def fma32(a, b, c):
    return rnd32(Fr(a) * Fr(b) + Fr(c))


def cvt(x):
    return int(round(x))        # round half to even, as _mm512_cvtps_epi32 in the default mode


KINDS = [((4, 0),), ((2, 0), (2, 2)), ((2, 0), (1, 2), (1, 3)), ((1, 0), (1, 1), (1, 2), (1, 3))]


def make_level(rng, nu, regime):
    """units: list of fields (E16: the field's f32 value for each of the unit's 16 codes, lo, hi)"""
    units = []
    for _ in range(nu):
        kind = KINDS[int(rng.integers(0, 4))]
        fields = []
        for (b, o) in kind:
            if regime == 'both':
                vals = rng.uniform(-1, 1, 1 << b) * 10.0 ** rng.uniform(-1, 0.5)
            elif regime == 'one':
                vals = rng.uniform(0.05, 1, 1 << b) * 10.0 ** rng.uniform(-1, 0.5) * (1 if rng.random() < 0.5 else -1)
            elif regime == 'flat':
                vals = (1 + 10.0 ** rng.uniform(-6, -3) * rng.uniform(-1, 1, 1 << b)) * 10.0 ** rng.uniform(-1, 0.5) * (1 if rng.random() < 0.5 else -1)
            else:
                r = ['both', 'one', 'flat'][int(rng.integers(0, 3))]
                return make_level(rng, nu, r) if False else None
            vals = [r32(v) for v in vals]
            E16 = [vals[(c >> o) & ((1 << b) - 1)] for c in range(16)]
            fields.append((E16, min(vals), max(vals)))
        units.append(fields)
    return units


def make_level_mixed(rng, nu):
    units = []
    for _ in range(nu):
        units += make_level(rng, 1, ['both', 'one', 'flat'][int(rng.integers(0, 3))])
    return units


def group_tab(wq, units):
    """returns Tq (per unit 16 f32), tmin, tmax, gt.err (f64), and s_u per unit (f64)"""
    T, s = [], []
    sabs = 0.0
    for fields, w in zip(units, wq):
        t = [0.0] * 16
        su = 0.0
        for (E16, lo, hi), wf in zip(fields, w):
            t = [fma32(wf, E16[c], t[c]) for c in range(16)]
            su += abs(wf) * max(abs(hi), abs(lo))
        T.append(t); s.append(su); sabs += su
    return T, 8.0 * U * sabs * (1.0 + 1e-6), s


def build_lut(wm, units):
    """the centre's own 16-bit tables: (th per unit, scale f32, off f32, err f32, s^m per unit)"""
    tabs, sm_u = [], []
    rmax = 0.0; sabs = 0.0; off = 0.0
    for fields, w in zip(units, wm):
        t = [0.0] * 16
        sa = lo = hi = 0.0
        su = 0.0
        for (E16, el, eh), wf in zip(fields, w):
            t = [fma32(wf, E16[c], t[c]) for c in range(16)]
            a, b = r32(wf * el), r32(wf * eh)
            lo = r32(lo + min(a, b)); hi = r32(hi + max(a, b))
            sa = r32(sa + r32(abs(wf) * max(abs(eh), abs(el))))
            su += abs(wf) * max(abs(eh), abs(el))
        rmax = max(rmax, r32(hi - lo))
        sabs += sa; off += lo
        tabs.append([r32(v - lo) for v in t]); sm_u.append(su)
    nu = len(units)
    scale = r32(rmax / 65535.0) if rmax > 0 else r32(1e-30)
    inv = r32(1.0 / scale)
    th = [[min(max(cvt(r32(v * inv)), 0), 65535) for v in t] for t in tabs]
    err = nu * scale * 0.5 * (1.0 + 1e-6) + (48.0 + 2.0 * nu) * U * sabs + 1e-30
    return th, scale, r32(off), r32(err), sm_u


def combine(Tq, gerr, ct, alpha):
    th, sm, coff, cerr, _ = ct
    nu = len(Tq)
    am = r32(alpha * sm)
    V, los, his = [], [], []
    rmax = 0.0
    for u in range(nu):
        v = [rnd32(Fr(Tq[u][c]) - Fr(th[u][c]) * Fr(am)) for c in range(16)]
        V.append(v); los.append(min(v)); his.append(max(v))
        rmax = max(rmax, r32(his[u] - los[u]))
    sc = max(r32(rmax / 65533.0), r32(1e-30))
    inv = r32(1.0 / sc)
    asm = abs(alpha * sm)
    off = 0.0; ey = 0.0
    Q, Tm, Mm, thmax = [], [], [], []
    for u in range(nu):
        lo, hi = los[u], his[u]
        off += lo
        T_u = max(abs(min(Tq[u])), abs(max(Tq[u])))
        M_u = max(abs(lo), abs(hi))
        mag = (T_u + asm * max(th[u]) + M_u) / sc
        ey += 4.0 * U * mag + 3.0 * U * 65536.0
        Q.append([min(max(cvt(r32(r32(v - lo) * inv)), 0), 65535) for v in V[u]])
        Tm.append(T_u); Mm.append(M_u); thmax.append(max(th[u]))
    off -= alpha * coff
    err = gerr + abs(alpha) * cerr + sc * (nu * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * U * abs(off) + 1e-30
    return dict(Q=Q, sc=sc, off64=off, off=r32(off), err64=err, err=r32(err), T=Tm, M=Mm, thmax=thmax, asm=asm)


def run(regime, wreg, rng, stats, rows=24, levels=6):
    alpha = r32(rng.uniform(0.2, 1.5) * (1 if rng.random() < 0.8 else -1))
    L = []
    for l in range(levels):
        nu = int(rng.choice([4, 8, 16]))
        units = make_level_mixed(rng, nu) if regime == 'mixed' else make_level(rng, nu, regime)
        wm = [[r32(rng.standard_normal() * 0.3) for _ in f] for f in units]
        if wreg == 'generic':
            wq = [[r32(rng.standard_normal() * 0.3) for _ in f] for f in units]
        elif wreg == 'near':      # the group's weights within 1e-6..1e-1 of alpha times the centre's: the combined values cancel
            e = 10.0 ** rng.uniform(-6, -1)
            wq = [[r32(alpha * w * (1 + e * rng.standard_normal())) for w in f] for f in wm]
        else:                     # the centre's weights 1e-6 of the group's, the group's of one sign
            wq = [[r32(abs(rng.standard_normal()) * 0.3 + 0.01) for _ in f] for f in units]
            wm = [[r32(w * 1e-6 * rng.standard_normal()) for w in f] for f in wq]
        Tq, gerr, s = group_tab(wq, units)
        ct = build_lut(wm, units)
        cb = combine(Tq, gerr, ct, alpha)
        # exact ideal entries
        Lq = [[sum(Fr(wf) * Fr(E16[c]) for (E16, _, _), wf in zip(f, w)) for c in range(16)] for f, w in zip(units, wq)]
        Lm = [[sum(Fr(wf) * Fr(E16[c]) for (E16, _, _), wf in zip(f, w)) for c in range(16)] for f, w in zip(units, wm)]
        Lc = [[Lq[u][c] - Fr(alpha) * Lm[u][c] for c in range(16)] for u in range(nu)]
        # Step 3's premise T_u <= s_u (1 + 4u)
        for u in range(nu):
            if cb['T'][u] > s[u] * (1 + 4 * U):
                stats['T_u > s_u (1 + 4u)'] += 1
        sm, cerr = ct[1], ct[3]
        ssum, smsum, Tsum = sum(s), sum(ct[4]), sum(cb['T'])
        step1 = (4 * U * ssum + sum(U * (cb['M'][u] + cb['asm'] * cb['thmax'][u]) for u in range(nu)) + 3 * U * 65533 * cb['sc'] * nu + nu * cb['sc'] / 2
                 + U * abs(cb['off64']) + abs(alpha) * (nu * sm / 2 + 15 * U * smsum))
        cap = Tsum + 4 * U * ssum + abs(alpha) * smsum + cb['err64']
        need = step1 + 6 * U * cap
        L.append(dict(nu=nu, cb=cb, Lc=Lc, step1=step1, cap=cap, need=need, ssum=ssum, grid=nu * cb['sc'] / 2 + abs(alpha) * nu * sm / 2))
    # edet as the code accumulates it (f32)
    edet = 0.0
    for lv in L:
        edet = r32(edet + lv['cb']['err'])
    need = sum(lv['need'] for lv in L)
    stats['configurations'] += 1
    if need > edet:
        stats['ledger: need > edet'] += 1
    spare = (edet - need) / (U * sum(lv['ssum'] for lv in L))
    stats['smallest (edet - need) / (u sum s_u)'] = min(stats['smallest (edet - need) / (u sum s_u)'], spare)
    grid = sum(lv['grid'] for lv in L)      # the combined table's and the centre's grid terms
    floaty = grid < 0.05 * edet
    stats['configurations where the grid terms are < 5% of edet'] += floaty
    for r in range(rows):
        adet = 0.0; ideal = Fr(0); sumX = Fr(0); sumabsX = Fr(0)
        mode = r % 4
        for lv in L:
            cb, nu = lv['cb'], lv['nu']
            if mode == 0:
                codes = [int(c) for c in rng.integers(0, 16, nu)]
            elif mode == 1:   # each unit's largest ideal entry: the partial sums grow
                codes = [max(range(16), key=lambda c: lv['Lc'][u][c]) for u in range(nu)]
            elif mode == 2:
                codes = [min(range(16), key=lambda c: lv['Lc'][u][c]) for u in range(nu)]
            else:             # the entry with the largest table error, in the sign of the level's parity
                codes = [max(range(16), key=lambda c: abs(Fr(cb['sc']) * cb['Q'][u][c] - lv['Lc'][u][c])) for u in range(nu)]
            S = sum(cb['Q'][u][codes[u]] for u in range(nu))
            assert S < 1 << 24
            pv = fma32(float(S), cb['sc'], cb['off'])
            adet = r32(adet + pv)
            Lv = sum(lv['Lc'][u][codes[u]] for u in range(nu))
            X = Fr(cb['sc']) * S + Fr(cb['off'])
            ideal += Lv; sumX += X; sumabsX += abs(X)
            stats['(row, level)'] += 1
            if abs(X - Lv) > Fr(lv['step1']) * (1 + Fr(1, 10 ** 6)):
                stats['Step 1: |X - L| above its bound'] += 1
            if abs(X) > Fr(lv['cap']):
                stats['Step 2: |X| above sum T + 4u sum s + |alpha| sum s^m + err'] += 1
        stats['rows'] += 1
        d = abs(Fr(adet) - ideal)
        if d > Fr(edet):
            stats['VIOLATIONS |adet - s_hat| > edet'] += 1
        ratio = float(d / Fr(edet))
        stats['largest |adet - s_hat| / edet'] = max(stats['largest |adet - s_hat| / edet'], ratio)
        if floaty:
            stats['largest |adet - s_hat| / edet, grid terms < 5% of edet'] = max(stats['largest |adet - s_hat| / edet, grid terms < 5% of edet'], ratio)
        acc = abs(Fr(adet) - sumX)
        if acc > 6 * Fr(U) * sumabsX:
            stats['Step 2: accumulation above 6u sum |X|'] += 1
        if sumabsX > 0:
            stats['largest accumulation / (6u sum |X|)'] = max(stats['largest accumulation / (6u sum |X|)'], float(acc / (6 * Fr(U) * sumabsX)))


if __name__ == "__main__":
    ncfg = int(sys.argv[1]); rng = np.random.default_rng(int(sys.argv[2]))
    assert rnd32(Fr(1) + Fr(1, 2 ** 24)) == 1.0 and rnd32(Fr(1) + Fr(3, 2 ** 24)) == 1.0 + 2.0 ** -22 and rnd32(Fr(1, 3)) == r32(1 / 3)
    keys = ['configurations', 'configurations where the grid terms are < 5% of edet', 'rows', '(row, level)', 'VIOLATIONS |adet - s_hat| > edet', 'ledger: need > edet', 'T_u > s_u (1 + 4u)',
            'Step 1: |X - L| above its bound', 'Step 2: |X| above sum T + 4u sum s + |alpha| sum s^m + err', 'Step 2: accumulation above 6u sum |X|']
    fl = ['largest |adet - s_hat| / edet', 'largest |adet - s_hat| / edet, grid terms < 5% of edet', 'largest accumulation / (6u sum |X|)']
    for regime in ('both', 'one', 'flat', 'mixed'):
        for wreg in ('generic', 'near', 'group'):
            stats = {k: 0 for k in keys}
            stats.update({k: 0.0 for k in fl}); stats['smallest (edet - need) / (u sum s_u)'] = float('inf')
            for _ in range(ncfg):
                run(regime, wreg, rng, stats)
            print('field tables %-6s weights %-8s' % (regime, wreg), ' '.join('%s=%s' % (k, stats[k]) for k in keys))
            print('      ', ' '.join('%s=%.4g' % (k, stats[k]) for k in fl + ['smallest (edet - need) / (u sum s_u)']))
