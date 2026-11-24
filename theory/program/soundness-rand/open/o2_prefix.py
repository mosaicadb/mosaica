"""O6: the f32 deterministic prefix with combined tables (the k-NN refiner's path), with field tables of one sign.

Claim tested (O6): |adet - s_det| <= edet for the f32 path (q.rs:1926, 1940, 1701) with combined tables
(kern.rs:952-1042), whatever the signs of the fields' tables.  s_det is the sum, in exact rationals, of the ideal
entries (those of the real weights wq - al wm on the f32 wq, wm) that the row looks up.

The emulation of build_lut, group_tab, combine_lut and of the accumulation is t3_prefix.py's, imported unchanged.
What differs: the field tables and the rows.
  tables  'either'   t3_prefix.py's: every field's table has entries of both signs
          'one'      every field's 2^nb values are positive (or all negative): the property CLAIMS.md C5 (b) needed fails
          'mixed'    each field one-signed with probability 1/2
  rows    random codes; per unit the entry whose table error is largest upward / downward; the entry of largest ideal
          value in every level (partial sums grow: the accumulation's worst case) and of smallest; alternating by level
Six levels of 8, 8, 8, 8, 16, 16 units (NDL_MAX = 6, mod.rs:224).
Usage: python3 o2_prefix.py <configs> <seed>
"""
import sys, os
import numpy as np
from fractions import Fraction as Fr
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from flib import f32, f64, U, fma32, F
from t3_prefix import build_lut, group_tab, combine_lut


def make_units(rng, nu, ncoord, signs):
    units = []
    for _ in range(nu):
        kind = rng.choice(['4', '22', '211', '1111'], p=[0.2, 0.2, 0.2, 0.4])
        nbs = {'4': [4], '22': [2, 2], '211': [2, 1, 1], '1111': [1, 1, 1, 1]}[kind]
        fs, off = [], 0
        for nb in nbs:
            one = signs == 'one' or (signs == 'mixed' and rng.random() < 0.5)
            if one:
                lo = 10.0 ** rng.uniform(-2, 0.3)
                vals = np.sort(rng.uniform(lo, 3.4, 1 << nb)).astype(f32)
                if rng.random() < 0.5:
                    vals = (-vals[::-1]).astype(f32)
            elif nb == 1:
                dl = f32(rng.uniform(0.05, 0.9))
                vals = np.array([-dl, dl], f32)
            else:
                vals = np.clip(np.sort(rng.standard_normal(1 << nb) * 1.2), -3.4, 3.4).astype(f32)
            e16 = np.array([vals[(c >> off) & ((1 << nb) - 1)] for c in range(16)], f32)
            fs.append((int(rng.integers(0, ncoord)), e16, e16.min(), e16.max()))
            off += nb
        units.append(fs)
    return units


def run_config(rng, signs, N=48):
    ncoord = 96
    sizes = [8, 8, 8, 8, 16, 16]
    levels = [make_units(rng, nu, ncoord, signs) for nu in sizes]
    al = f32(rng.choice([-1, 1]) * 10.0 ** rng.uniform(-1.5, 0.7))
    regime = rng.choice(['generic', 'near', 'group'])
    wm = (rng.standard_normal(ncoord) * 10.0 ** rng.uniform(-2, 0.5)).astype(f32)
    if regime == 'near':
        wq = (float(al) * wm.astype(f64) * (1 + 10.0 ** rng.uniform(-6, -1) * rng.standard_normal(ncoord))).astype(f32)
    elif regime == 'group':     # the group's side dominates: the centre's allowance gives no room
        wq = (rng.standard_normal(ncoord) * 10.0 ** rng.uniform(-1, 0.5)).astype(f32)
        wm = (wm * f32(1e-6)).astype(f32)
        if rng.random() < 0.5:
            wq = np.abs(wq).astype(f32)   # with one-signed tables every entry of every unit then has one sign
    else:
        wq = (rng.standard_normal(ncoord) * 10.0 ** rng.uniform(-2, 0.5)).astype(f32)
    wref = [F(wq[c]) - F(al) * F(wm[c]) for c in range(ncoord)]
    gts = [group_tab(wq, units) for units in levels]
    cts = [build_lut(wm, units, None) for units in levels]
    adet = np.zeros(N, f32)
    edet = f32(0)
    sref = [Fr(0)] * N
    xsum = [Fr(0)] * N        # sum over levels of X_l = scale S + off, exact
    xabs = [Fr(0)] * N        # sum over levels of |X_l|
    xbad = 0                  # rows and levels with |X_l| > sum_u T_u + |al| sabs_m + err   (step (ii) of the proof)
    for li, units in enumerate(levels):
        lut = combine_lut(gts[li], cts[li], al, None)
        S = np.zeros(N, np.int64)
        for u, fs in enumerate(units):
            tau = [sum(wref[wi] * F(e16[c]) for (wi, e16, el, eh) in fs) for c in range(16)]
            tauf = np.array([float(x) for x in tau])
            e16s = float(lut['scale']) * lut['th'][u] - tauf
            codes = rng.integers(0, 16, N)
            q = N // 8
            codes[q:2 * q] = int(np.argmax(e16s))
            codes[2 * q:3 * q] = int(np.argmin(e16s))
            codes[3 * q:4 * q] = int(np.argmax(tauf))
            codes[4 * q:5 * q] = int(np.argmin(tauf))
            codes[5 * q:6 * q] = int(np.argmax(tauf)) if li % 2 == 0 else int(np.argmin(tauf))
            codes[6 * q:7 * q] = int(np.argmax(np.abs(tauf)))
            S += lut['th'][u][codes]
            for i in range(N):
                sref[i] = sref[i] + tau[int(codes[i])]
        tsum = sum(float(max(abs(gts[li]['tmin'][u]), abs(gts[li]['tmax'][u]))) for u in range(len(units)))
        sabs_m = sum(abs(float(wm[wi])) * float(max(abs(eh), abs(el))) for fs in units for (wi, e16, el, eh) in fs)
        cap = Fr(tsum) + abs(F(al)) * Fr(sabs_m) + F(lut['err'])
        for i in range(N):
            x = F(lut['scale']) * int(S[i]) + F(lut['off'])
            xsum[i] += x
            xabs[i] += abs(x)
            xbad += abs(x) > cap
        pv = fma32(S.astype(f32), np.full(N, lut['scale'], f32), np.full(N, lut['off'], f32))
        adet = (adet + pv).astype(f32)
        edet = f32(edet + lut['err'])
    viol, worst, wacc = 0, 0.0, 0.0
    for i in range(N):
        d = abs(F(adet[i]) - sref[i])
        viol += d > F(edet)
        worst = max(worst, float(d) / float(edet))
        if xabs[i] > 0:      # step (i): the rounding of pv and the accumulation, against 6 u sum_l |X_l|
            wacc = max(wacc, float(abs(F(adet[i]) - xsum[i]) / (6 * Fr(U) * xabs[i])))
    return str(regime), N, viol, worst, wacc, xbad


def shipped_tables():
    """The sign property on the tables the fit ships (crates/liminal/src/tree_tables.json, read by fit.rs:729-740):
    the field of a tree move from depth a to depth b is cent_b[i] - cent_a[i >> (b - a)] (mod.rs:820), in f32."""
    import json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'crates', 'liminal', 'src', 'tree_tables.json')
    c = json.load(open(p))['tree_cent']
    cent = {0: [f32(0)]}
    for b in (1, 2, 4):
        cent[b] = [f32(x) for x in c[b][:1 << b]]
    print("the shipped tree tables (tree_tables.json), field tables of the moves between depths 0, 1, 2, 4:")
    for a, b in ((0, 1), (0, 2), (0, 4), (1, 2), (1, 4), (2, 4)):
        e = [float(f32(cent[b][i] - cent[a][i >> (b - a)])) for i in range(1 << b)]
        print(f"   {a} -> {b}: smallest {min(e):+.4f}, largest {max(e):+.4f}, entries of both signs: {min(e) <= 0 <= max(e)}")


if __name__ == "__main__":
    shipped_tables()
    ncfg = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    tot = {}
    for _ in range(ncfg):
        for signs in ('either', 'one', 'mixed'):
            reg, n, v, w, wa, xb = run_config(rng, signs)
            a = tot.setdefault((signs, reg), [0, 0, 0.0, 0.0, 0])
            a[0] += n
            a[1] += v
            a[2] = max(a[2], w)
            a[3] = max(a[3], wa)
            a[4] += xb
    print("combined tables, f32 deterministic levels")
    print("field tables  regime     rows   violations   largest |adet - s_det| / edet   largest |adet - sum X_l| / (6 u sum |X_l|)   (row, level) with |X_l| above its cap")
    for k in sorted(tot):
        print(f"{k[0]:8s}      {k[1]:8s} {tot[k][0]:7d} {tot[k][1]:8d}        {tot[k][2]:.4f}                          {tot[k][3]:.4f}                                   {tot[k][4]:d}")
    print("total rows", sum(v[0] for v in tot.values()), "violations", sum(v[1] for v in tot.values()))
