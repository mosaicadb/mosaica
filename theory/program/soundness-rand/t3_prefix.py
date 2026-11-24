"""T3: the deterministic sum a randomised level starts from, and its allowance edet.

Claim tested (hypothesis P of the main theorem): at the first randomised level the f32 value adet and the f32
allowance edet satisfy |adet - s_det| <= edet, where s_det is the sum, in real arithmetic, of the ideal table entries
the row looked up at the deterministic levels, the ideal tables being those of the f32 weights (own tables: the
cluster's w; combined tables: wq - al wm, with wq and wm the f32 weights of the group and of the centre).

Two paths, each with own and with combined tables:
  float    deterministic levels in f32 (Mode2::Interval, or no integer state): adet += fmadd(S, scale, off) per level
           (q.rs:1926, 1940), edet += err per part (q.rs:1701)
  integer  integer deterministic levels with one step sigma (kern.rs:427-450 or q.rs:714-719), accumulators exact,
           then the hand-over of q.rs:1659-1674: adet = f32(b + sigma (256 Hs + Ls)),
           edet = f32((e + (|b| + sigma THETA_MAX) 2^-23) (1 + 1e-6)), b and e as q.rs:1710-1711.
Six levels of 8, 8, 8, 8, 16, 16 units (4 to 32 bytes); units of one 4-bit field, two 2-bit fields, a 2-bit and two
1-bit fields, or four 1-bit fields, with decoded values below 3.5 in magnitude (DECODED_MAX).
Codes: random; each unit's entry that errs most upward (downward); and alternating by level, so that partial sums
are large and cancel.
Usage: python3 t3_prefix.py <configs> <seed>
"""
import sys
import numpy as np
from fractions import Fraction as Fr
from flib import f32, f64, U, fma32, F

IHMAX = 8128
THETA_MAX = 256 * IHMAX + 64 * 255


def make_units(rng, nu, ncoord):
    """units of fields (widx, exp16, el, eh): exp16 already spread over the unit's 16 codes (ExpTab)"""
    units = []
    for _ in range(nu):
        kind = rng.choice(['4', '22', '211', '1111'])
        nbs = {'4': [4], '22': [2, 2], '211': [2, 1, 1], '1111': [1, 1, 1, 1]}[kind]
        fs, off = [], 0
        for nb in nbs:
            if nb == 1:
                dl = f32(rng.uniform(0.05, 0.9))
                vals = np.array([-dl, dl], f32)
            else:
                vals = np.sort(rng.standard_normal(1 << nb) * 1.2).astype(f32)
                vals = np.clip(vals, -3.4, 3.4).astype(f32)
            e16 = np.array([vals[(c >> off) & ((1 << nb) - 1)] for c in range(16)], f32)
            fs.append((int(rng.integers(0, ncoord)), e16, e16.min(), e16.max()))
            off += nb
        units.append(fs)
    return units


def build_lut(w, units, step):
    nu = len(units)
    tabs, rmax, sabs, off = [], f32(0), 0.0, 0.0
    for fs in units:
        t = np.zeros(16, f32)
        sa = lo = hi = f32(0)
        for (wi, e16, el, eh) in fs:
            ww = w[wi]
            t = fma32(np.full(16, ww, f32), e16, t)
            a, b = f32(ww * el), f32(ww * eh)
            lo = f32(lo + min(a, b))
            hi = f32(hi + max(a, b))
            sa = f32(sa + f32(abs(ww)) * max(abs(eh), abs(el)))
        rmax = max(rmax, f32(hi - lo))
        sabs += float(sa)
        off += float(lo)
        tabs.append((t - lo).astype(f32))
    scale = step if step is not None else (f32(rmax / f32(65535.0)) if rmax > 0 else f32(1e-30))
    inv = f32(f32(1.0) / scale)
    th = [np.clip(np.rint((t * inv).astype(f32)).astype(np.int64), 0, 65535) for t in tabs]
    err = nu * float(scale) * 0.5 * (1.0 + 1e-6) + (48.0 + 2.0 * nu) * U * sabs + 1e-30
    return dict(th=th, off=f32(off), scale=scale, err=f32(err))


def group_tab(w, units):
    t_, sabs = [], 0.0
    for fs in units:
        t = np.zeros(16, f32)
        for (wi, e16, el, eh) in fs:
            t = fma32(np.full(16, w[wi], f32), e16, t)
            sabs += float(abs(w[wi])) * float(max(abs(eh), abs(el)))
        t_.append(t)
    return dict(t=t_, tmin=[t.min() for t in t_], tmax=[t.max() for t in t_], err=8.0 * U * sabs * (1.0 + 1e-6))


def unit_v(gt, ct, u, am):
    v = fma32(-ct['th'][u].astype(f32), np.full(16, am, f32), gt['t'][u])
    return v, v.min(), v.max()


def combine_lut(gt, ct, alpha, step):
    nu = len(gt['t'])
    sm = ct['scale']
    am = f32(alpha * sm)
    vs = [unit_v(gt, ct, u, am) for u in range(nu)]
    rmax = f32(0)
    for (_, lo, hi) in vs:
        rmax = max(rmax, f32(hi - lo))
    sc = step if step is not None else max(f32(rmax / f32(65533.0)), f32(1e-30))
    inv = f32(f32(1.0) / sc)
    off, ey = 0.0, 0.0
    asm = abs(float(alpha) * float(sm))
    th = []
    for u, (v, lo, hi) in enumerate(vs):
        off += float(lo)
        mag = (float(max(abs(gt['tmin'][u]), abs(gt['tmax'][u]))) + asm * float(ct['th'][u].max()) + float(max(abs(lo), abs(hi)))) / float(sc)
        ey += 4.0 * U * mag + 3.0 * U * 65536.0
        y = ((v - lo).astype(f32) * inv).astype(f32)
        th.append(np.clip(np.rint(y).astype(np.int64), 0, 65535))
    off -= float(alpha) * float(ct['off'])
    err = gt['err'] + abs(float(alpha)) * float(ct['err']) + float(sc) * (nu * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * U * abs(off) + 1e-30
    return dict(th=th, off=f32(off), scale=sc, err=f32(err))


def run_config(rng, N=64):
    ncoord = 96
    sizes = [8, 8, 8, 8, 16, 16]
    levels = [make_units(rng, nu, ncoord) for nu in sizes]
    al = f32(rng.choice([-1, 1]) * 10.0 ** rng.uniform(-1.5, 0.7))
    regime = rng.choice(['generic', 'near', 'near'])
    wm = (rng.standard_normal(ncoord) * 10.0 ** rng.uniform(-2, 0.5)).astype(f32)
    if regime == 'near':
        wq = (float(al) * wm.astype(f64) * (1 + 10.0 ** rng.uniform(-6, -1) * rng.standard_normal(ncoord))).astype(f32)
    else:
        wq = (rng.standard_normal(ncoord) * 10.0 ** rng.uniform(-2, 0.5)).astype(f32)
    w_own = (wq - (al * wm).astype(f32)).astype(f32)       # q.rs:788 (the centre weight already f32)
    res = {}
    for tables in ('own', 'comb'):
        wref = [F(w_own[c]) if tables == 'own' else F(wq[c]) - F(al) * F(wm[c]) for c in range(ncoord)]
        # integer step
        nun = sum(sizes)
        budget = float(256 * IHMAX - 3 * nun)
        if tables == 'own':
            rsum = rmax = 0.0
            for units in levels:
                for fs in units:
                    r = 0.0
                    for (wi, e16, el, eh) in fs:
                        r += abs(float(w_own[wi])) * abs(float(eh) - float(el))
                    rmax = max(rmax, r)
                    rsum += r
            sigma = max(f32(max(rsum * (1.0 + 1.0 / 512.0) / budget, rmax * (1.0 + 1.0 / 512.0) / 65535.0)), f32(1e-30))
        else:
            gts = [group_tab(wq, units) for units in levels]
            cts = [build_lut(wm, units, None) for units in levels]
            ssum = smax = 0.0
            for gt, ct in zip(gts, cts):
                am = f32(al * ct['scale'])
                for u in range(len(gt['t'])):
                    _, lo, hi = unit_v(gt, ct, u, am)
                    r = float(f32(hi - lo))
                    ssum += r
                    smax = max(smax, r)
            sigma = max(f32(max(ssum * (1.0 + 1.0 / 512.0) / budget, smax * (1.0 + 1.0 / 512.0) / 65533.0)), f32(1e-30))
        for mode in ('float', 'int'):
            step = sigma if mode == 'int' else None
            adet = np.zeros(N, f32)
            edet = f32(0)
            Theta = np.zeros(N, np.int64)
            b = e = 0.0
            sref = [Fr(0)] * N
            for li, units in enumerate(levels):
                if tables == 'own':
                    lut = build_lut(w_own, units, step)
                else:
                    lut = combine_lut(gts[li], cts[li], al, step)
                S = np.zeros(N, np.int64)
                for u, fs in enumerate(units):
                    tau = [sum(wref[wi] * F(e16[c]) for (wi, e16, el, eh) in fs) for c in range(16)]
                    tauf = np.array([float(x) for x in tau])
                    e16s = float(lut['scale']) * lut['th'][u] - tauf
                    codes = rng.integers(0, 16, N)
                    q = N // 8
                    codes[q:2 * q] = int(np.argmax(e16s))
                    codes[2 * q:3 * q] = int(np.argmin(e16s))
                    codes[3 * q:4 * q] = int(np.argmax(tauf)) if li % 2 == 0 else int(np.argmin(tauf))
                    codes[4 * q:5 * q] = int(np.argmin(tauf)) if li % 2 == 0 else int(np.argmax(tauf))
                    S += lut['th'][u][codes]
                    for i in range(N):
                        sref[i] = sref[i] + tau[int(codes[i])]
                assert S.max() < 2 ** 24
                if mode == 'float':
                    pv = fma32(S.astype(f32), np.full(N, lut['scale'], f32), np.full(N, lut['off'], f32))
                    adet = (adet + pv).astype(f32)
                    edet = f32(edet + lut['err'])
                else:
                    Theta += S
                    b = b + float(lut['off'])
                    e = e + float(lut['err']) * (1.0 + 1e-6)
            if mode == 'int':
                assert Theta.max() <= THETA_MAX
                v = b + float(sigma) * (256.0 * (Theta // 256).astype(f64) + (Theta % 256).astype(f64))
                adet = v.astype(f32)
                edet = f32((e + (abs(b) + float(sigma) * THETA_MAX) * 2.0 ** -23) * (1.0 + 1e-6))
            viol, worst = 0, 0.0
            for i in range(N):
                d = abs(F(adet[i]) - sref[i])
                if d > F(edet):
                    viol += 1
                worst = max(worst, float(d) / float(edet))
            res[(tables, mode, str(regime))] = (N, viol, worst)
    return res


if __name__ == "__main__":
    ncfg = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    tot = {}
    for _ in range(ncfg):
        for k, (n, v, w) in run_config(rng).items():
            a = tot.get(k, [0, 0, 0.0])
            a[0] += n
            a[1] += v
            a[2] = max(a[2], w)
            tot[k] = a
    print("tables mode   regime     rows   violations   largest |adet - s_det| / edet")
    for k in sorted(tot):
        print(f"{k[0]:5s}  {k[1]:5s}  {k[2]:8s} {tot[k][0]:7d} {tot[k][1]:8d}        {tot[k][2]:.4f}")
