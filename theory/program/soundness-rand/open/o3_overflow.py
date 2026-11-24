"""O7: overflow of the estimate at a randomised level (rand_half, q.rs:1395-1497; the formulas of CLAIMS.md C0).

One row, up to four coded blocks, evaluated in f32 (numpy float32, flib.fma32) exactly as C0 lists:
    eb_j = fl(kap_j aj_j);  e = c0 + sum eb_j;  hpar = h0 + sum (dk_j |eb_j| + kap_j ekw_j)   (fused)
    ab_j = fl(fl(fl(yh_j th_j)(1 + 2^-20)) nd_j);  var = sum fl(fl(ab_j^2) inb_j)
    hh = fl(fl(csgl sqrt(var) + hpar)(1 + 2^-20));  lb = fl(e - hh);  ub = fl(e + fl(hh dial))
A bound decides whatever the threshold when lb = +inf (in) or ub = -inf (out): a 'decision at overflow'.

Stored scalars of a block with true |y|, cos(phi), |o| (and so kappa = |y| / (|o| cos), tan = sqrt(1 - cos^2) / cos):
  HEAD    kap = fl32(kappa (1 + eta)),  th = fl32(min(tan, 1e9) (1 + 1e-7))            (the clamp of mod.rs:1829)
  repair  regular (cos >= 1e-9, 1e-30 <= |y| <= 1e25): kap as HEAD, th = the first table value >= tneed, else the
          escape roundup_abs(tneed, 20, -40) (at least 2^-40), tneed = tan (1 + 1e-7) + 1e-100;  else kap = 0, th = +inf.
          Three tables: none (every tan an escape), a fitted one (first value 0.01), one with entries below 2^-40.
          (The first version of this script stored fl32(tan (1 + 1e-7)), which is 0 on a code point and which the
          encoder cannot store; Claim O7 (d) as first written rested on it and is withdrawn.  Kept as rule 'zero'.)
aj = A* + (table error within E),  A* = rho |o| |Delta|,  |rho| <= 1;  ekw = E (1 + dk).

Part 1: three constructed rows.  Part 2: random rows over 29 decades of |y| and of |Delta|, about half of them with cos(phi) chosen so
that kappa A* lies between 1e36 and 5e38, a fifth on a code point with |y||Delta| between 1e36 and 5e38; every decision at overflow is checked against the necessary conditions of Claim O7.
Usage: python3 o3_overflow.py <rows> <seed>
"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from flib import f32, fma32, ONE6, U

np.seterr(all='ignore')
M0 = 2.0 ** 128 * (1 - 2.0 ** -25)      # a real number below M0 in magnitude rounds to a finite f32
INF = float('inf')


def rand_half(c0, h0, blocks, csgl=f32(7.0), dial=f32(1.0)):
    e, hpar, var = f32(c0), f32(h0), f32(0)
    ebs = []
    for (yh, th, kap, aj, nd, dk, ekw, inb) in blocks:
        ab = f32(f32(f32(f32(yh) * f32(th)) * ONE6) * f32(nd))
        v = f32(f32(ab * ab) * f32(inb))
        eb = f32(f32(kap) * f32(aj))
        ebs.append(float(eb))
        e = f32(e + eb)
        hpar = fma32(f32(dk), np.abs(eb), hpar).reshape(())[()]
        hpar = fma32(f32(kap), f32(ekw), hpar).reshape(())[()]
        var = f32(var + v)
    sdv = np.sqrt(var)
    hh = f32(fma32(csgl, sdv, hpar).reshape(())[()] * ONE6)
    return float(f32(e - hh)), float(f32(e + f32(hh * dial))), float(e), float(hh), ebs


FLOOR = 2.0 ** -40
FITTED = [0.01 * 1.6 ** i for i in range(15)]                 # a fitted table: first value 0.01 (the referee measured 28 tau0 and more)
HOSTILE = [10.0 ** e for e in (-30, -25, -22, -20, -19, -18, -15, -12, -9, -6, -4, -3, -2, -1, 0)]   # entries below 2^-40


def escape(need):
    """mod.rs:1845-1848 with roundup_abs(need, 20, -40) (mod.rs:1662-1669): never below 2^-40"""
    if need == INF:
        return f32(INF)
    lv = math.log2(max(need, FLOOR))
    r = 2.0 ** (math.ceil(lv * 20.0) / 20.0)
    while r < need:
        r *= 2.0 ** (1.0 / 20.0)
    v = f32(r)
    while float(v) < need:
        v = f32(v * f32(1.0 + 2e-7))
    return v


def stored(yn, cos, on, eta, rule):
    """rule: 'head' | 'repair' (no table: every tan an escape) | 'fitted' | 'hostile' (the repair with that table)
    | 'zero' (the repair's kappa with a stored tan of exactly 0, which the encoder cannot store: the first version of
    this script, kept to show what Claim O7 (d) rested on)"""
    kappa = yn / (on * cos) if cos > 0 else INF
    tan = math.sqrt(max(1 - cos * cos, 0.0)) / cos if cos > 0 else INF
    if rule == 'head':
        return f32(min(kappa * (1 + eta), 1e308)), f32(min(tan, 1e9) * (1 + 1e-7))
    if not (cos >= 1e-9 and 1e-30 <= yn <= 1e25):
        return f32(0.0), f32(INF)
    if rule == 'zero':
        return f32(kappa * (1 + eta)), f32(tan * (1 + 1e-7))
    need = tan * (1 + 1e-7) + 1e-100
    tab = {'repair': [], 'fitted': FITTED, 'hostile': HOSTILE}[rule]
    t = next((f32(x) for x in tab if float(f32(x)) >= need), None)
    return f32(kappa * (1 + eta)), (t if t is not None else escape(need))


def block(yn, dn, cos, on, rho, eta, erel, rule, m=288, nd_zero=False):
    """erel: E as a multiple of |Delta| (the table's and the weights' allowance per unit of kappa)"""
    kap, th = stored(yn, cos, on, eta, rule)
    E = erel * dn
    aj = f32(rho * on * dn + E * 0.9 * (1 if rho >= 0 else -1))
    dk = f32(abs(eta) / (1 - abs(eta)) + 1e-6 + 16 * U)
    return (f32(yn * (1 + 1e-7)), th, kap, aj, f32(0.0) if nd_zero else f32(dn * (1 + 1e-7)), dk, f32(E * (1 + float(dk))), f32(1.0 / (m - 1)))


if __name__ == "__main__":
    n = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    print("Part 1: constructed rows (c0 = 0.3, h0 = 1e-5, two coded blocks, |y| = |Delta| = 1, |o| = 2, eta = 0)")
    for name, cos, rho in (("cos = 4e-39, A* > 0", 4e-39, 0.9), ("cos = 4e-39, A* < 0", 4e-39, -0.9), ("cos = 1e-12", 1e-12, 0.9), ("cos = 1e-50 (kappa overflows f32)", 1e-50, 0.9)):
        for rule in ('head', 'repair'):
            bl = [block(1.0, 1.0, cos, 2.0, rho, 0.0, 1e-6, rule) for _ in range(2)]
            lb, ub, e, hh, ebs = rand_half(0.3, 1e-5, bl)
            print(f"   {name:34s} {rule:6s}: eb = {ebs[0]:.3e}, e = {e:.3e}, hh = {hh:.3e}, lb = {lb}, ub = {ub}   {'DECISION AT OVERFLOW' if lb == INF or ub == -INF else 'no decision forced'}")
    bl = [block(1.0, 1.0, 4e-39, 2.0, 0.9, 0.0, 1e-6, 'repair', nd_zero=True) for _ in range(2)]
    lb, ub, e, hh, ebs = rand_half(0.3, 1e-5, bl)
    print(f"   repair, the query's block norm 0 (nd = 0): lb = {lb}, ub = {ub}: neither compare holds for a NaN")
    bl = [block(1.0, 1.0, 4e-39, 2.0, 0.9, 0.0, 1e-6, 'head')]
    lb, ub, e, hh, ebs = rand_half(0.3, 1e-5, bl)
    print(f"   HEAD, one block alone, eb = {ebs[0]:.4e}: e = {e:.4e}, lb = {lb}: one block cannot overflow e unless |c0| >= 2^103")
    bl = [block(3e14, 3e14, 0.9, 2.0, 0.9, 0.0, 1e-6, 'repair') for _ in range(4)]
    lb, ub, e, hh, ebs = rand_half(0.3, 1e-5, bl)
    print(f"   repair, regular rows of magnitude |y||Delta| = 9e28, cos = 0.9, four blocks: eb = {ebs[0]:.3e}, e = {e}, hh = {hh}, lb = {lb}")
    print("   four regular blocks on a code point (tan = 0), |y| = 1e25, |Delta| = 1e13 (|y||Delta| = 1e38), by what is stored for tan:")
    for rule, what in (('zero', 'tan = 0 (cannot be stored)'), ('repair', 'the escape'), ('fitted', 'a fitted table'), ('hostile', 'a table with entries below 2^-40')):
        bl = [block(1e25, 1e13, 1.0, 16.0, 1.0, 0.0, 1e-9, rule, m=4096) for _ in range(4)]
        lb, ub, e, hh, ebs = rand_half(0.3, 1e-5, bl)
        print(f"      {what:34s}: stored tan = {float(bl[0][1]):.3e}, eb = {ebs[0]:.3e}, e = {e}, hh = {hh:.3e}, lb = {lb}   {'DECISION AT OVERFLOW' if lb == INF else 'no decision'}")
    # the largest ybar Dbar with a finite half-width at tbar = 2^-40
    for prod in (1.9e31, 2.0e31, 2.1e31):
        bl = [block(1e25, prod / 1e25, 1.0, 16.0, 1.0, 0.0, 1e-9, 'repair', m=4096)]
        print(f"      one block, stored tan 2^-40, |y||Delta| = {prod:.1e}: hh = {rand_half(0.3, 1e-5, bl)[3]:.3e}")

    print("Part 2: random rows")
    RULES = ('head', 'repair', 'fitted', 'hostile', 'zero')
    tot = {r: dict(rows=0, dec=0, dec_two=0, cond_bad=0, small_dec=0, ref_dec=0, nan=0, cosmax=0.0, magmin=INF) for r in RULES}
    for it in range(n):
        nb = int(rng.integers(1, 5))
        c0 = float(rng.choice([-1, 1]) * 10.0 ** rng.uniform(-3, 38.4 if it % 7 == 0 else 2))
        pars = []
        shared = rng.random() < 0.7          # the blocks' estimates of one sign: the sum, not one product, overflows
        base_sign = float(rng.choice([-1, 1]))
        for _ in range(nb):
            yn, dn = 10.0 ** rng.uniform(-10, 19), 10.0 ** rng.uniform(-10, 19)
            rho = float(rng.uniform(0.05, 1) * (rng.choice([-1, 1]) if not shared else base_sign))
            if it % 5 == 0:   # regular rows on (or within 1e-16 of) a code point, of magnitude 1e36..1e38.7: the residue under the repair
                yn = 10.0 ** rng.uniform(10, 25)
                dn = 10.0 ** rng.uniform(36.5, 38.7) / yn
                cos = 1.0 if rng.random() < 0.7 else 1.0 - 2.0 ** -53
                rho = math.copysign(rng.uniform(0.7, 1), rho)
            elif it % 3:      # aim the product kappa A* = |y||Delta| rho / cos at 10^36..10^38.7
                cos = min(yn * dn * abs(rho) / 10.0 ** rng.uniform(36, 38.7), 1.0 - 10.0 ** rng.uniform(-16, -1))
            else:
                cos = 10.0 ** rng.uniform(-45, 0)
            pars.append((yn, dn, cos, 10.0 ** rng.uniform(-2, 1.2), rho, float(rng.uniform(-0.05, 0.05)), 10.0 ** rng.uniform(-8, -3)))
        for rule in RULES:
            bl = [block(*p, rule) for p in pars]
            lb, ub, e, hh, ebs = rand_half(c0, 1e-5, bl)
            a = tot[rule]
            a['rows'] += 1
            a['nan'] += math.isnan(lb) or math.isnan(ub)
            if lb == INF or ub == -INF:
                a['dec'] += 1
                big = sum(abs(x) >= 2.0 ** 100 for x in ebs) + (abs(c0) >= 2.0 ** 100)
                a['dec_two'] += big >= 2
                # necessary conditions of Claim O7
                s1 = (abs(c0) + sum(abs(x) for x in ebs)) * (1 + 4 * U)
                ok = s1 >= M0 and big >= 2 and math.isfinite(hh)
                if rule != 'head':
                    s2 = sum((1 + abs(p[5])) * 1.4143 * max(p[0] * p[1], 2.0 ** 64) + float(b[2]) * float(b[6]) for p, b in zip(pars, bl))
                    ok = ok and s2 >= (M0 - abs(c0)) * (1 - 6 * U)
                    a['magmin'] = min(a['magmin'], max(max(p[0] * p[1] for p in pars), abs(c0) / 1e9))
                    small = all(p[0] * p[1] <= 1e37 for p in pars) and all(float(b[2]) * float(b[6]) <= 1e37 for b in bl) and abs(c0) <= 1e38
                    a['small_dec'] += small
                    # the referee's condition: every stored tan >= 2^-40 and |c0| + sum kap ekw <= 3e38
                    a['ref_dec'] += abs(c0) + sum(float(b[2]) * float(b[6]) for b in bl) <= 3e38 and all(float(b[1]) >= FLOOR for b in bl)
                else:
                    a['cosmax'] = max(a['cosmax'], min(p[2] / (p[0] * p[1]) for p in pars))
                a['cond_bad'] += not ok
    names = dict(head='HEAD', repair='repair, escapes only', fitted='repair, fitted table', hostile='repair, table with entries below 2^-40', zero='repair with tan = 0 stored (not storable)')
    for rule in RULES:
        a = tot[rule]
        extra = "" if rule == 'head' else f", under (M) {a['small_dec']}, under the referee's condition {a['ref_dec']}"
        print(f"   {names[rule]:42s}: rows {a['rows']}, decisions at overflow {a['dec']} (with two or more of |c0|, |eb_j| above 2^100: {a['dec_two']}), necessary conditions violated {a['cond_bad']}{extra}, rows with a NaN bound {a['nan']}")
    print(f"   HEAD: largest over the decisions of [the smallest cos / (|y||Delta|) among the row's blocks]: {tot['head']['cosmax']:.2e}")
