"""Referee's independent check of Theorem C9 / Corollary C10' (the f32 interval of rand_half, q.rs:1395-1497, against
the real interval) and, on the way, of hypotheses (T), (W), (K) and of C2 (a), (b), (d).

Own transcription (ref_lib.py): every f32 operation exact-then-rounded in integers; the encoder in f64 as the source.
Differences from the track's t1_interval.py, on purpose:
  * half of the rows are encoded by the transcribed encoder (rand_choose, the stored |y|, tan, kappa on grids or
    escapes), so the codes, kappa-hat, y-bar, t-bar are what the build would store for an exact rotated block y, and
    the true kappa = |y|^2 / <o, y> is an exact rational, not a worst end;
  * the other half take adversarial codes (random; per unit the entry whose stored value errs most, either way; and
    'anti': every unit's exact entry of one sign with the stored value erring towards 0, the case of C8 (c))
    with free decoded scalars and kappa at whichever end of its allowed range is worse;
  * the real ends use the theorem's own constant c' = c-hat / (1 + 15u) and no floating-point square root: the
    comparison lb <= S - Hbar is decided as G >= 0 and G^2 >= c'^2 V in exact rationals;
  * Delta-bar_j is the smallest f32 that is >= |Delta_j| (the tightest value C3 allows);
  * the dial psi is 1 or larger; the claim checked at the upper end is ub >= S + psi Hbar.

Real interval (C9):  S = qm + al mr + s s_hat + sum_coded kappa_j A*_j,   s_hat in [adet - edet, adet + edet],
  Hbar = fixed + s ewdet + sum_uncoded ybar_j nd_j + c' sqrt(sum_coded (ybar_j tbar_j nd_j)^2 / d_j).
Usage: python3 ref_interval.py <configs> <seed> [mutant]
Mutants: nofactor | ewj0 | noone6 | noh16 | nodk16
"""
import sys
import math
import random
from fractions import Fraction as Fr
from ref_lib import (U, rnd, r32, add, sub, mul, fma, div, sqrt32, f32c, next_up, ONE6, U16, rand_choose, enc_ynorm, enc_y, enc_tan,
                     enc_kappa, eta_steps, build_lut, group_tab, combine_lut, code_value)

J = 4
NR = 4


def gauss_list(rng, m, scale):
    return [rng.gauss(0, 1) * scale for _ in range(m)]


def smallest_f32_ge_sqrt(x2):
    """smallest f32 v with v^2 >= x2 (x2 a Fraction)"""
    v = f32c(math.sqrt(float(x2)))
    while Fr(v) ** 2 < x2:
        v = next_up(v)
    while True:
        w = -next_up(-v)
        if w > 0 and Fr(w) ** 2 >= x2:
            v = w
        else:
            return v


def make_plan(rng, msz):
    """per level: (rising blocks, depth lists before, depth lists after); depths per position"""
    state = [[0] * m for m in msz]
    plan = []
    for lr in range(NR):
        new = [list(s) for s in state]
        rise = []
        order = list(range(J))
        rng.shuffle(order)
        for j in order:
            if rng.random() < 0.6 or (not rise and j == order[-1]):
                m = msz[j]
                cur = state[j]
                if max(cur) == 0:
                    ch = rng.choice(['sub', 'one', 'one', 'two'])
                    if ch == 'sub' and m > 16:
                        nd = [1] * 16 + [0] * (m - 16)
                    else:
                        nd = [1 if ch != 'two' else 2] * m
                elif min(cur) == 0:
                    nd = [rng.choice([1, 2])] * m
                else:
                    d = cur[0]
                    if d >= 8:
                        continue
                    nd = [min(8, d + rng.choice([1, 1, 2]))] * m
                new[j] = nd
                rise.append(j)
        if not rise:
            # force one
            for j in order:
                if state[j][0] < 8:
                    new[j] = [min(8, max(state[j]) + 1)] * msz[j]
                    rise.append(j)
                    break
        plan.append((sorted(rise), [list(s) for s in state], [list(s) for s in new]))
        state = new
    return plan


def run_config(rng, mutant, nrows=16):
    path = rng.choice(['own', 'comb'])
    regime = rng.choice(['generic', 'near', 'near', 'tight'])
    msz = [rng.choice([16, 32, 48]) for _ in range(J)]
    al = f32c(rng.choice([-1, 1]) * 10.0 ** rng.uniform(-1.5, 0.7))
    vq, vm = [], []
    for j in range(J):
        m = msz[j]
        mm = gauss_list(rng, m, 10.0 ** rng.uniform(-2, 1))
        if regime in ('near', 'tight'):
            rel = 10.0 ** rng.uniform(-7, -1)
            q = [al * x * (1 + rel * rng.gauss(0, 1)) for x in mm]
        else:
            q = gauss_list(rng, m, 10.0 ** rng.uniform(-2, 1))
        vq.append(q)
        vm.append(mm)
    q32 = [[f32c(x) for x in v] for v in vq]
    m32 = [[f32c(x) for x in v] for v in vm]
    w32 = [[sub(q32[j][p], mul(al, m32[j][p])) for p in range(msz[j])] for j in range(J)]        # q.rs:703
    Wx = [[Fr(vq[j][p]) - Fr(al) * Fr(vm[j][p]) for p in range(msz[j])] for j in range(J)]       # exact (R Delta)_p
    Wtab = [[Fr(w32[j][p]) if path == 'own' else Fr(q32[j][p]) - Fr(al) * Fr(m32[j][p]) for p in range(msz[j])] for j in range(J)]
    ewj = []
    for j in range(J):
        l1j = 0.0
        for v in vq[j]:
            l1j += abs(v)                                                                        # q.rs:556
        l1m_sum = 0.0
        for x in m32[j]:
            l1m_sum += abs(x)
        l1m = f32c(l1m_sum * 1.001)                                                              # mod.rs:1923
        ew = f32c(4.0 * 2.0 ** -24 * (l1j + abs(al) * l1m) + 1e-30)                              # q.rs:699
        if mutant == 'ewj0':
            ew = f32c(1e-30)
        ewj.append(ew)
    nd2 = [sum(x * x for x in Wx[j]) for j in range(J)]
    nd = [smallest_f32_ge_sqrt(nd2[j]) for j in range(J)]
    plan = make_plan(rng, msz)
    maxd = [plan[-1][2][j] for j in range(J)]
    rise_levels = [[lr for lr in range(NR) if j in plan[lr][0]] for j in range(J)]
    N = nrows
    tight = regime == 'tight'
    kinds = ['enc'] * (N // 2) + ['rand', 'hi', 'lo', 'anti'] * (N // 8)
    s = [f32c(10.0 ** rng.uniform(-2, 1)) for _ in range(N)]
    mr = [f32c(rng.uniform(-1, 1) * (1e-3 if tight else 1)) for _ in range(N)]
    qm = f32c(rng.uniform(-1, 1) * (1e-3 if tight else 1))
    adet = [f32c(rng.gauss(0, 1) * (1e-4 if tight else 0.3) / s[i]) for i in range(N)]
    edet = f32c(0.0 if tight else 10.0 ** rng.uniform(-8, -4))
    ewdet = f32c(0.0 if tight else 10.0 ** rng.uniform(-9, -5))
    fixed = f32c(4e-6 if tight else rng.choice([4e-6, 1e-4, 3e-3]))
    csgl = f32c(rng.uniform(6.5, 9.5))
    cprime = Fr(csgl) / (1 + 15 * U)
    dial = f32c(rng.choice([1.0, 1.0, 1.5, 4.0]))
    ypredw = f32c(10.0 ** rng.uniform(-2, 0))
    # ---- per row, per block: the encoded scalars
    st = dict(y_low=0, t_low=0, t_low_out=0, k_off=0, hypT=0, hypW=0, rises=0, encrows=0, worstT=0.0, worstW=0.0, clamp=0)
    yh = [[None] * N for _ in range(J)]
    cells = [[None] * N for _ in range(J)]
    yx = [[None] * N for _ in range(J)]
    enc = [[None] * N for _ in range(J)]         # per rise index: (kap_dec, tbar, eta, true kappa, true tan2)
    for i in range(N):
        if kinds[i] != 'enc':
            for j in range(J):
                yh[j][i] = f32c(10.0 ** rng.uniform(-3, 0) * (1e-4 if tight else 1))
            continue
        st['encrows'] += 1
        pr = mul(ypredw, s[i])
        for j in range(J):
            m = msz[j]
            y = gauss_list(rng, m, 10.0 ** rng.uniform(-3, 0) / math.sqrt(m) * (1e-4 if tight else 1))
            rises = [plan[lr][2][j] for lr in rise_levels[j]]
            cl, dc = rand_choose(y, maxd[j], rises) if rises else ([None] * m, [])
            yn = enc_ynorm(y)
            ystep = rng.uniform(20, 60)
            y0 = math.log2(yn / pr) - rng.uniform(-0.3, 250.0 / ystep) if rng.random() < 0.9 else math.log2(yn / pr) + rng.choice([-30.0, 30.0])
            yhl0 = [f32c(2.0 ** (x / ystep)) for x in range(16)]
            yhl1 = [f32c(2.0 ** (y0 + 16 * x / ystep)) for x in range(16)]
            ytab = [mul(yhl1[c >> 4], yhl0[c & 15]) for c in range(256)]
            ybar, _ = enc_y(yn, pr, ytab, ystep)
            yxj = [Fr(v) for v in y]
            yn2x = sum(v * v for v in yxj)
            if Fr(ybar) ** 2 < yn2x:
                st['y_low'] += 1
            yh[j][i] = ybar
            cells[j][i] = cl
            yx[j][i] = yxj
            per = []
            for k, r in enumerate(rises):
                dot, cn = dc[k]
                st['rises'] += 1
                ox = [code_value(cl[p], maxd[j][p], r[p]) if r[p] > 0 else Fr(0) for p in range(m)]
                dotx = sum(a * b for a, b in zip(ox, yxj))
                cnx = sum(a * a for a in ox)
                tan2 = (cnx * yn2x - dotx * dotx) / (dotx * dotx)
                kapx = yn2x / dotx
                tmid = math.sqrt(float(tan2))
                tt = sorted(f32c(tmid * 10.0 ** rng.uniform(-0.4, 0.4) * (1 + 1e-6)) for _ in range(15))
                if rng.random() < 0.15:
                    tt = sorted(f32c(tmid * 10.0 ** rng.uniform(-1.5, -0.2)) for _ in range(15))       # forces the escape
                cosr, tanf, tbar, how = enc_tan(dot, cn, yn, tt)
                if cosr < 1e-9:
                    st['clamp'] += 1
                if Fr(tbar) ** 2 < tan2:
                    st['t_low'] += 1
                    tau0 = math.sqrt(1e7 * (2 * m + 8) * 2.0 ** -53)
                    if cosr >= 1e-9 and tmid >= tau0:
                        st['t_low_out'] += 1
                ks = rng.choice([256.0, 60.0, 23.0, 12.0])
                eight = rng.random() < 0.5
                kmaxc = 254 if eight else 14
                kap64 = yn * yn / max(dot, 1e-300)
                k0 = math.log2(kap64 / ybar) - rng.uniform(-0.2 / ks, (kmaxc + 0.2) / ks) if rng.random() < 0.9 else math.log2(kap64 / ybar) + 40.0
                if eight:
                    khl0 = [f32c(2.0 ** (x / ks)) for x in range(16)]
                    khl1 = [f32c(2.0 ** (k0 + 16 * x / ks)) for x in range(16)]
                    ktab = [mul(khl1[c >> 4], khl0[c & 15]) for c in range(256)]
                else:
                    ktab = [f32c(2.0 ** (k0 + c / ks)) for c in range(256)]
                kdec, eta, khow = enc_kappa(dot, yn, ybar, ktab, ks, kmaxc)
                if abs(Fr(kdec) / kapx - 1) > Fr(eta):
                    st['k_off'] += 1
                per.append((kdec, tbar, eta, kapx, tan2))
            enc[j][i] = per
    # ---- the constant part (q.rs:1427-1431)
    alrmr = [fma(al, mr[i], qm) for i in range(N)]
    sa = [mul(s[i], adet[i]) for i in range(N)]
    c0 = [add(alrmr[i], sa[i]) for i in range(N)]
    flv = [add(abs(alrmr[i]), abs(sa[i])) for i in range(N)]
    edw = add(edet, ewdet)                                                                       # q.rs:1829
    inner = [fma(s[i], edw, fixed) for i in range(N)]
    h0 = [inner[i] if mutant == 'noh16' else fma(U16, flv[i], inner[i]) for i in range(N)]
    aj = [[0.0] * N for _ in range(J)]
    Astar = [[Fr(0)] * N for _ in range(J)]
    AW = [[Fr(0)] * N for _ in range(J)]
    ej = [0.0] * J
    dmx = [0.0] * J
    eta_g = [0.0] * J
    kap = [[0.0] * N for _ in range(J)]
    kap_true = [[None] * N for _ in range(J)]
    tbar = [[0.0] * N for _ in range(J)]
    var = [[0.0] * N for _ in range(J)]
    nchk = nviol = 0
    worst = float('inf')
    first = None
    for lr, (rise, dold, dnew) in enumerate(plan):
        for j in rise:
            m = msz[j]
            fields = [(p, d) for p in range(m) for d in range(dold[j][p], dnew[j][p])]
            assert len(fields) % 16 == 0
            units = [fields[k:k + 4] for k in range(0, len(fields), 4)]
            dl = lambda d: math.ldexp(1.0, -(d + 1))
            if path == 'own':
                lut = build_lut([[(w32[j][p], dl(d)) for (p, d) in fs] for fs in units])
            else:
                gt = group_tab([[(q32[j][p], dl(d)) for (p, d) in fs] for fs in units])
                ct = build_lut([[(m32[j][p], dl(d)) for (p, d) in fs] for fs in units])
                lut = combine_lut(gt, ct, al)
            assert len(units) <= 256
            S = [0] * N
            for u, fs in enumerate(units):
                exact = [sum((1 if (c >> o) & 1 else -1) * Wx[j][p] * Fr(1, 1 << (d + 1)) for o, (p, d) in enumerate(fs)) for c in range(16)]
                exw = [sum((1 if (c >> o) & 1 else -1) * Wtab[j][p] * Fr(1, 1 << (d + 1)) for o, (p, d) in enumerate(fs)) for c in range(16)]
                e16 = [Fr(lut['scale']) * lut['th'][u][c] - exact[c] for c in range(16)]
                chi = max(range(16), key=lambda c: e16[c])
                clo = min(range(16), key=lambda c: e16[c])
                for i in range(N):
                    kd = kinds[i]
                    if kd == 'enc':
                        c = 0
                        for o, (p, d) in enumerate(fs):
                            c |= ((cells[j][i][p] >> (maxd[j][p] - 1 - d)) & 1) << o
                    elif kd == 'rand':
                        c = rng.randrange(16)
                    elif kd == 'hi':
                        c = chi
                    elif kd == 'lo':
                        c = clo
                    else:
                        # C8 (c)'s worst case: every unit's exact entry of one sign (so |A*| is large) and the stored
                        # value erring towards 0 as far as it can; the sign alternates by row
                        sg = 1 if (i & 1) else -1
                        c = max((c for c in range(16) if sg * exact[c] >= 0), key=lambda c: -sg * e16[c])
                    S[i] += lut['th'][u][c]
                    Astar[j][i] += exact[c]
                    AW[j][i] += exw[c]
            assert max(S) < 1 << 24
            ej[j] = add(ej[j], lut['err'])                                                      # q.rs:1702
            for i in range(N):
                pv = fma(float(S[i]), lut['scale'], lut['off'])                                  # q.rs:1926
                aj[j][i] = add(aj[j][i], pv)                                                     # q.rs:1451
            ridx = rise_levels[j].index(lr)
            ks_adv = 10.0 ** rng.uniform(0.3, 2.5)
            for i in range(N):
                if kinds[i] == 'enc':
                    kdec, tb, eta, kapx, tan2 = enc[j][i][ridx]
                    kap[j][i], tbar[j][i], kap_true[j][i] = kdec, tb, kapx
                else:
                    kap[j][i] = mul(yh[j][i], f32c(10.0 ** rng.uniform(-1, 0.5)))
                    tbar[j][i] = f32c(10.0 ** rng.uniform(-2.5, 0.3) * (1e-3 if tight else 1))
                    kap_true[j][i] = None
            # one dmx per (block, level): the code's eta_steps(kstep); enc rows were accepted against their own eta, so
            # take the level's eta as the largest in use (the bound of C2 (d) is then implied for every row)
            eta_lvl = max([eta_steps(ks_adv)] + [enc[j][i][ridx][2] for i in range(N) if kinds[i] == 'enc'])
            eta_g[j] = eta_lvl
            dmx[j] = f32c(eta_lvl / (1.0 - eta_lvl) + 1e-6)                                      # q.rs:1770
            for i in range(N):
                ab = mul(mul(mul(yh[j][i], tbar[j][i]), ONE6), nd[j])                            # q.rs:1477
                var[j][i] = mul(mul(ab, ab), div(1.0, float(m - 1)))                             # q.rs:1478, 1821
        coded = [max(dnew[j]) > 0 for j in range(J)]
        dk = [dmx[j] if mutant == 'nodk16' else add(dmx[j], U16) for j in range(J)]              # q.rs:1822
        if mutant == 'nofactor':
            ekw = [add(ej[j], ewj[j]) for j in range(J)]
        else:
            ekw = [mul(add(ej[j], ewj[j]), add(1.0, dmx[j])) for j in range(J)]                  # q.rs:1824
        for j in range(J):
            if not coded[j]:
                continue
            for i in range(N):
                # hypotheses (T) and (W) of Theorem C9, exactly
                dT = abs(Fr(aj[j][i]) - AW[j][i])
                dW = abs(AW[j][i] - Astar[j][i])
                if dT > Fr(ej[j]) * (1 - 11 * U):
                    st['hypT'] += 1
                if dW > Fr(ewj[j]) * Fr(76 if path == 'own' else 26, 100) and mutant != 'ewj0':
                    st['hypW'] += 1
                st['worstT'] = max(st['worstT'], float(dT / Fr(ej[j])))
                if mutant != 'ewj0':
                    st['worstW'] = max(st['worstW'], float(dW / Fr(ewj[j])))
        for i in range(N):
            e = c0[i]
            hpar = h0[i]
            vs = 0.0
            for j in range(J):
                if not coded[j]:
                    hpar = fma(yh[j][i], nd[j], hpar)                                            # q.rs:1446
                    continue
                eb = mul(kap[j][i], aj[j][i])                                                    # q.rs:1487
                e = add(e, eb)
                hpar = fma(dk[j], abs(eb), hpar)                                                 # q.rs:1490
                hpar = fma(kap[j][i], ekw[j], hpar)                                              # q.rs:1491
                vs = add(vs, var[j][i])
            sdv = sqrt32(vs)
            hh = fma(csgl, sdv, hpar)
            if mutant != 'noone6':
                hh = mul(hh, ONE6)                                                               # q.rs:1495
            lb = sub(e, hh)
            ub = add(e, mul(hh, dial))                                                           # q.rs:1496
            # ---- the real ends
            base = Fr(qm) + Fr(al) * Fr(mr[i]) + Fr(s[i]) * Fr(adet[i])
            pslack = Fr(s[i]) * Fr(edet)                       # (P): s_hat within edet of adet
            hdet = Fr(fixed) + Fr(s[i]) * Fr(ewdet)
            lo_k = hi_k = Fr(0)
            V = Fr(0)
            for j in range(J):
                if not coded[j]:
                    hdet += Fr(yh[j][i]) * Fr(nd[j])
                    continue
                if kap_true[j][i] is not None:
                    x1 = x2 = kap_true[j][i] * Astar[j][i]
                else:
                    g = Fr(eta_g[j]) * Fr(999, 1000)
                    x1 = Fr(kap[j][i]) * Astar[j][i] / (1 + g)
                    x2 = Fr(kap[j][i]) * Astar[j][i] / (1 - g)
                lo_k += min(x1, x2)
                hi_k += max(x1, x2)
                V += (Fr(yh[j][i]) * Fr(tbar[j][i]) * Fr(nd[j])) ** 2 / (msz[j] - 1)
            psi = Fr(dial)
            hhf = hh
            if not (math.isfinite(lb) and math.isfinite(ub)):
                continue
            G_lo = (base + lo_k - pslack - hdet) - Fr(lb)             # must be >= c' sqrt(V)
            G_hi = Fr(ub) - (base + hi_k + pslack + psi * hdet)       # must be >= psi c' sqrt(V)
            sdf = math.sqrt(float(V))
            for which, G, need2, needf in (('lb', G_lo, cprime ** 2 * V, float(cprime) * sdf), ('ub', G_hi, (psi * cprime) ** 2 * V, float(psi * cprime) * sdf)):
                nchk += 1
                ok = G >= 0 and G * G >= need2
                slack = (float(G) - needf) / (float(U) * hhf) if hhf > 0 else float('inf')
                worst = min(worst, slack)
                if not ok:
                    nviol += 1
                    if first is None:
                        first = dict(path=path, regime=regime, kind=kinds[i], level=lr, end=which, slack_in_u_hh=slack, hh=hhf, lb=lb, ub=ub, dial=dial)
    return nchk, nviol, worst, first, st, (path, regime)


if __name__ == "__main__":
    ncfg = int(sys.argv[1])
    seed = int(sys.argv[2])
    mutant = sys.argv[3] if len(sys.argv) > 3 else None
    rng = random.Random(seed)
    tot = viol = 0
    worst = float('inf')
    first = None
    agg = {}
    by = {}
    for c in range(ncfg):
        n, v, w, f, st, key = run_config(rng, mutant)
        tot += n
        viol += v
        worst = min(worst, w)
        if first is None and f is not None:
            first = f
        for k, x in st.items():
            agg[k] = max(agg.get(k, 0.0), x) if k.startswith('worst') else agg.get(k, 0) + x
        a = by.setdefault(key, [0, 0, float('inf')])
        a[0] += n
        a[1] += v
        a[2] = min(a[2], w)
    print(f"mutant={mutant} configs={ncfg} seed={seed}: interval ends checked {tot}, violations {viol}, least slack {worst:.3f} u*hh")
    for k in sorted(by):
        print(f"   {k[0]:5s} {k[1]:8s} ends {by[k][0]:8d}  violations {by[k][1]:6d}  least slack {by[k][2]:12.3f} u*hh")
    print("   encoder rows", agg['encrows'], "rises", agg['rises'], ": ybar < |y|:", agg['y_low'], " tbar < tan phi:", agg['t_low'], "(of which outside C2 (b)'s exclusions:", agg['t_low_out'], ")",
          " kappa-hat outside eta:", agg['k_off'], " cos clamped:", agg['clamp'])
    print("   hypothesis (T) |A-hat - A^W| <= e_tab (1 - 11u) violated:", agg['hypT'], f"(largest ratio to e_tab {agg['worstT']:.4f});",
          "(W) |A^W - A*| <= 0.76 / 0.26 e_w violated:", agg['hypW'], f"(largest ratio to e_w {agg['worstW']:.4f})")
    if first is not None:
        print("first violation:", first)
