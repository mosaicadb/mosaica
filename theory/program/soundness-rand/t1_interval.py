"""T1: the f32 interval of a randomised level (rand_half, q.rs:1395-1497) against the real barred certificate.

Emulates, operation for operation in f32 (flib.fma32 for the fused ones):
  tables of a randomised part      build_lut (kern.rs:33-94), group_tab (833-874), centre_tab (877-893),
                                   combine_lut (952-1042)
  part values and accumulators     part_sums2 (kern.rs:198-219; integer, exact), pv = fmadd(S, scale, off) (q.rs:1926),
                                   aj += pv (q.rs:1451)
  weights                          rot.wq = (R x) as f32 (q.rs:555), wmr = (R m) as f32 (mod.rs:1907),
                                   own path w = q - al * m (q.rs:703), ewj (q.rs:699), l1m (mod.rs:1923)
  the level                        ej (q.rs:1702), dk, ekw (q.rs:1822-1824), c0, h0, e, hpar, var, hh, lb, ub
and compares lb, ub with the ends of the real interval computed in exact rationals (the square root in f64, taken
1e-12 too large, against the code):

  low  = qm + al mr + s (adet - edet) - fixed - s ewdet + sum_coded min_kappa kappa A*_j - sum_uncoded yh_j nd_j - c sd
  high = the mirror image,     sd^2 = sum_coded (yh_j th_j nd_j)^2 / (nb_j - 1),   c = csgl / (1 + 9.4e-7),
  A*_j = sum_p (vq_p - al vm_p) o_p in exact arithmetic on the *unrounded* rotated weights vq, vm (f64 values),
  kappa ranging over the true values the encoder allows for the decoded one: |kap_dec / kappa - 1| <= 0.999 eta.

A violation is lb > low or ub < high.  Slack is reported in units of U * hh (U = 2^-24).
Usage: python3 t1_interval.py <configs> <seed> [mutant]
Mutants (to show the attack has teeth): nofactor (ekw = ej + ewj), ewj1 (1 U in place of 4 U in ewj), ewj0 (ewj = 0),
  noone6 (final factor 1), nodk16 (dk = dmx), noh16 (no 16 U term in h0).
"""
import sys
import math
import numpy as np
from fractions import Fraction as Fr
from flib import f32, f64, U, ONE6, U16, fma32, F

SH = 220  # exact weights are integers times 2^-SH


def exp16(off, dl):
    return np.array([dl if (c >> off) & 1 else -dl for c in range(16)], f32)


def build_lut(units):
    """kern.rs:33-94 with step = None. units: list of lists of (w, off, dl)."""
    nu = len(units)
    tabs = []
    rmax = f32(0)
    sabs = 0.0
    off = 0.0
    for fs in units:
        t = np.zeros(16, f32)
        sa = f32(0)
        lo = f32(0)
        hi = f32(0)
        for (w, o, dl) in fs:
            t = fma32(np.full(16, w, f32), exp16(o, dl), t)
            a = f32(w * (-dl))
            b = f32(w * dl)
            lo = f32(lo + min(a, b))
            hi = f32(hi + max(a, b))
            sa = f32(sa + f32(abs(w)) * dl)
        rmax = max(rmax, f32(hi - lo))
        sabs += float(sa)
        off += float(lo)
        tabs.append((t - lo).astype(f32))
    scale = f32(rmax / f32(65535.0)) if rmax > 0 else f32(1e-30)
    inv = f32(f32(1.0) / scale)
    th = [np.clip(np.rint((t * inv).astype(f32)).astype(np.int64), 0, 65535) for t in tabs]
    err = nu * float(scale) * 0.5 * (1.0 + 1e-6) + (48.0 + 2.0 * nu) * U * sabs + 1e-30
    return dict(th=th, off=f32(off), scale=scale, err=f32(err))


def group_tab(units):
    """kern.rs:833-874"""
    t_, sabs = [], 0.0
    for fs in units:
        t = np.zeros(16, f32)
        for (w, o, dl) in fs:
            t = fma32(np.full(16, w, f32), exp16(o, dl), t)
            sabs += float(abs(w)) * float(dl)
        t_.append(t)
    return dict(t=t_, tmin=[t.min() for t in t_], tmax=[t.max() for t in t_], err=8.0 * U * sabs * (1.0 + 1e-6))


def combine_lut(gt, ct, alpha):
    """kern.rs:952-1042 with step = None, one part. ct: build_lut of the centre's weights (centre_tab)."""
    nu = len(gt['t'])
    sm = ct['scale']
    am = f32(alpha * sm)
    vs, los, his = [], [], []
    rmax = f32(0)
    for u in range(nu):
        m = ct['th'][u].astype(f32)
        v = fma32(-m, np.full(16, am, f32), gt['t'][u])
        lo, hi = v.min(), v.max()
        vs.append(v)
        los.append(lo)
        his.append(hi)
        rmax = max(rmax, f32(hi - lo))
    sc = max(f32(rmax / f32(65533.0)), f32(1e-30))
    inv = f32(f32(1.0) / sc)
    off, ey = 0.0, 0.0
    asm = abs(float(alpha) * float(sm))
    th = []
    for u in range(nu):
        lo, hi = los[u], his[u]
        off += float(lo)
        mag = (float(max(abs(gt['tmin'][u]), abs(gt['tmax'][u]))) + asm * float(ct['th'][u].max()) + float(max(abs(lo), abs(hi)))) / float(sc)
        ey += 4.0 * U * mag + 3.0 * U * 65536.0
        y = ((vs[u] - lo).astype(f32) * inv).astype(f32)
        th.append(np.clip(np.rint(y).astype(np.int64), 0, 65535))
    off -= float(alpha) * float(ct['off'])
    err = gt['err'] + abs(float(alpha)) * float(ct['err']) + float(sc) * (nu * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * U * abs(off) + 1e-30
    return dict(th=th, off=f32(off), scale=sc, err=f32(err))


def eta_steps(steps):
    return 2.0 ** (0.5 / steps) * (1.0 + 1e-6) - 1.0


def half_step_weights(rng, m, sign=0):
    """Rotated weights whose 1-bit tables at depth 0 have, in every unit, one entry 2e-4 above half a step and one
    2e-4 below (the unit's third and fourth weights are k + 1/2 +- 2e-4 steps, k small, so f32 rounding does not move
    them): the stored value can err by 0.4998 of a step in either direction in every unit. One unit is wide and the
    others narrow, so that the allowance is almost all grid term (half a step per unit)."""
    v = np.zeros(m)
    k1, k2 = int(rng.integers(1, 60)), int(rng.integers(1, 60))
    scale = 2.7 / (65535.0 - (k1 + k2 + 1))     # the widest unit: range 2 * 0.5 * (2.7 + its third and fourth weights)
    v[:4] = [1.0, 1.7, (k1 + 0.5 + 2e-4) * scale, (k2 + 0.5 - 2e-4) * scale]
    for u in range(1, m // 4):
        k1, k2 = int(rng.integers(1, 60)), int(rng.integers(1, 60))
        v[4 * u:4 * u + 2] = rng.uniform(5, 60, 2) * scale
        v[4 * u + 2] = (k1 + 0.5 + 2e-4) * scale
        v[4 * u + 3] = (k2 + 0.5 - 2e-4) * scale
        v[4 * u:4 * u + 4] *= rng.choice([-1, 1], 4)
    return v


def run_config(rng, mutant=None, nitems=96, path=None, regime=None, stats=None):
    J = 4
    path = path or rng.choice(['own', 'comb'])
    regime = regime or rng.choice(['generic', 'near', 'near', 'half', 'mid', 'tight'])
    msz = [int(rng.choice([16, 32, 64])) for _ in range(J)]
    al = f32(rng.choice([-1, 1]) * 10.0 ** rng.uniform(-1.5, 0.7))
    # unrounded rotated weights (f64 values, taken as the exact reals (R x)_p and (R m)_p)
    vq, vm = [], []
    for j in range(J):
        m = msz[j]
        if regime == 'half':
            b = half_step_weights(rng, m, rng.choice([-1, 1]))
            mm = rng.standard_normal(m) * 1e-7 if path == 'own' else half_step_weights(rng, m, rng.choice([-1, 1]))
            if path == 'own':
                q = b + float(al) * mm          # so that q - al m is the half-step vector
            else:
                q = float(al) * mm * (1 + 10.0 ** rng.uniform(-7, -3) * rng.standard_normal(m))
        else:
            mm = rng.standard_normal(m) * 10.0 ** rng.uniform(-2, 1)
            if regime in ('near', 'tight'):
                q = float(al) * mm * (1 + 10.0 ** rng.uniform(-7, -1) * rng.standard_normal(m))
            else:
                q = rng.standard_normal(m) * 10.0 ** rng.uniform(-2, 1)
            if regime == 'mid':
                # put the unrounded weights just off the midpoint between two f32 values: casts err by U
                q = (q.astype(f32).astype(f64)) * (1 + (1 - 1e-6) * U * rng.choice([-1, 1], m))
                mm = (mm.astype(f32).astype(f64)) * (1 + (1 - 1e-6) * U * rng.choice([-1, 1], m))
        vq.append(q.astype(f64))
        vm.append(mm.astype(f64))
    q32 = [x.astype(f32) for x in vq]
    m32 = [x.astype(f32) for x in vm]
    w32 = [(q32[j] - (al * m32[j]).astype(f32)).astype(f32) for j in range(J)]      # q.rs:703
    Wx = [[F(vq[j][p]) - F(al) * F(vm[j][p]) for p in range(msz[j])] for j in range(J)]
    Wint = [[int(x * (1 << SH)) for x in Wx[j]] for j in range(J)]
    for j in range(J):
        assert all(Fr(Wint[j][p], 1 << SH) == Wx[j][p] for p in range(msz[j]))
    ewmul = {'ewj1': 1.0, 'ewj0': 0.0}.get(mutant, 4.0)
    ewj = []
    for j in range(J):
        l1j = 0.0
        for v in vq[j]:
            l1j += abs(float(v))                                                     # q.rs:556
        l1m = f32(float(np.sum(np.abs(m32[j]).astype(f64))) * 1.001)                 # mod.rs:1923
        ewj.append(f32(ewmul * U * (l1j + abs(float(al)) * float(l1m)) + 1e-30))     # q.rs:699
    # the query's block norms, rounded up as nd is (q.rs:782-783 is tested on its own in t4_nd.py)
    nd = []
    for j in range(J):
        nrm = math.sqrt(float(sum(x * x for x in Wx[j])))
        v = f32(nrm * (1 + 1e-7))
        while F(v) ** 2 < sum(x * x for x in Wx[j]):
            v = np.nextafter(v, f32(np.inf))
        nd.append(v)
    # schedule
    nr = 4
    depth = [0] * J
    plan = []
    for lr in range(nr):
        rise = [j for j in range(J) if rng.random() < 0.6 and depth[j] < 7]
        if not rise:
            rise = [int(rng.integers(0, J))]
            if depth[rise[0]] >= 7:
                rise = [j for j in range(J) if depth[j] < 7][:1]
        new = list(depth)
        for j in rise:
            new[j] = min(8, depth[j] + int(rng.choice([1, 1, 2])))
        plan.append((rise, list(depth), new))
        depth = new
    # per-item constant part
    N = nitems
    tight = regime in ('tight', 'half')
    s = (10.0 ** rng.uniform(-2, 1, N)).astype(f32)
    mr = rng.uniform(-1, 1, N).astype(f32)
    qm = f32(rng.uniform(-1, 1) * (1e-3 if tight else 1))
    if tight:
        mr = (mr * f32(1e-3)).astype(f32)
    adet = (rng.standard_normal(N) * (1e-4 if tight else 0.3) / s).astype(f32)
    edet = f32(0.0 if tight else 10.0 ** rng.uniform(-8, -4))
    ewdet = f32(0.0 if tight else 10.0 ** rng.uniform(-9, -5))
    fixed = f32(0.0 if tight else rng.choice([0.0, 4e-6, 1e-4]))
    csgl = f32(rng.uniform(6.5, 9.5))
    c_real = Fr(float(csgl)) / Fr(1 + 9.4e-7)
    dial = f32(1.0)
    yh = [(10.0 ** rng.uniform(-3, 0, N)).astype(f32) for _ in range(J)]
    if tight:
        yh = [(y * f32(1e-4)).astype(f32) for y in yh]
    # level loop
    aj = [np.zeros(N, f32) for _ in range(J)]
    Aint = [[0] * N for _ in range(J)]            # exact A*_j times 2^(SH+8)
    ej = [f32(0)] * J
    dmx = [f32(0)] * J
    eta = [0.0] * J
    kap = [np.zeros(N, f32)] * J
    th = [np.zeros(N, f32)] * J
    var = [np.zeros(N, f32)] * J
    nviol, nchk = 0, 0
    worst = float('inf')
    first = None
    with np.errstate(over='ignore', invalid='ignore'):
        alrmr = fma32(np.full(N, al, f32), mr, np.full(N, qm, f32))              # q.rs:1427
        sa = (s * adet).astype(f32)
        c0 = (alrmr + sa).astype(f32)
        flv = (np.abs(alrmr) + np.abs(sa)).astype(f32)
        edw = f32(edet + ewdet)                                                   # q.rs:1829
        inner = fma32(s, np.full(N, edw, f32), np.full(N, fixed, f32))
        h0 = inner if mutant == 'noh16' else fma32(np.full(N, U16, f32), flv, inner)   # q.rs:1431
    for lr, (rise, dold, dnew) in enumerate(plan):
        for j in rise:
            m = msz[j]
            fields = [(p, d) for p in range(m) for d in range(dold[j], dnew[j])]
            units = [fields[i:i + 4] for i in range(0, len(fields), 4)]
            dl = lambda d: f32(0.5 ** (d + 1))
            if path == 'own':
                lut = build_lut([[(w32[j][p], o, dl(d)) for o, (p, d) in enumerate(fs)] for fs in units])
            else:
                gt = group_tab([[(q32[j][p], o, dl(d)) for o, (p, d) in enumerate(fs)] for fs in units])
                ct = build_lut([[(m32[j][p], o, dl(d)) for o, (p, d) in enumerate(fs)] for fs in units])
                lut = combine_lut(gt, ct, al)
            weff = [float(Wx[j][p]) for p in range(m)]
            S = np.zeros(N, np.int64)
            for u, fs in enumerate(units):
                tau = [sum((1 if (c >> o) & 1 else -1) * Wint[j][p] * (1 << (8 - (d + 1))) for o, (p, d) in enumerate(fs)) for c in range(16)]
                tauf = np.array([sum((1 if (c >> o) & 1 else -1) * weff[p] * 0.5 ** (d + 1) for o, (p, d) in enumerate(fs)) for c in range(16)])
                e16 = float(lut['scale']) * lut['th'][u] - tauf
                codes = rng.integers(0, 16, N)
                codes[N // 4:N // 2] = int(np.argmax(e16))
                codes[N // 2:3 * N // 4] = int(np.argmin(e16))
                wr = [(float(w32[j][p]) if path == 'own' else float(q32[j][p]) - float(al) * float(m32[j][p])) - weff[p] for (p, d) in fs]
                cs = sum((1 << o) for o, x in enumerate(wr) if x > 0)
                codes[3 * N // 4:7 * N // 8] = cs
                codes[7 * N // 8:] = 15 - cs
                S += lut['th'][u][codes]
                for i in range(N):
                    Aint[j][i] += tau[int(codes[i])]
            assert len(units) <= 256 and S.max() < 2 ** 24
            pv = fma32(S.astype(f32), np.full(N, lut['scale'], f32), np.full(N, lut['off'], f32))   # q.rs:1926
            aj[j] = (aj[j] + pv).astype(f32)                                                          # q.rs:1451
            ej[j] = f32(ej[j] + lut['err'])                                                           # q.rs:1702
            ks = 10.0 ** rng.uniform(0.3, 2.5)
            eta[j] = eta_steps(ks)
            dmx[j] = f32(eta[j] / (1.0 - eta[j]) + 1e-6)                                              # q.rs:1770
            kap[j] = (yh[j] * (10.0 ** rng.uniform(-1, 0.5, N)).astype(f32)).astype(f32)
            th[j] = (10.0 ** rng.uniform(-2.5, 0.3, N)).astype(f32)
            if tight:
                th[j] = (th[j] * f32(1e-3)).astype(f32)
            ab = (((yh[j] * th[j]).astype(f32) * ONE6).astype(f32) * nd[j]).astype(f32)               # q.rs:1477
            var[j] = ((ab * ab).astype(f32) * f32(f32(1.0) / f32(m - 1))).astype(f32)                 # q.rs:1478
        coded = [dnew[j] > 0 for j in range(J)]
        dk = [f32(dmx[j] + (f32(0) if mutant == 'nodk16' else U16)) for j in range(J)]               # q.rs:1822
        if mutant == 'nofactor':
            ekw = [f32(ej[j] + ewj[j]) for j in range(J)]
        else:
            ekw = [f32(f32(ej[j] + ewj[j]) * f32(f32(1.0) + dmx[j])) for j in range(J)]              # q.rs:1824
        e = c0.copy()
        hpar = h0.copy()
        vsum = np.zeros(N, f32)
        ebs = [None] * J
        for j in range(J):
            if not coded[j]:
                hpar = fma32(yh[j], np.full(N, nd[j], f32), hpar)                                     # q.rs:1446
                continue
            eb = (kap[j] * aj[j]).astype(f32)
            ebs[j] = eb
            e = (e + eb).astype(f32)
            hpar = fma32(np.full(N, dk[j], f32), np.abs(eb), hpar)                                    # q.rs:1490
            hpar = fma32(kap[j], np.full(N, ekw[j], f32), hpar)                                       # q.rs:1491
            vsum = (vsum + var[j]).astype(f32)
        sdv = np.sqrt(vsum).astype(f32)
        hh = fma32(np.full(N, csgl, f32), sdv, hpar)
        if mutant != 'noone6':
            hh = (hh * ONE6).astype(f32)                                                              # q.rs:1495
        lb = (e - hh).astype(f32)
        ub = (e + (hh * dial).astype(f32)).astype(f32)
        # the real ends
        den = Fr(1 << (SH + 8))
        for i in range(N):
            base = F(qm) + F(al) * F(mr[i]) + F(s[i]) * F(adet[i])
            dfix = F(fixed) + F(s[i]) * (F(ewdet) + F(edet))
            lo_k, hi_k, unc, v2 = Fr(0), Fr(0), Fr(0), 0.0
            for j in range(J):
                if not coded[j]:
                    unc += F(yh[j][i]) * F(nd[j])
                    continue
                A = Fr(Aint[j][i]) / den
                g = Fr(eta[j]) * Fr(999, 1000)
                x1 = F(kap[j][i]) * A / (1 + g)
                x2 = F(kap[j][i]) * A / (1 - g)
                lo_k += min(x1, x2)
                hi_k += max(x1, x2)
                v2 += (float(yh[j][i]) * float(th[j][i]) * float(nd[j])) ** 2 / (msz[j] - 1)
            csd = c_real * Fr(math.sqrt(v2) * (1 + 1e-12))
            low = base + lo_k - dfix - unc - csd
            high = base + hi_k + dfix + unc + csd
            nchk += 2
            hhf = float(hh[i])
            for (ok, marg) in ((F(lb[i]) <= low, low - F(lb[i])), (F(ub[i]) >= high, F(ub[i]) - high)):
                if not ok:
                    nviol += 1
                    if first is None:
                        first = dict(path=path, regime=regime, level=lr, item=i, msz=msz, plan=plan, al=float(al), lb=float(lb[i]), ub=float(ub[i]), low=float(low), high=float(high), hh=hhf,
                                     excess_over_Uhh=float(-marg) / (U * hhf), eta=[float(x) for x in eta], kap=[float(kap[j][i]) for j in range(J)], ej=[float(x) for x in ej], ewj=[float(x) for x in ewj])
                w = float(marg) / (U * hhf) if hhf > 0 else float('inf')
                worst = min(worst, w)
            if stats is not None:
                stats.append((path, regime, float(min(low - F(lb[i]), F(ub[i]) - high)) / (U * hhf)))
    return nchk, nviol, worst, first


if __name__ == "__main__":
    ncfg = int(sys.argv[1])
    seed = int(sys.argv[2])
    mutant = sys.argv[3] if len(sys.argv) > 3 else None
    rng = np.random.default_rng(seed)
    tot, viol, worst, first = 0, 0, float('inf'), None
    by = {}
    for c in range(ncfg):
        st = []
        n, v, w, f = run_config(rng, mutant=mutant, stats=st)
        tot += n
        viol += v
        worst = min(worst, w)
        if first is None and f is not None:
            first = f
        for (p, r, x) in st:
            k = (p, r)
            a = by.get(k, [0, float('inf')])
            a[0] += 2
            a[1] = min(a[1], x)
            by[k] = a
    print(f"mutant={mutant} configs={ncfg} seed={seed}: interval ends checked {tot}, violations {viol}, least slack {worst:.3f} U*hh")
    for k in sorted(by):
        print(f"   {k[0]:5s} {k[1]:8s} checks {by[k][0]:8d}  least slack {by[k][1]:10.3f} U*hh")
    if first is not None:
        print("first violation:", first)
