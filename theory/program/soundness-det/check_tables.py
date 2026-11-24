#!/usr/bin/env python3
"""Items 1 and 2: the deterministic tables against their error bounds, a numpy float32 transcription [model] of
kern.rs build_lut (lines 33-94), int_sigma (427-446), group_tab (its err, line 851), centre_tab (877-893),
det_spans (916-932) and combine_lut (952-1039), one part at a time. A unit has 1 to 4 fields on disjoint bits of its
nibble; a field's 16 values are f32. Reference values are f64 sums of exact f32 products (error below 1e-15 of the
magnitudes, against bounds of 1e-7 of them).
Claims checked on every part, for the two worst code choices (every unit at its largest signed error, and at its
smallest) and a random one:
 own tables, per entry:   |scale theta + lo_u - L_u(v)| <= scale/2 + 10.01 u Sa_u,   Sa_u = sum |w| max|E| (real)
 own, integer path:       |scale S + off32 - sum L| <= n scale/2 + 11.01 u Sa        (<= err32, the code's bound)
 own, f32 path:           |fma(S, scale, off32) - sum L| <= n scale/2 + 12.02 u Sa   (<= err32)
 combined, integer path:  |sc S + off32 - sum L| <= N_c                               (<= err32)
 combined, f32 path:      |fma(S, sc, off32) - sum L| <= N_c + u (|off| + sc S)       (<= err32)
 with N_c = 4.0001 u Sa_q + |alpha| (n sm/2 + 11.01 u Sa_m) + sc (n/2 + sum_u (u mag_u + 3.0001 u 65536)) + 1.0001 u |off|.
 With the common step no entry is clamped at 65535 (theta < 65535.5 before rounding)."""
import sys
import numpy as np
from fl32 import u, f32, fma32
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 21)
def unit_fields(k, positive):
    bits = rng.permutation(4)
    cuts = sorted(rng.choice([1, 2, 3], k - 1, replace=False)) if k > 1 else []
    out = []
    for g in np.split(bits, cuts):
        vals = rng.uniform(0.05 if positive else -1, 1, 2 ** len(g)) * 3.4 / k
        if rng.random() < 0.3: vals = np.round(vals * 8) / 8                       # short mantissas
        idx = sum(((np.arange(16) >> int(b)) & 1) << j for j, b in enumerate(g))
        out.append(vals.astype(f32)[idx])
    return out
def chain(W, E):
    T = np.zeros((len(W), 16), f32)
    for i in range(len(W)):
        t = np.zeros(16, f32)
        for w, e in zip(W[i], E[i]): t = fma32(np.full(16, w, f32), e, t)
        T[i] = t
    return T
def ideal(W, E):
    return np.array([sum(np.float64(w) * e.astype(np.float64) for w, e in zip(W[i], E[i])) for i in range(len(W))])
def sa_real(W, E):
    return np.array([sum(abs(np.float64(w)) * max(abs(np.float64(e.max())), abs(np.float64(e.min()))) for w, e in zip(W[i], E[i])) for i in range(len(W))])
def own_part(W, E, step):
    nu = len(W); T = chain(W, E)
    lo = np.zeros(nu, f32); hi = np.zeros(nu, f32); sa = np.zeros(nu, f32); r64 = np.zeros(nu)
    for i in range(nu):
        l = h = s = f32(0)
        for w, e in zip(W[i], E[i]):
            el, eh = e.min(), e.max(); a, b = w * el, w * eh
            l = l + min(a, b); h = h + max(a, b); s = s + abs(w) * max(abs(eh), abs(el))
            r64[i] += abs(np.float64(w)) * abs(np.float64(eh) - np.float64(el))
        lo[i], hi[i], sa[i] = l, h, s
    rmax = (hi - lo).max()
    if step == "common":
        budget = 256 * 8128 - 3 * nu
        step = max(f32(max(r64.sum() * (1 + 1 / 512) / budget, r64.max() * (1 + 1 / 512) / 65535.0)), f32(1e-30)) * f32(rng.choice([1.0, 1.0, 1.7, 13.0]))
    scale = step if step is not None else (rmax / f32(65535.0) if rmax > 0 else f32(1e-30))
    y = (T - lo[:, None]) * (f32(1.0) / scale)
    th = np.clip(np.rint(y.astype(np.float64)), 0, 65535)
    sabs = sa.astype(np.float64).sum(); off = lo.astype(np.float64).sum()
    err = nu * float(scale) * 0.5 * (1 + 1e-6) + (48 + 2 * nu) * u * sabs + 1e-30
    return dict(T=T, th=th, lo=lo, scale=scale, off32=f32(off), err32=f32(err), ymax=float(y.max()))
def weights(nu, ks, regime):
    mag = 10.0 ** rng.uniform(-5, 2)
    Wq = [[rng.standard_normal() * mag * 10.0 ** rng.uniform(-3 if regime == 1 else -1, 0) for _ in range(k)] for k in ks]
    if regime == 3: Wq = [[float(np.sign(w) * 2.0 ** np.round(np.log2(abs(w))) * (1 + 2.0 ** -23 * rng.integers(0, 4))) for w in ws] for ws in Wq]
    return [[f32(w) for w in ws] for ws in Wq]
def codes(dev):
    return [dev.argmax(1), dev.argmin(1), rng.integers(0, 16, dev.shape[0])]
st = {k: [0, 0, 0.0, 0.0] for k in ("own, a step per part, f32 path", "own, common step, integer path", "combined, a step per part, f32 path", "combined, common step, integer path")}
ent_bad = ent_n = 0; ent_worst = 0.0; clamp_hi = {k: 0 for k in st}; near_top = 0.0
def tally(key, actual, need, err32):
    s = st[key]; s[0] += 1; s[1] += (actual > need) + 2 ** 20 * (actual > err32)
    s[2] = max(s[2], actual / err32); s[3] = max(s[3], actual / need)
NP = int(sys.argv[2]) if len(sys.argv) > 2 else 2500
for trial in range(NP):
    nu = int(rng.choice([4, 8, 16, 32])); ks = [int(rng.integers(1, 5)) for _ in range(nu)]
    positive = rng.random() < 0.15
    E = [unit_fields(k, positive) for k in ks]
    regime = trial % 4
    W = weights(nu, ks, regime)
    L = ideal(W, E); Sa = sa_real(W, E)
    for mode, key in ((None, "own, a step per part, f32 path"), ("common", "own, common step, integer path")):
        p = own_part(W, E, mode); sc = float(p["scale"])
        val = sc * p["th"] + p["lo"].astype(np.float64)[:, None]
        dev = val - L
        ent_n += dev.size; b = sc / 2 + 10.01 * u * Sa[:, None]
        ent_bad += int((np.abs(dev) > b).sum()); ent_worst = max(ent_worst, float((np.abs(dev) / b).max()))
        clamp_hi[key] += int((p["th"] == 65535).sum())
        if mode == "common": near_top = max(near_top, p["ymax"])
        for c in codes(dev):
            S = p["th"][np.arange(nu), c].sum(); tr = L[np.arange(nu), c].sum()
            if mode is None:
                pv = float(fma32(f32(S), p["scale"], p["off32"]))
                tally(key, abs(pv - tr), nu * sc / 2 + 12.02 * u * Sa.sum(), float(p["err32"]))
            else:
                tally(key, abs(sc * S + float(p["off32"]) - tr), nu * sc / 2 + 11.01 * u * Sa.sum(), float(p["err32"]))
    # combined tables: the group's table from wq, the centre's stored table from wm, alpha
    Wm = weights(nu, ks, regime)
    al = f32(rng.standard_normal() * 10.0 ** rng.uniform(-2, 3))
    if regime == 2:    # the query nearly cancels alpha times the centre
        W = [[f32(float(al) * float(wm) * (1 + rng.standard_normal() * 10.0 ** rng.uniform(-7, -3))) for wm in ws] for ws in Wm]
    Tq = chain(W, E); Saq = sa_real(W, E); Sam = sa_real(Wm, E)
    gterr = 8.0 * u * sum(abs(np.float64(w)) * float(max(abs(e.max()), abs(e.min()))) for i in range(nu) for w, e in zip(W[i], E[i])) * (1 + 1e-6)
    ct = own_part(Wm, E, None); sm = ct["scale"]; thm = ct["th"].astype(f32)
    am = al * sm; asm = abs(float(al) * float(sm))
    V = fma32(-thm, np.full((nu, 16), am, f32), Tq)
    lo, hi = V.min(1), V.max(1); rng_u = (hi - lo)
    Lc = np.array([sum((np.float64(wq) - np.float64(al) * np.float64(wm)) * e.astype(np.float64) for wq, wm, e in zip(W[i], Wm[i], E[i])) for i in range(nu)])
    for mode, key in ((None, "combined, a step per part, f32 path"), ("common", "combined, common step, integer path")):
        if mode is None: sc32 = max(rng_u.max() / f32(65533.0), f32(1e-30))
        else:
            budget = 256 * 8128 - 3 * nu
            sc32 = max(f32(max(rng_u.astype(np.float64).sum() * (1 + 1 / 512) / budget, float(rng_u.max()) * (1 + 1 / 512) / 65533.0)), f32(1e-30)) * f32(rng.choice([1.0, 1.0, 1.7, 13.0]))
        sc = float(sc32)
        y = (V - lo[:, None]) * (f32(1.0) / sc32)
        th = np.clip(np.rint(y.astype(np.float64)), 0, 65535)
        clamp_hi[key] += int((y.astype(np.float64) >= 65535.5).sum())
        mag = (np.maximum(np.abs(Tq.min(1)), np.abs(Tq.max(1))).astype(np.float64) + asm * ct["th"].max(1) + np.maximum(np.abs(lo), np.abs(hi)).astype(np.float64)) / sc
        ey = (4.0 * u * mag + 3.0 * u * 65536.0).sum()
        off = lo.astype(np.float64).sum() - float(al) * float(ct["off32"])
        err32 = float(f32(gterr + abs(float(al)) * float(ct["err32"]) + sc * (nu * 0.5 * (1 + 1e-6) + ey) + 4.0 * u * abs(off) + 1e-30))
        Nc = 4.0001 * u * Saq.sum() + abs(float(al)) * (nu * float(sm) / 2 + 11.01 * u * Sam.sum()) + sc * (nu / 2 + (u * mag + 3.0001 * u * 65536).sum()) + 1.0001 * u * abs(off)
        dev = sc * th + lo.astype(np.float64)[:, None] - Lc
        for c in codes(dev):
            S = th[np.arange(nu), c].sum(); tr = Lc[np.arange(nu), c].sum() ; o32 = f32(off)
            if mode is None:
                pv = float(fma32(f32(S), sc32, o32))
                tally(key, abs(pv - tr), Nc + u * (abs(off) + sc * S), err32)
            else:
                tally(key, abs(sc * S + float(o32) - tr), Nc, err32)
print(f"own tables, per entry: {ent_n} entries; above scale/2 + 10.01 u Sa_u: {ent_bad}; largest |error| / that bound: {ent_worst:.4f}")
for k, s in st.items():
    print(f"{k:38s}: {s[0]} (part, code) cases; above the proved bound: {s[1] % 2 ** 20}; above the code's err: {s[1] // 2 ** 20}; largest error / err {s[2]:.4f}; largest error / proved bound {s[3]:.4f}; entries clamped at 65535: {clamp_hi[k]}")
print(f"own tables, common step: largest entry before rounding {near_top:.1f} (clamp at 65535)")
