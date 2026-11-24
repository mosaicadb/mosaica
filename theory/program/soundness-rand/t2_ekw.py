"""T2: the slot ekw = (ej + ewj) (1 + dmxj) (q.rs:1824) when |x_j| >> |Delta_j|; with and without the factor.

One coded block of m positions at depth 1 (one rise), the other blocks absent, on the path with combined tables
(the default, Plan::gtab) and on the path with own tables. The centre's rotated weights vm are built so that each
unit's 1-bit table has an entry within 2e-4 of half a step (t1_interval.half_step_weights), and the query's are
vq = al vm (1 + g / rho) + noise, so that |x_j| / |Delta_j| is about rho.  The codes take, unit by unit, the entry
that moves the computed estimate furthest from the true one in one direction, counting both the stored entry's error
and the rounding of kappa; the true kappa is the largest (smallest) the encoder allows for the decoded one.  Everything else is at the sizes of the index: |y| = 0.1, tan(phi) = 0.75, c = 7.9, fixed = 4e-6
(chapter 1's constant, given to chapter 1 in the real interval: it is not counted as slack here). The estimate's
constant part c0 is an argument: at c0 = 0.3 the unused part of its 16 U |c0| allowance hides small shortfalls.

Reports, per (path, rho, eta): interval ends checked, violations of HEAD's arithmetic, violations without the factor
(1 + dmxj), and the largest excess of the latter as a share of the half-width.
Usage: python3 t2_ekw.py <trials per cell> <seed> <c0>
"""
import sys
import math
import numpy as np
from fractions import Fraction as Fr
from flib import f32, f64, U, ONE6, U16, fma32, F
from t1_interval import build_lut, group_tab, combine_lut, half_step_weights, eta_steps, SH


def cell(rng, path, rho, ks, m, trials, c0v):
    out = {'head': [0, 0, 0.0], 'nofactor': [0, 0, 0.0]}
    eta = eta_steps(ks)
    for _ in range(trials):
        al = f32(rng.choice([-1, 1]) * rng.uniform(0.5, 2.0))
        hs = half_step_weights(rng, m) * 0.2
        if path == 'comb':
            vm = hs
            vq = float(al) * vm * (1 + rng.standard_normal(m) / rho)
        else:
            # own tables: the half-step vector is the combined weight itself, a share 1/rho of the centre's
            vm = rng.standard_normal(m) * 0.2 * rho * np.abs(hs).max() / 3
            vq = None
        if path == 'own':
            # choose vq so that fl32(q32 - fl32(al m32)) is the half-step vector to f32 accuracy
            m32 = vm.astype(f32)
            prod = (al * m32).astype(f32)
            vq = (hs.astype(f32).astype(f64) + prod.astype(f64))
        vq = np.asarray(vq, f64)
        vm = np.asarray(vm, f64)
        q32, m32 = vq.astype(f32), vm.astype(f32)
        w32 = (q32 - (al * m32).astype(f32)).astype(f32)
        Wx = [F(vq[p]) - F(al) * F(vm[p]) for p in range(m)]
        l1j = 0.0
        for v in vq:
            l1j += abs(float(v))
        l1m = f32(float(np.sum(np.abs(m32).astype(f64))) * 1.001)
        ewj = f32(4.0 * U * (l1j + abs(float(al)) * float(l1m)) + 1e-30)
        nrm2 = sum(x * x for x in Wx)
        nd = f32(math.sqrt(float(nrm2)) * (1 + 1e-7))
        while F(nd) ** 2 < nrm2:
            nd = np.nextafter(nd, f32(np.inf))
        units = [[(p, 0) for p in range(4 * u, 4 * u + 4)] for u in range(m // 4)]
        dl = f32(0.5)
        if path == 'own':
            lut = build_lut([[(w32[p], o, dl) for o, (p, d) in enumerate(fs)] for fs in units])
        else:
            gt = group_tab([[(q32[p], o, dl) for o, (p, d) in enumerate(fs)] for fs in units])
            ct = build_lut([[(m32[p], o, dl) for o, (p, d) in enumerate(fs)] for fs in units])
            lut = combine_lut(gt, ct, al)
        ej = f32(f32(0) + lut['err'])
        dmx = f32(eta / (1.0 - eta) + 1e-6)
        yh, th, csgl, fixed = f32(0.1), f32(0.75), f32(7.9), f32(4e-6)
        kap = f32(0.1 / (0.5 * math.sqrt(m) * 0.8))
        c_real = Fr(float(csgl)) / Fr(1 + 9.4e-7)
        gam = 0.999 * eta / (1 - 0.999 * eta)
        for mode in (0, 1):                       # 0: attacks the lower end, 1: the upper end
            S = 0
            A = Fr(0)
            for u, fs in enumerate(units):
                tau = [sum((1 if (c >> o) & 1 else -1) * Wx[p] * Fr(1, 2) for o, (p, d) in enumerate(fs)) for c in range(16)]
                e16 = [float(lut['scale']) * int(lut['th'][u][c]) - float(tau[c]) for c in range(16)]
                # the computed estimate errs by kap (stored - true table value) + (kap - kappa) (true table value):
                # with kappa = kap / (1 - g) the worst code of a unit maximises (minimises) e16 - gam tau
                obj = [e16[c] - gam * float(tau[c]) for c in range(16)]
                c = int(np.argmax(obj)) if mode == 0 else int(np.argmin(obj))
                S += int(lut['th'][u][c])
                A += tau[c]
            pv = fma32(f32(S), lut['scale'], lut['off'])
            aj = f32(f32(0) + pv)
            for name in ('head', 'nofactor'):
                ekw = f32(f32(ej + ewj) * f32(f32(1.0) + dmx)) if name == 'head' else f32(ej + ewj)
                dk = f32(dmx + U16)
                c0 = f32(c0v)
                h0 = fma32(U16, f32(abs(c0)), fma32(f32(1.0), f32(0.0), fixed))
                eb = f32(kap * aj)
                e = f32(c0 + eb)
                hpar = fma32(dk, abs(eb), h0)
                hpar = fma32(kap, ekw, hpar)
                ab = f32(f32(f32(yh * th) * ONE6) * nd)
                var = f32(f32(ab * ab) * f32(f32(1.0) / f32(m - 1)))
                sdv = f32(np.sqrt(var))
                hh = f32(fma32(csgl, sdv, hpar) * ONE6)
                lb, ub = f32(e - hh), f32(e + hh)
                g = Fr(eta) * Fr(999, 1000)
                x1, x2 = F(kap) * A / (1 + g), F(kap) * A / (1 - g)
                csd = c_real * Fr(math.sqrt((float(yh) * float(th) * float(nd)) ** 2 / (m - 1)) * (1 + 1e-12))
                low = F(c0) + min(x1, x2) - F(fixed) - csd
                high = F(c0) + max(x1, x2) + F(fixed) + csd
                r = out[name]
                r[0] += 2
                for bad, ex in ((F(lb) > low, F(lb) - low), (F(ub) < high, high - F(ub))):
                    if bad:
                        r[1] += 1
                        r[2] = max(r[2], float(ex) / float(hh))
    return out


if __name__ == "__main__":
    trials = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    c0v = float(sys.argv[3])
    print(f"constant part of the estimate c0 = {c0v} (its 16 U |c0| allowance is in h0 and is mostly unused)")
    print("path   m    rho     eta       ends   HEAD viol   no-factor viol   largest excess / hh (no factor)")
    tot = {'head': [0, 0], 'nofactor': [0, 0]}
    for path in ('comb', 'own'):
        for m in (64, 256):
            for rho in (1.0, 10.0, 1e2, 1e3, 1e4, 1e5):
                for ks in (256.0, 23.0, 12.0):     # eta = 0.135 %, 1.5 %, 2.9 %
                    o = cell(rng, path, rho, ks, m, trials, c0v)
                    for k in tot:
                        tot[k][0] += o[k][0]
                        tot[k][1] += o[k][1]
                    print(f"{path:5s} {m:4d} {rho:7.0e} {eta_steps(ks):8.5f} {o['head'][0]:8d} {o['head'][1]:8d} {o['nofactor'][1]:12d}        {o['nofactor'][2]:.3e}")
    print("totals: HEAD", tot['head'], " without the factor", tot['nofactor'])
