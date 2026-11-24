"""Referee's independent check of C2 (the stored scalars), of its two failures of "stored tan >= true tan", and of C3.

Own transcription of the encoder (ref_lib.py; mod.rs:390-445, 1662-1669, 1785-1873) and of cluster_q2w's block norm
(q.rs:727-753 `dot32`, both the AVX-512 and the AVX2 lane layouts, and 766-783).  True values are exact rationals.

Parts:
  A  the track's breaking inputs (hex doubles of t5_scalars.out and of the referee's re-run) through this encoder
  B  rows near a point of the code: the stored tan with an all-zero table (the escape path, except that a computed
     tan of exactly 0 takes the table's first value, 0), by the tightest table a fit could hold
     (first value = fl32-up of tanf (1 + 1e-7)), and by a table whose first value is tau0(n_j)
  C  the clamp: a sub-bit rise whose coded coordinates carry almost nothing
  D  uniform directions at the index's block sizes: |y|, tan, kappa
  E  C3: nd against the exact |Delta_j|
Usage: python3 ref_scalars.py <rows per part> <seed>
"""
import sys
import math
import random
from fractions import Fraction as Fr
from ref_lib import (f32c, mul, add, fma, next_up, rand_choose, enc_ynorm, enc_y, enc_tan, enc_kappa, eta_steps, code_value, roundup_abs, LAMS)

TRACK_INPUTS = {
    't5_scalars.out (16 positions, depth 6)': (6, ['0x1.ff9fcd5f2a754p-13', '-0x1.5fbdd03219654p-9', '0x1.4fc0dea546852p-8', '0x1.17cb564ae8617p-7', '0x1.47c25f35cee43p-7', '0x1.d7a743687a89cp-7', '-0x1.1fc9e93ae4186p-9', '-0x1.77b95d3764703p-7', '0x1.0fccdad2f301bp-8', '-0x1.ff9fc3e7beb32p-13', '0x1.97b35180e16fdp-7', '-0x1.1fc9c7be782a5p-9', '-0x1.ff9dbe54294fdp-13', '-0x1.87b652c48063cp-7', '-0x1.efa2d772b75e2p-8', '-0x1.cfa8caddabf6ep-8']),
}


def tau0(m):
    return math.sqrt(1e7 * (2 * m + 8) * 2.0 ** -53)


def exact(y, cells, maxd, r):
    yx = [Fr(v) for v in y]
    ox = [code_value(cells[p], maxd[p], r[p]) if r[p] > 0 else Fr(0) for p in range(len(y))]
    dot = sum(a * b for a, b in zip(ox, yx))
    cn = sum(a * a for a in ox)
    yn2 = sum(a * a for a in yx)
    return yn2, dot, cn


def one_rise(y, depth, coded=None):
    m = len(y)
    r = [depth if (coded is None or p < coded) else 0 for p in range(m)]
    cells, dc = rand_choose(y, r, [r])
    yn = enc_ynorm(y)
    dot, cn = dc[0]
    yn2x, dotx, cnx = exact(y, cells, r, r)
    return yn, dot, cn, yn2x, dotx, cnx


def tight_table(tneed):
    """the first table value a fit could hold just above tneed; the other 14 above it"""
    v = f32c(tneed)
    if v < tneed:
        v = next_up(v)
    return [v] + [f32c(v * (1.5 + k)) for k in range(14)]


def near_code_point(rng, m, D):
    """v at cell centres of depth D with 2 rms(v) = 1 to within the cells, so that the code of v at scale 2 is v"""
    cells = [rng.randrange(1 << D) for _ in range(m)]
    val = lambda c: (2.0 * c + 1.0) / (1 << D) - 1.0
    target = m / 4.0
    for _ in range(20000):
        s2 = sum(val(c) ** 2 for c in cells)
        if abs(s2 - target) < 0.4 * 2.0 ** (1 - D):
            break
        i = rng.randrange(m)
        v = val(cells[i])
        grow = s2 < target
        step = 1 if (v > 0) == grow else -1
        cells[i] = min((1 << D) - 1, max(0, cells[i] + step))
    return [val(c) for c in cells]


def dot32(a, b, avx512=True):
    """q.rs:727-753 (four 16-lane accumulators) or 423-449 (eight 8-lane); the f64 reductions are taken exactly
    (they are exact to 2^-50 relative, far below what is tested)"""
    n = len(a)
    if avx512:
        acc = [[0.0] * 16 for _ in range(4)]
        i = 0
        while i + 64 <= n:
            for k in range(4):
                for l in range(16):
                    acc[k][l] = fma(a[i + 16 * k + l], b[i + 16 * k + l], acc[k][l])
            i += 64
        while i + 16 <= n:
            for l in range(16):
                acc[0][l] = fma(a[i + l], b[i + l], acc[0][l])
            i += 16
        a4 = [add(add(acc[0][l], acc[1][l]), add(acc[2][l], acc[3][l])) for l in range(16)]
        r = sum(Fr(x) for x in a4)
    else:
        acc = [[0.0] * 8 for _ in range(8)]
        i = 0
        while i + 64 <= n:
            for k in range(8):
                for l in range(8):
                    acc[k][l] = fma(a[i + 8 * k + l], b[i + 8 * k + l], acc[k][l])
            i += 64
        while i + 16 <= n:
            for l in range(8):
                acc[0][l] = fma(a[i + l], b[i + l], acc[0][l])
                acc[1][l] = fma(a[i + 8 + l], b[i + 8 + l], acc[1][l])
            i += 16
        t = [[add(acc[k][l], acc[k + 4][l]) for l in range(8)] for k in range(4)]
        a8 = [add(add(t[0][l], t[1][l]), add(t[2][l], t[3][l])) for l in range(8)]
        r = sum(Fr(x) for x in a8)
    while i < n:
        r += Fr(a[i]) * Fr(b[i])
        i += 1
    return float(r)


if __name__ == "__main__":
    nrows = int(sys.argv[1])
    rng = random.Random(int(sys.argv[2]))
    big_table = [f32c(10.0 ** (-3 + 0.2 * k)) for k in range(15)]

    print("A. the track's breaking inputs, through the referee's encoder (escape path: no table value reaches tneed)")
    for name, (D, hexes) in TRACK_INPUTS.items():
        y = [float.fromhex(h) for h in hexes]
        yn, dot, cn, yn2x, dotx, cnx = one_rise(y, D)
        tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx)
        cosr, tanf, stored, how = enc_tan(dot, cn, yn, [0.0] * 15)
        print(f"   {name}: computed cos - 1 = {cosr - 1:.3e}, tanf = {tanf!r}, stored = {stored!r} ({how}), true tan = {math.sqrt(float(tan2))!r}, "
              f"stored < true: {Fr(stored) ** 2 < tan2}, shortfall {1 - stored / math.sqrt(float(tan2)):.4%}, tau0 = {tau0(len(y)):.2e}")

    print("B. rows within eps of a point of the code (eps 1e-8 .. 1e-2), one rise at depth D")
    T = dict(rows=0, esc_low=0, tight_low=0, tau_tab_low=0, low_above_tau0=0, max_tan_low=0.0, max_tan_abs=(0.0, 0), worst=0.0, tanf0=0, kap_off=0, y_low=0, clamp=0)
    example = None
    for it in range(nrows):
        m = rng.choice([16, 16, 32, 96])
        D = rng.choice([4, 6, 8])
        v = near_code_point(rng, m, D)
        eps = 10.0 ** rng.uniform(-8, -2)
        sc = 10.0 ** rng.uniform(-3, 0)
        y = [(a + eps * rng.gauss(0, 1)) * sc for a in v]
        yn, dot, cn, yn2x, dotx, cnx = one_rise(y, D)
        tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx)
        tt = math.sqrt(float(tan2))
        T['rows'] += 1
        cosr, tanf, esc, how = enc_tan(dot, cn, yn, [0.0] * 15)
        T['clamp'] += cosr < 1e-9
        T['tanf0'] += tanf == 0.0
        tneed = tanf * (1.0 + 1e-7)
        _, _, tight, _ = enc_tan(dot, cn, yn, tight_table(tneed)) if tneed > 0 else (0, 0, next_up(0.0), 0)
        _, _, taut, _ = enc_tan(dot, cn, yn, [f32c(tau0(m) * (1.5 ** k)) for k in range(15)])
        low_e, low_t, low_tau = Fr(esc) ** 2 < tan2, Fr(tight) ** 2 < tan2, Fr(taut) ** 2 < tan2
        T['esc_low'] += low_e
        T['tight_low'] += low_t
        T['tau_tab_low'] += low_tau
        if low_e or low_t:
            T['max_tan_low'] = max(T['max_tan_low'], tt / tau0(m))
            T['max_tan_abs'] = max(T['max_tan_abs'], (tt, m))
            if tt >= tau0(m):
                T['low_above_tau0'] += 1
            sh = 1 - min(esc if low_e else 9e9, tight if low_t else 9e9) / tt
            if sh > T['worst']:
                T['worst'] = sh
                example = (m, D, tt, tanf, esc, tight, [x.hex() for x in y])
        pr = f32c(sc)
        ystep = 40.0
        y0 = math.log2(yn / pr) - 1.0
        yhl0 = [f32c(2.0 ** (x / ystep)) for x in range(16)]
        yhl1 = [f32c(2.0 ** (y0 + 16 * x / ystep)) for x in range(16)]
        ybar, _ = enc_y(yn, pr, [mul(yhl1[c >> 4], yhl0[c & 15]) for c in range(256)], ystep)
        T['y_low'] += Fr(ybar) ** 2 < yn2x
        ks = rng.choice([256.0, 23.0])
        kap64 = yn * yn / max(dot, 1e-300)
        k0 = math.log2(kap64 / ybar) - 3.0 / ks
        kdec, eta, _ = enc_kappa(dot, yn, ybar, [f32c(2.0 ** (k0 + c / ks)) for c in range(256)], ks, 14)
        T['kap_off'] += abs(Fr(kdec) / (yn2x / dotx) - 1) > Fr(eta)
    print(f"   rows {T['rows']}: stored tan below the true one: all-zero table (escape path) {T['esc_low']}, tightest table {T['tight_low']}, table with first value tau0 {T['tau_tab_low']};")
    print(f"   of the failures, with true tan >= tau0(n_j): {T['low_above_tau0']}; largest true tan among failures {T['max_tan_low']:.3e} tau0 (in absolute terms {T['max_tan_abs'][0]:.3e}, at {T['max_tan_abs'][1]} positions); largest shortfall {T['worst']:.3%};")
    print(f"   computed tan exactly 0 (cos rounded to >= 1) in {T['tanf0']} rows; cos clamped below in {T['clamp']}; ybar < |y|: {T['y_low']}; kappa-hat outside eta: {T['kap_off']}")
    if example:
        m, D, tt, tanf, esc, tight, hx = example
        print(f"   worst case: {m} positions, depth {D}: true tan {tt!r}, computed tanf {tanf!r}, stored with an all-zero table {esc!r}, by tightest table {tight!r}")
        print("   y (hex doubles):", hx)

    print("C. the clamp: 16 coded positions (depth 1) carrying 1e-13 .. 1e-9 of |y|, the rest uncoded")
    C = dict(rows=0, clamped=0, low=0, least_ratio=float('inf'))
    for it in range(nrows):
        m = rng.choice([96, 128, 256, 288])
        f = 10.0 ** rng.uniform(-13, -9)
        y = [rng.gauss(0, 1) * f for _ in range(16)] + [rng.gauss(0, 1) for _ in range(m - 16)]
        yn, dot, cn, yn2x, dotx, cnx = one_rise(y, 1, coded=16)
        C['rows'] += 1
        if dotx == 0:
            continue
        tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx)
        cosr, tanf, stored, how = enc_tan(dot, cn, yn, big_table)
        C['clamped'] += cosr < 1e-9
        if Fr(stored) ** 2 < tan2:
            C['low'] += 1
            C['least_ratio'] = min(C['least_ratio'], stored / math.sqrt(float(tan2)))
    print(f"   rows {C['rows']}: cos below 1e-9 in {C['clamped']}; stored tan below the true one in {C['low']}; least stored / true {C['least_ratio']:.3e}")

    print("D. uniform directions, blocks of 96 .. 288, rises at depths 1, 2, 4, 6 and a sub-bit rise (16 positions)")
    Dd = dict(rises=0, y_low=0, t_low=0, k_off=0, min_tan=float('inf'), clamp=0)
    for it in range(max(1, nrows // 10)):
        m = rng.choice([96, 128, 256, 288])
        sc = 10.0 ** rng.uniform(-3, 0)
        y = [rng.gauss(0, 1) * sc / math.sqrt(m) for _ in range(m)]
        deps = [1, 2, 4, 6]
        rises = [[1] * 16 + [0] * (m - 16)] + [[d] * m for d in deps]
        maxd = [6] * m
        cells, dc = rand_choose(y, maxd, rises)
        yn = enc_ynorm(y)
        pr = f32c(sc * 10.0 ** rng.uniform(-0.5, 0.5))
        ystep = rng.uniform(20, 60)
        y0 = math.log2(yn / pr) - rng.uniform(0, 4)
        yhl0 = [f32c(2.0 ** (x / ystep)) for x in range(16)]
        yhl1 = [f32c(2.0 ** (y0 + 16 * x / ystep)) for x in range(16)]
        ybar, _ = enc_y(yn, pr, [mul(yhl1[c >> 4], yhl0[c & 15]) for c in range(256)], ystep)
        for k, r in enumerate(rises):
            yn2x, dotx, cnx = exact(y, cells, maxd, r)
            tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx)
            dot, cn = dc[k]
            cosr, tanf, stored, how = enc_tan(dot, cn, yn, sorted(f32c(math.sqrt(float(tan2)) * 10.0 ** rng.uniform(-0.3, 0.3)) for _ in range(15)))
            Dd['rises'] += 1
            Dd['clamp'] += cosr < 1e-9
            Dd['t_low'] += Fr(stored) ** 2 < tan2
            Dd['min_tan'] = min(Dd['min_tan'], math.sqrt(float(tan2)) / tau0(m))
            ks = rng.choice([256.0, 60.0, 23.0, 12.0])
            kap64 = yn * yn / max(dot, 1e-300)
            k0 = math.log2(kap64 / ybar) - rng.uniform(0, 14) / ks
            kdec, eta, _ = enc_kappa(dot, yn, ybar, [f32c(2.0 ** (k0 + c / ks)) for c in range(256)], ks, 14)
            Dd['k_off'] += abs(Fr(kdec) / (yn2x / dotx) - 1) > Fr(eta)
        Dd['y_low'] += Fr(ybar) ** 2 < sum(Fr(v) ** 2 for v in y)
    print(f"   rises {Dd['rises']}: ybar < |y| {Dd['y_low']}; stored tan < true {Dd['t_low']}; kappa-hat outside eta {Dd['k_off']}; cos clamped {Dd['clamp']}; least true tan {Dd['min_tan']:.1f} tau0")

    print("E. C3: nd (q.rs:782-783) against the exact |Delta_j|, n = 768, dot32 in both lane layouts")
    E = dict(blocks=0, low=0, least=float('inf'), largest=0.0)
    n = 768
    for it in range(max(1, nrows // 25)):
        regime = rng.choice(['generic', 'near', 'near', 'uneven'])
        dt = [f32c(10.0 ** rng.uniform(-1, 1)) for _ in range(n)]
        mv = [rng.gauss(0, 1) * (10.0 ** rng.uniform(-4, 0) if regime == 'uneven' else 0.05) for _ in range(n)]
        al = f32c(rng.choice([-1, 1]) * 10.0 ** rng.uniform(-1, 0.5))
        if regime == 'near':
            rel = 10.0 ** rng.uniform(-9, -1)
            qv = [al * x * (1 + rel * rng.gauss(0, 1)) for x in mv]
        else:
            qv = [rng.gauss(0, 1) * (10.0 ** rng.uniform(-4, 0) if regime == 'uneven' else 0.05) for _ in range(n)]
        perm = list(range(n))
        rng.shuffle(perm)
        b0 = rng.choice([0, 96, 224, 480])
        nb = {0: 96, 96: 128, 224: 256, 480: 288}[b0]
        block = perm[b0:b0 + nb]
        mv32 = [f32c(x) for x in mv]
        qdt2 = [0.0] * n
        for c in block:
            qdt2[c] = f32c(qv[c] * (dt[c]) ** 2)                      # (qv * (dt as f64).powi(2)) as f32
        qvt = [qv[c] * dt[c] for c in block]
        mvt = [mv[c] * dt[c] for c in block]
        a2 = 0.0
        for x in qvt:
            a2 += x * x
        b2 = 0.0
        for x in mvt:
            b2 += x * x
        true2 = sum((Fr(x) - Fr(al) * Fr(z)) ** 2 for x, z in zip(qvt, mvt))
        for avx512 in (True, False):
            ab = dot32(mv32, qdt2, avx512)
            e = max(float(n // 64 + 8), 70.0) * 2.0 ** -24
            a = al
            v = a2 - 2.0 * a * ab + a * a * b2 + 2.0 * abs(a) * e * math.sqrt(a2 * b2)
            nd = f32c(math.sqrt(max(v, 0.0) + 1e-12 * a2) * (1.0 + 1e-7))
            E['blocks'] += 1
            if Fr(nd) ** 2 < true2:
                E['low'] += 1
            if true2 > 0:
                ratio = nd / math.sqrt(float(true2))
                E['least'] = min(E['least'], ratio - 1)
                E['largest'] = max(E['largest'], ratio)
    print(f"   blocks {E['blocks']}: nd < |Delta_j| in {E['low']}; least nd / |Delta_j| - 1 = {E['least']:.3e}; largest nd / |Delta_j| = {E['largest']:.3e}")
