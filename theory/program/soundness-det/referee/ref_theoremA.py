"""Referee's end-to-end check of Theorem A (CLAIMS.md section A), own transcription of the code at HEAD, not ../fl32.py
and not any of the claimant's scripts. One small index per trial (n = 32, one group, one cluster):
  int8 basis and its inverse      mod.rs 690-755 (int8_basis, quant_basis; the inverse by numpy, then the coded e_inv)
  tree tables, allocation, units  mod.rs 272-299, 316-366, 541-589, 816-833
  key, item scale, m.r            index.rs 15-28; q.rs 1591-1595
  rows -> z~, the encoder         mod.rs 1605-1629, 1689-1747
  cluster data                    mod.rs 1887-1931
  query weights, dwa, ewdet, fixed  q.rs 462-498, 513, 761-792 (dot32 as q.rs 730-753 for n = 32)
  own tables                      kern.rs 33-94 (build_lut, a step per part)
  combined tables                 kern.rs 833-852, 877-893, 952-1039 (group_tab, centre_tab, combine_lut)
  the f32 level                   q.rs 1926, 1939-1962
Every f32 operation is an exact rational operation followed by one rounding (rnd.f32); f64 operations are Python floats.
Checked per (row, level, table kind, alpha), in exact rationals:
  (T)  lb <= q.x <= ub   (dial = 1)
  (I)  the decomposition  q.x = q.m + a m.r + eta sum Dsig_c V_c + Dv*.E + D.eps  (an identity: tests the transcription)
  (N)  each error term against the allowance the claims assign to it:
       N1 = |a| |mr - m.r|            vs  T1 = |a| mn (DA + xi)
       N2 = |D.eps|                   vs  T2 = e_inv (qn + |a| mn) rmax
       N3 = |Dv*.E|                   vs  G3 = dwa rho c6
       N4 = eta |sum (Dsig_c - w_c) V_c|   vs  s ewdet      (w_c: the f32 weights own tables use; wq - a wm combined)
       N5 = eta |A - sum w_c V_c|     vs  s edet
       N6 = |qm - q.m|                vs  4e-6
  (A4a) dwa >= |D (qv - a mv)| and (A4b) rho >= rho_e, exactly.
Regimes: natural alpha; alpha scaled up to 1e4; a query aligned with a row's coding error after tuning the level's
weights so that the row's norm code is tight (N3 -> G3); rows past norm 1 along the centre (key clamp, xi > 0); tree
tables stretched to a decoded maximum of 3.49."""
import sys, math, random
from fractions import Fraction as Fr
import numpy as np
from rnd import f32, f64, add32, sub32, mul32, div32, fma32, sqrt32

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 7
TRIALS = int(sys.argv[2]) if len(sys.argv) > 2 else 24
rng = np.random.default_rng(SEED)
N = 32
U = 2.0 ** -24
DA = 0.5 / 32767.0 + 5e-7
OFF = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 18]
TREE_DEPTHS = [1, 2, 4]
MAX_STAGES = 4
C6 = f32(add32(1.0, f32(1e-6)))            # 1.0 + 1e-6 in f32 (q.rs 1637)
assert C6 == 1 + 2.0 ** -20

# ---------------------------------------------------------------- tree tables (DetTab::new)
def det_tab(stretch):
    xs = np.sort(np.random.default_rng(99).standard_normal(200000))
    ns = len(xs)
    e4 = [float(xs[(ns * k) // 16]) for k in range(1, 16)]
    edges = {0: [], 4: e4, 2: e4[3::4], 1: [e4[7]]}
    cent = {0: [0.0]}
    for b in (1, 2, 4):
        idx = np.searchsorted(np.array(edges[b]), xs, side="left")   # partition_point(e < x)
        cent[b] = [f32(float(xs[idx == i].mean()) * stretch) for i in range(1 << b)]
    edges = {b: [e * stretch for e in edges[b]] for b in edges}
    xs = xs * stretch
    delta = {j: [0.0] * 4 for j in (1, 2, 4)}
    d = {j: [1.0] * 5 for j in (0, 1, 2, 4)}
    for j in TREE_DEPTHS:
        idx = np.searchsorted(np.array(edges[j]), xs, side="left")
        r = xs - np.array(cent[j])[idx]
        d[j][0] = float((r * r).mean())
        for st in range(MAX_STAGES):
            dl = f32(float(np.abs(r).mean()))
            delta[j][st] = dl
            r = r - np.where(r >= 0, dl, -dl)
            d[j][st + 1] = float((r * r).mean())
    top = max(max(abs(v) for v in cent[j]) + sum(abs(v) for v in delta[j]) for j in TREE_DEPTHS)
    assert top < 3.5, top
    return dict(cent=cent, edges=edges, delta=delta, d=d, top=top)

def tab_index(t, b, u):
    e = t["edges"][b]
    lo = 0
    while lo < len(e) and e[lo] < u:
        lo += 1
    return lo

# ---------------------------------------------------------------- allocation (det_alloc_tree) and packing (Part::pack)
def det_alloc(lam, q, t, dlv):
    n = len(lam)
    a = [math.sqrt(q[c] * lam[c]) for c in range(n)]
    st = [(0, 0)] * n
    sd = lambda s: math.sqrt(t["d"][s[0]][s[1]])
    used = 0; moves = []; states = []
    for lb in dlv:
        mv = []
        while used < 8 * lb:
            rem = 8 * lb - used
            best = None
            for k in TREE_DEPTHS:
                if k > rem: continue
                for c in range(n):
                    s = st[c]
                    if s[0] >= k or s[1] > 0: continue
                    gpb = a[c] * (sd(s) - math.sqrt(t["d"][k][0])) / k
                    if best is None or gpb > best[0]:
                        best = (gpb, ("T", c, s[0], k), k)
            for c in range(n):
                s = st[c]
                if s[0] == 0 or s[1] >= MAX_STAGES: continue
                gpb = a[c] * (sd(s) - sd((s[0], s[1] + 1)))
                if best is None or gpb > best[0]:
                    best = (gpb, ("R", c, s[0], s[1]), 1)
            _, m, k = best
            if m[0] == "T": st[m[1]] = (m[3], 0)
            else: st[m[1]] = (st[m[1]][0], st[m[1]][1] + 1)
            used += k; mv.append(m)
        moves.append(mv); states.append(list(st))
    return moves, states

def pack(moves, t):
    """Fields (widx, nb, off, unit, vals16) and units (lists of field indices) of one part."""
    fields = []
    for m in moves:
        if m[0] == "T":
            _, c, frm, to = m
            exp = [0.0] * 16
            for i in range(1 << to):
                exp[i] = sub32(t["cent"][to][i], t["cent"][frm][i >> (to - frm)])   # f32 subtraction (mod.rs 820)
            fields.append(dict(widx=c, nb=to, kind=("T", to), exp=exp))
        else:
            _, c, j, r = m
            dl = t["delta"][j][r]
            exp = [0.0] * 16; exp[0] = -dl; exp[1] = dl
            fields.append(dict(widx=c, nb=1, kind=("R",), exp=exp))
    by = {1: [], 2: [], 4: []}
    for i, f in enumerate(fields): by[f["nb"]].append(i)
    units = [[i] for i in by[4]]
    twos, ones = by[2], by[1]
    k = 0; oi = 0
    while k + 1 < len(twos):
        units.append([twos[k], twos[k + 1]]); k += 2
    if k < len(twos):
        if oi + 2 > len(ones): return None
        units.append([twos[k], ones[oi], ones[oi + 1]]); oi += 2
    while oi < len(ones):
        if oi + 4 > len(ones): return None
        units.append(ones[oi:oi + 4]); oi += 4
    for u, fs in enumerate(units):
        off = 0
        for fi in fs:
            fields[fi]["unit"] = u; fields[fi]["off"] = off; off += fields[fi]["nb"]
        if off != 4: return None
    for f in fields:
        mask = (1 << f["nb"]) - 1
        f["e"] = [f["exp"][(k >> f["off"]) & mask] for k in range(16)]
        f["lo"] = min(f["e"]); f["hi"] = max(f["e"])
    if len(units) % 4: return None
    return dict(fields=fields, units=units)

# ---------------------------------------------------------------- tables
def build_lut(w, part, step=None):
    """kern.rs 33-94. Returns theta[u][16] (ints), off32, scale, err32, and for the referee Sa (exact)."""
    tabs = []; rmax = 0.0; sabs = 0.0; off = 0.0
    for fs in part["units"]:
        t = [0.0] * 16; sa = lo = hi = 0.0
        for fi in fs:
            f = part["fields"][fi]; ww = w[f["widx"]]
            t = [fma32(ww, f["e"][k], t[k]) for k in range(16)]
            a, b = mul32(ww, f["lo"]), mul32(ww, f["hi"])
            lo = add32(lo, min(a, b)); hi = add32(hi, max(a, b))
            sa = add32(sa, mul32(abs(ww), max(abs(f["hi"]), abs(f["lo"]))))
        rmax = max(rmax, sub32(hi, lo))
        sabs += sa; off += lo
        tabs.append([sub32(t[k], lo) for k in range(16)])
    scale = step if step is not None else (div32(rmax, 65535.0) if rmax > 0 else f32(1e-30))
    inv = div32(1.0, scale)
    theta = []
    for t in tabs:
        row = []
        for k in range(16):
            y = mul32(t[k], inv)
            q = int(np.rint(y))                      # cvtps_epi32: round to nearest even
            row.append(min(max(q, 0), 65535))
        theta.append(row)
    nu = len(part["units"])
    err = nu * scale * 0.5 * (1.0 + 1e-6) + (48.0 + 2.0 * nu) * U * sabs + 1e-30
    return dict(theta=theta, off=f32(off), scale=scale, err=f32(err))

def group_tab(w, part):
    T = []; sabs = 0.0
    for fs in part["units"]:
        t = [0.0] * 16
        for fi in fs:
            f = part["fields"][fi]; ww = w[f["widx"]]
            t = [fma32(ww, f["e"][k], t[k]) for k in range(16)]
            sabs += abs(ww) * max(abs(f["hi"]), abs(f["lo"]))
        T.append(t)
    return dict(t=T, tmin=[min(t) for t in T], tmax=[max(t) for t in T], err=8.0 * U * sabs * (1.0 + 1e-6))

def centre_tab(wm, part):
    l = build_lut(wm, part)
    return dict(th=l["theta"], tmax=[max(r) for r in l["theta"]], step=l["scale"], off=float(l["off"]), err=float(l["err"]))

def combine_lut(gt, ct, part, alpha, step=None):
    nu = len(part["units"]); sm = ct["step"]
    am = mul32(alpha, sm)
    V = []; los = []; his = []; rmax = 0.0
    for u in range(nu):
        v = [f32(Fr(gt["t"][u][k]) - Fr(ct["th"][u][k]) * Fr(am)) for k in range(16)]       # fnmadd
        V.append(v); los.append(min(v)); his.append(max(v))
        rmax = max(rmax, sub32(max(v), min(v)))
    sc = step if step is not None else max(div32(rmax, 65533.0), f32(1e-30))
    inv = div32(1.0, sc)
    off = 0.0; ey = 0.0; asm = abs(alpha * sm); theta = []
    for u in range(nu):
        lo, hi = los[u], his[u]
        off += lo
        mag = (max(abs(gt["tmin"][u]), abs(gt["tmax"][u])) + asm * ct["tmax"][u] + max(abs(lo), abs(hi))) / sc
        ey += 4.0 * U * mag + 3.0 * U * 65536.0
        row = []
        for k in range(16):
            y = mul32(sub32(V[u][k], lo), inv)
            row.append(min(max(int(np.rint(y)), 0), 65535))
        theta.append(row)
    off -= alpha * ct["off"]
    err = gt["err"] + abs(alpha) * ct["err"] + sc * (nu * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * U * abs(off) + 1e-30
    return dict(theta=theta, off=f32(off), scale=sc, err=f32(err))

# ---------------------------------------------------------------- one index
def f16v(v):
    return [float(x) for x in np.asarray(v, np.float64).astype(np.float16)]

def make_index(stretch, cond, clampy):
    t = det_tab(stretch)
    n = N
    # group: basis, scales, weights, plan
    while True:
        Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
        Vf = (Q * np.exp(rng.uniform(0, math.log(cond), n))) @ np.linalg.qr(rng.standard_normal((n, n)))[0] if cond > 1 else Q
        Vf = Vf / np.linalg.norm(Vf, axis=0)
        Vf = Vf.astype(np.float32).astype(np.float64)
        vsc = [float(np.abs(Vf[:, c]).max() / 127.0) for c in range(n)]
        v8 = [[int(min(max(round(Vf[i, c] / vsc[c]), -127), 127)) for i in range(n)] for c in range(n)]   # v8[c][i]
        vq = np.array([[v8[c][i] * vsc[c] for c in range(n)] for i in range(n)])
        X = np.linalg.inv(vq)
        for _ in range(3):
            X = X @ (2 * np.eye(n) - vq @ X)
        Tm = vq @ X
        defect = math.sqrt(float(((Tm - np.eye(n)) ** 2).sum()))
        e_inv = defect * (1.0 + 1e-6) + 1e-12
        lam = np.sort(10.0 ** rng.uniform(-3.2, -1.0, n))[::-1].copy()
        prof = 10.0 ** rng.uniform(-3.5, -1.0, n)
        dlv = [4, 8, 12]
        moves, states = det_alloc(list(lam), list(prof), t, dlv)
        parts = [pack(m, t) for m in moves]
        if all(p is not None for p in parts): break
    sig = [f32(math.sqrt(l)) for l in lam]
    lamsum = f32(float(lam.sum()))
    d = [[f32(((lam[c] * t["d"][states[l][c][0]][states[l][c][1]] + 1e-10) / (prof[c] + 1e-10)) ** 0.25) for c in range(n)] for l in range(len(dlv))]
    pconst = []
    for l in range(len(dlv)):
        s = sum(lam[c] * t["d"][states[l][c][0]][states[l][c][1]] / (d[l][c] * d[l][c]) for c in range(n))
        pconst.append(f32(math.sqrt(s / lamsum)))
    # centre: int8 times a scale, as f32 (index.rs 124); norm <= 1.09
    mdir = rng.standard_normal(n); mdir /= np.linalg.norm(mdir)
    mnorm = rng.choice([0.55, 0.8, 0.97, 1.0, 1.08])
    msc = float(np.abs(mdir).max() * mnorm / 127.0)
    m = [f32(int(round(v * mnorm / msc)) * msc) for v in mdir]
    mn = math.sqrt(sum(x * x for x in m))
    assert 0 < mn <= 1.09
    mhat = [x / mn for x in m]
    # rows: f16, around the centre direction; some past norm 1 along the centre (key clamp)
    nrows = 40
    rows = []
    for i in range(nrows):
        g = np.sqrt(lam) * rng.standard_normal(n) * rng.choice([0.3, 1.0, 1.0, 2.0])
        x = np.array(mhat) * rng.uniform(0.6, 1.0) + Vf @ g
        x /= np.linalg.norm(x)
        if clampy and i % 4 == 0:
            x = np.array(mhat) * (1 + rng.choice([1e-5, 1.2e-4, 3e-4, 2e-3])) + 1e-5 * rng.standard_normal(n)
        elif i % 9 == 0:
            x = np.array(m) / max(mn, 1.0) + 1e-4 * rng.standard_normal(n)        # next to the centre
        rows.append(f16v(x))
    # rows_of: keys, clamp excess, residuals, z~
    kx = 0.0; keys = []
    for x in rows:
        a = 0.0
        for xi, mh in zip(x, mhat): a += xi * mh
        key = int(round(min(max(a, -1.0), 1.0) * 32767.0))
        ex = max(abs(a) - 1.0, 0.0) * (1.0 + 2.0 * 2.0 ** -52)
        kx = max(kx, ex); keys.append(key)
    x2max = 0.0; rmat = []
    for x in rows:
        nx = 0.0
        for xv in x: nx += xv * xv
        x2max = max(x2max, nx - 1.0)
        rmat.append([xv - mv for xv, mv in zip(x, m)])
    x2 = 1.0 + x2max * (1.0 + 1e-9) + 1e-12
    Z = np.array(rmat) @ X.T                       # z_i = X r_i, f64 (any summation order)
    mn32 = f32(mn)
    # item scale and m.r (index.rs 24-28, q.rs 1591-1595)
    svec = []; mrs = []
    for key in keys:
        a = div32(float(key), 32767.0)
        s2 = sub32(add32(1.0, mul32(mn32, mn32)), mul32(mul32(2.0, mn32), a))
        svec.append(sqrt32(div32(max(s2, f32(1e-12)), lamsum)))
        mrs.append(sub32(mul32(mn32, a), mul32(mn32, mn32)))
    return dict(t=t, v8=v8, vsc=vsc, X=X, e_inv=e_inv, sig=sig, lamsum=lamsum, d=d, pconst=pconst, parts=parts, m=m, mn=mn,
                mn32=mn32, mhat=mhat, rows=rows, keys=keys, kx=kx, x2=x2, Z=Z, svec=svec, mrs=mrs, nl=len(dlv))

def encode(ix, kmin=None):
    """encode_cluster (mod.rs 1689-1747) for the deterministic levels. Returns per row and level: nibbles per unit,
    the norm code or escape value, and (referee) the exact decoded values V_c."""
    n = N; t = ix["t"]; out = []
    kraws = [[] for _ in range(ix["nl"])]
    for i, key in enumerate(ix["keys"]):
        z = ix["Z"][i]; s = ix["svec"][i]
        val = [0.0] * n; valx = [Fr(0)] * n; lev = []
        for l in range(ix["nl"]):
            part = ix["parts"][l]; nib = [0] * len(part["units"])
            for f in part["fields"]:
                c = f["widx"]
                u = float(z[c]) / (ix["sig"][c] * s)
                if f["kind"][0] == "T": code = tab_index(t, f["kind"][1], u)
                else: code = 1 if u - val[c] >= 0.0 else 0
                val[c] += f["e"][code << f["off"]]
                valx[c] += Fr(f["e"][code << f["off"]])
                nib[f["unit"]] |= code << f["off"]
            rho2 = 0.0
            for c in range(n):
                e = float(z[c]) - s * ix["sig"][c] * val[c]
                q = e / ix["d"][l][c]
                rho2 += q * q
            rho = math.sqrt(rho2)
            need = rho * (1.0 + 1e-6) + 1e-12
            pred = mul32(ix["pconst"][l], s)
            kraw = math.ceil(math.log2(max(rho, 1e-30) / pred) * 16.0)
            kraws[l].append(kraw)
            lev.append(dict(nib=nib, need=need, pred=pred, kraw=kraw, V=list(valx)))
        out.append(lev)
    if kmin is None:
        kmin = [int(math.floor(np.quantile(k, 0.5))) - 7 for k in kraws]
    ntab = [[f32(2.0 ** ((OFF[c] + kmin[l]) / 16.0)) for c in range(15)] for l in range(ix["nl"])]
    for lev in out:
        for l, e in enumerate(lev):
            k = int(max(e["kraw"], -1e6)) - kmin[l]
            code = 15
            if k <= OFF[14]:
                cc = next(j for j, o in enumerate(OFF) if o >= k)
                while cc < 15 and mul32(e["pred"], ntab[l][cc]) < e["need"]: cc += 1
                code = cc
            if code == 15:
                lv = math.log2(max(e["need"], 2.0 ** -60))
                r = 2.0 ** (math.ceil(lv * 16.0) / 16.0)
                while r < e["need"]: r *= 2.0 ** (1.0 / 16.0)
                v = f32(r)
                while v < e["need"]: v = mul32(v, f32(1.0001))
                e["esc"] = v
            e["code"] = code
    ix["enc"] = out; ix["ntab"] = ntab; ix["kmin"] = kmin

def cluster_info(ix):
    n = N
    mv = []
    for c in range(n):
        s = 0.0
        for i in range(n): s += ix["v8"][c][i] * ix["m"][i]
        mv.append(ix["vsc"][c] * s)
    wm1 = [f32(mv[c] * ix["sig"][c]) for c in range(n)]
    bm = []
    for l in range(ix["nl"]):
        b = 0.0
        for c in range(n):
            dd = ix["d"][l][c]
            b += mv[c] * mv[c] * dd * dd
        bm.append(b)
    s = 0.0
    for x in wm1: s += abs(x)
    l1m0 = f32(s * 1.001)
    mv32 = [f32(x) for x in mv]
    da = DA + ix["kx"]
    rmax = 0.0
    for key in ix["keys"]:
        al = key / 32767.0 - da
        rmax = max(rmax, math.sqrt(max(ix["x2"] + ix["mn"] * ix["mn"] - 2.0 * ix["mn"] * al, 0.0)))
    wm = [mul32(mv32[c], ix["sig"][c]) for c in range(n)]                    # Cl2::wm (mod.rs 1288)
    ix.update(mv=mv, bm=bm, l1m0=l1m0, mv32=mv32, da=da, rmax=rmax, wm=wm, ctab=[centre_tab(wm, p) for p in ix["parts"]])

def dot32(a, b):
    """q.rs 730-753 for n = 32: two fused steps into each of 16 lanes of acc[0], then f64 sums (pairwise by halves)."""
    lanes = [fma32(a[16 + k], b[16 + k], fma32(a[k], b[k], 0.0)) for k in range(16)]
    v = [lanes[k] + lanes[k + 8] for k in range(8)]
    v = [v[k] + v[k + 4] for k in range(4)]
    v = [v[k] + v[k + 2] for k in range(2)]
    return v[0] + v[1]

def query_setup(ix, q):
    n = N
    qn = math.sqrt(sum(x * x for x in q))
    qvx = [sum(Fr(ix["v8"][c][i]) * Fr(q[i]) for i in range(n)) * Fr(ix["vsc"][c]) for c in range(n)]   # exact V^T q
    qv = [f64(x) for x in qvx]                                              # one rounding (q.rs 326)
    wq = [f32(qv[c] * ix["sig"][c]) for c in range(n)]
    cq = []; qvd2 = []
    for l in range(ix["nl"]):
        acc = [0.0] * 4; row = []
        for c in range(n):
            d2 = ix["d"][l][c] * ix["d"][l][c]
            acc[c % 4] += qv[c] * qv[c] * d2
            row.append(f32(qv[c] * d2))
        cq.append((acc[0] + acc[1]) + (acc[2] + acc[3])); qvd2.append(row)
    l1det = 0.0
    for x in wq: l1det += abs(x)
    qm64 = 0.0
    for a, b in zip(q, ix["m"]): qm64 += a * b
    return dict(q=q, qn=qn, qv=qv, qvx=qvx, wq=wq, cq=cq, qvd2=qvd2, l1det=l1det, qm=f32(qm64),
                gtab=[group_tab(wq, p) for p in ix["parts"]])

def cluster_q(ix, gq, alr):
    n = N; a = alr
    e = max(n // 64 + 8, 70.0) * U
    dwa = []
    for l in range(ix["nl"]):
        aqm = dot32(ix["mv32"], gq["qvd2"][l])
        dw2 = gq["cq"][l] - 2.0 * a * aqm + a * a * ix["bm"][l] + 2.0 * abs(a) * e * math.sqrt(ix["bm"][l] * gq["cq"][l])
        dwa.append(f32(math.sqrt(max(dw2, 0.0) + 1e-12 * gq["cq"][l]) * (1.0 + 1e-7)))
    w = [sub32(gq["wq"][c], mul32(alr, mul32(ix["mv32"][c], ix["sig"][c]))) for c in range(n)]
    ewdet = f32(12.0 * U * (gq["l1det"] + abs(a) * ix["l1m0"]) + 1e-30)
    fixed64 = abs(a) * ix["mn"] * ix["da"] + ix["e_inv"] * (gq["qn"] + abs(a) * ix["mn"]) * ix["rmax"] + 4e-6
    return dict(alr=alr, dwa=dwa, w=w, ewdet=ewdet, fixed=f32(fixed64))

IHMAX = 8128
def int_sigma(w, parts):
    """kern.rs 427-446 (own tables)."""
    units = sum(len(p["units"]) for p in parts); assert units <= 64
    rmax = 0.0; rsum = 0.0
    for p in parts:
        for fs in p["units"]:
            r = 0.0
            for fi in fs:
                f = p["fields"][fi]
                r += abs(w[f["widx"]]) * abs(f["hi"] - f["lo"])
            rmax = max(rmax, r); rsum += r
    budget = float(256 * IHMAX - 3 * units)
    return max(f32(max(rsum * (1.0 + 1.0 / 512.0) / budget, rmax * (1.0 + 1.0 / 512.0) / 65535.0)), f32(1e-30))

def det_sigma(gts, cts, parts, alpha):
    """det_spans (kern.rs 916-932) and the step of CQ2::enable_int (q.rs 716-719) (combined tables)."""
    s = 0.0; m = 0.0; units = sum(len(p["units"]) for p in parts)
    for gt, ct, p in zip(gts, cts, parts):
        am = mul32(alpha, ct["step"])
        for u in range(len(p["units"])):
            v = [f32(Fr(gt["t"][u][k]) - Fr(ct["th"][u][k]) * Fr(am)) for k in range(16)]
            r = sub32(max(v), min(v)); s += r; m = max(m, r)
    budget = float(256 * IHMAX - 3 * units)
    return max(f32(max(s * (1.0 + 1.0 / 512.0) / budget, m * (1.0 + 1.0 / 512.0) / 65533.0)), f32(1e-30))

# ---------------------------------------------------------------- the check
stats = dict(cases=0, viol=0, ident=0, a4a=0, a4b=0, maxtot=0.0, r=[0.0] * 7, tight=0.0, rows_clamped=0, esc=0, mina4a=9.0, mina4b=9.0,
             n45=0.0, over=[0] * 7, b1=0, b1max=0.0, b1maxfull=0.0, clamp=0, icases=0, thmax=0)
def check(ix, gq, cq, own, rows=None, tag=""):
    n = N; alr = Fr(cq["alr"]); m = [Fr(x) for x in ix["m"]]; q = [Fr(x) for x in gq["q"]]
    Vr = [[Fr(ix["v8"][c][i]) * Fr(ix["vsc"][c]) for i in range(n)] for c in range(n)]     # V_c as rationals
    mvx = [sum(Vr[c][i] * m[i] for i in range(n)) for c in range(n)]
    dvx = [gq["qvx"][c] - alr * mvx[c] for c in range(n)]                                  # Dv* = V^T (q - a m)
    Delta = [q[i] - alr * m[i] for i in range(n)]
    qmx = sum(a * b for a, b in zip(q, m)); mm = sum(a * a for a in m)
    if own: wbar = [Fr(x) for x in cq["w"]]
    else: wbar = [Fr(gq["wq"][c]) - alr * Fr(ix["wm"][c]) for c in range(n)]
    luts = []
    for l in range(ix["nl"]):
        luts.append(build_lut(cq["w"], ix["parts"][l]) if own else combine_lut(gq["gtab"][l], ix["ctab"][l], ix["parts"][l], cq["alr"]))
    # the integer path's tables: one step sigma for the cluster's deterministic levels (Lemmas B1, B2)
    if own:
        sigma = int_sigma(cq["w"], ix["parts"])
        iluts = [build_lut(cq["w"], p, step=sigma) for p in ix["parts"]]
    else:
        sigma = det_sigma(gq["gtab"], ix["ctab"], ix["parts"], cq["alr"])
        iluts = [combine_lut(gq["gtab"][l], ix["ctab"][l], ix["parts"][l], cq["alr"], step=sigma) for l in range(ix["nl"])]
    stats["clamp"] += sum(th == 65535 for lt in iluts for row in lt["theta"] for th in row)
    stats["thmax"] = max(stats["thmax"], max(th for lt in iluts for row in lt["theta"] for th in row))
    # A4a: dwa >= |D (qv - a mv)| with the f64 numbers the code holds
    for l in range(ix["nl"]):
        W2 = sum((Fr(ix["d"][l][c]) * (Fr(gq["qv"][c]) - alr * Fr(ix["mv"][c]))) ** 2 for c in range(n))
        if Fr(cq["dwa"][l]) ** 2 < W2: stats["a4a"] += 1
        if W2 > 0: stats["mina4a"] = min(stats["mina4a"], cq["dwa"][l] / math.sqrt(float(W2)) - 1)
    for i in (rows if rows is not None else range(len(ix["rows"]))):
        x = [Fr(v) for v in ix["rows"][i]]
        truth = sum(a * b for a, b in zip(q, x))
        r = [x[k] - m[k] for k in range(n)]
        z = [Fr(float(v)) for v in ix["Z"][i]]
        eps = [r[k] - sum(Vr[c][k] * z[c] for c in range(n)) for k in range(n)]
        s = ix["svec"][i]; sx = Fr(s); mr = ix["mrs"][i]
        mrx = sum(a * b for a, b in zip(m, r))
        P = fma32(cq["alr"], mr, gq["qm"])
        adet = 0.0; edet = 0.0; Theta = 0; Bl = 0.0; dl = 0.0
        for l in range(ix["nl"]):
            e = ix["enc"][i][l]; lut = luts[l]
            # (1) of Lemma 1.6.1 with the built B_l (q.rs 1710) and delta_l (q.rs 1711), against delta0 = delta_l / (1 + 1e-6)^2
            Theta += sum(iluts[l]["theta"][u][e["nib"][u]] for u in range(len(e["nib"])))
            Bl = Bl + iluts[l]["off"]; dl = dl + iluts[l]["err"] * (1.0 + 1e-6)
            shat = sum(wbar[c] * e["V"][c] for c in range(n))
            dev = abs(Fr(sigma) * Theta + Fr(Bl) - shat)
            d0 = Fr(dl) / (1 + Fr(1, 10 ** 6)) ** 2
            stats["icases"] += 1; stats["b1"] += dev > d0
            stats["b1max"] = max(stats["b1max"], float(dev / d0)); stats["b1maxfull"] = max(stats["b1maxfull"], float(dev / Fr(dl)))
            S = sum(lut["theta"][u][e["nib"][u]] for u in range(len(e["nib"])))
            pv = fma32(float(S), lut["scale"], lut["off"])
            adet = add32(adet, pv)
            edet = add32(edet, lut["err"])
            if e["code"] == 15: rho = e["esc"]; stats["esc"] += 1
            else: rho = mul32(mul32(ix["pconst"][l], s), ix["ntab"][l][e["code"]])
            sa = mul32(s, adet)
            est = add32(P, sa)
            fl = mul32(f32(16.0 * U), add32(abs(P), abs(sa)))
            e2 = add32(edet, cq["ewdet"])
            hh = add32(mul32(mul32(cq["dwa"][l], rho), C6), add32(cq["fixed"], fma32(s, e2, fl)))
            lb = sub32(est, hh); ub = add32(est, mul32(hh, 1.0))
            stats["cases"] += 1
            if not (Fr(lb) <= truth <= Fr(ub)): stats["viol"] += 1
            # the decomposition and the terms
            V = e["V"]
            E = [z[c] - sx * Fr(ix["sig"][c]) * V[c] for c in range(n)]
            dsig = [dvx[c] * Fr(ix["sig"][c]) for c in range(n)]
            main = sum(dvx[c] * E[c] for c in range(n)); bas = sum(Delta[k] * eps[k] for k in range(n))
            ident = qmx + alr * mrx + sx * sum(dsig[c] * V[c] for c in range(n)) + main + bas
            if ident != truth: stats["ident"] += 1
            N1 = abs(alr) * abs(Fr(mr) - mrx); N2 = abs(bas); N3 = abs(main)
            N4 = sx * abs(sum((dsig[c] - wbar[c]) * V[c] for c in range(n)))
            N5 = sx * abs(Fr(adet) - sum(wbar[c] * V[c] for c in range(n)))
            N6 = abs(Fr(gq["qm"]) - qmx)
            T1 = abs(alr) * Fr(ix["mn"]) * Fr(ix["da"]); T2 = Fr(ix["e_inv"]) * (Fr(gq["qn"]) + abs(alr) * Fr(ix["mn"])) * Fr(ix["rmax"])
            G3 = Fr(cq["dwa"][l]) * Fr(rho) * Fr(C6)
            al = [T1, T2, G3, sx * Fr(cq["ewdet"]), sx * Fr(edet), Fr(4e-6)]
            for k, (a, b) in enumerate(zip((N1, N2, N3, N4, N5, N6), al)):
                rr = float(a / b) if b > 0 else (0.0 if a == 0 else float("inf"))
                stats["r"][k] = max(stats["r"][k], rr); stats["over"][k] += rr > 1
            n45 = float((N4 + N5) / (sx * (Fr(cq["ewdet"]) + Fr(edet))))
            stats["n45"] = max(stats["n45"], n45)
            G = G3 + Fr(cq["fixed"]) + sx * Fr(e2)
            eststar = Fr(gq["qm"]) + alr * Fr(mr) + sx * Fr(adet)
            stats["maxtot"] = max(stats["maxtot"], float(abs(truth - eststar) / G))
            stats["tight"] = max(stats["tight"], float(abs(truth - Fr(est)) / Fr(hh)))
            # A4b: rho >= rho_e (exactly, squares)
            re2 = sum((E[c] / Fr(ix["d"][l][c])) ** 2 for c in range(n))
            if Fr(rho) ** 2 < re2: stats["a4b"] += 1
            if re2 > 0: stats["mina4b"] = min(stats["mina4b"], rho / math.sqrt(float(re2)) - 1)

def unit_query(v):
    v = np.asarray(v, np.float64); v = v / np.linalg.norm(v) * rng.choice([0.72, 1.0, 1.0, 1.4])
    return f16v(v)

def natural_alpha(ix, gq, l=0):
    num = sum(gq["qv"][c] * ix["mv"][c] * ix["d"][l][c] ** 2 for c in range(N)); den = ix["bm"][l]
    return f32(num / den)

regimes = {}
def run(name, f):
    before = dict(stats); before["r"] = list(stats["r"])
    r3 = stats["r"][2]; stats["r"][2] = 0.0
    f()
    c0, m0 = regimes.get(name, (0, 0.0))
    regimes[name] = (c0 + stats["cases"] - before["cases"], max(m0, round(stats["r"][2], 7)))
    stats["r"][2] = max(stats["r"][2], r3)

for trial in range(TRIALS):
    stretch = [1.0, 1.0, None][trial % 3]
    if stretch is None:
        stretch = 3.49 / det_tab(1.0)["top"]
    ix = make_index(stretch, cond=[1, 30, 227][trial % 3], clampy=(trial % 2 == 1))
    encode(ix); cluster_info(ix)
    stats["rows_clamped"] += sum(abs(k) == 32767 for k in ix["keys"])
    def ordinary():
        for qi in range(2):
            j = int(rng.integers(len(ix["rows"])))
            base = np.array(ix["rows"][j]) + rng.choice([0.02, 0.3, 1.0]) * rng.standard_normal(N) if qi else rng.standard_normal(N)
            gq = query_setup(ix, unit_query(base))
            a0 = natural_alpha(ix, gq)
            for own in (True, False):
                check(ix, gq, cluster_q(ix, gq, a0), own)
    def big_alpha():
        gq = query_setup(ix, unit_query(rng.standard_normal(N)))
        a0 = natural_alpha(ix, gq)
        for scale in (-37.0, 1.0e2, -1.0e3, 1.0e4):
            for own in (True, False):
                check(ix, gq, cluster_q(ix, gq, f32(scale * (abs(a0) + 0.3))), own, rows=range(0, len(ix["rows"]), 3))
    def cancelling():
        # the query next to alpha times the centre in the group's coordinates: the combined range is small (Prop. 1.6.8 (iii))
        a = float(rng.choice([0.6, 0.9, 1.2]))
        base = a * np.array(ix["m"]) * (1 + 1e-3 * rng.standard_normal(N))
        gq = query_setup(ix, f16v(base * (1.0 / max(np.linalg.norm(base) / 1.3, 1.0))))
        a0 = natural_alpha(ix, gq)
        for own in (True, False):
            check(ix, gq, cluster_q(ix, gq, a0), own, rows=range(0, len(ix["rows"]), 2))
    def aligned():
        # N3 against G3. For row i and level l the coding error E does not depend on the level's weights D, so: aim the
        # query's offset at E (V^T (q - a m) ~ E), then set D_c^2 = |E_c| / |Dv_c| (Cauchy-Schwarz with equality up to
        # the f32 rounding of D and the signs), then scale D so that the row's norm code is tight.
        for l in range(ix["nl"]):
            i = int(rng.integers(len(ix["rows"])))
            saved = (ix["d"][l], ix["enc"], ix["ntab"], ix["kmin"])
            s = ix["svec"][i]
            E = np.array([float(ix["Z"][i][c]) - s * ix["sig"][c] * float(ix["enc"][i][l]["V"][c]) for c in range(N)])
            for a in (0.0, 0.9):
                dq = ix["X"].T @ E                    # V^T dq = E  (X = V^-1)
                dq = dq / np.linalg.norm(dq) * math.sqrt(max(1.0 - (a * ix["mn"]) ** 2, 0.05))
                q = f16v(a * np.array(ix["m"]) + dq)
                gq = query_setup(ix, q)
                dv = np.array(gq["qv"]) - f32(a) * np.array(ix["mv"])
                ratio = np.clip(np.abs(E) / np.maximum(np.abs(dv), 1e-300), 1e-6, 1e6)
                ix["d"][l] = [f32(math.sqrt(v)) for v in ratio]
                encode(ix)
                e = ix["enc"][i][l]
                if e["code"] == 15:
                    continue
                target = mul32(e["pred"], ix["ntab"][l][e["code"]])
                for it in range(4):
                    rho = (ix["enc"][i][l]["need"] - 1e-12) / (1.0 + 1e-6)
                    kappa = rho * (1 + 1e-6) / (target - 1e-12) * (1 + 3e-8)
                    ix["d"][l] = [f32(v * kappa) for v in ix["d"][l]]
                    encode(ix, kmin=ix["kmin"])
                cluster_info(ix)
                gq = query_setup(ix, q)
                for own in (True, False):
                    check(ix, gq, cluster_q(ix, gq, f32(a)), own, rows=[i])
            ix["d"][l], ix["enc"], ix["ntab"], ix["kmin"] = saved
            cluster_info(ix)
    run("ordinary", ordinary); run("large alpha", big_alpha); run("query near alpha m", cancelling); run("aligned, tight norm code", aligned)

print(f"seed {SEED}, {TRIALS} indexes (n = {N}, 3 deterministic levels of 8 units, 40 rows; a third with tree tables stretched to a decoded maximum of 3.49; conditions 1, 30, 227)")
print("regime: (cases (row, level, table kind, alpha), largest N3/G3):", regimes)
print(f"rows with a clamped key: {stats['rows_clamped']}; escape norm codes used: {stats['esc']}")
print(f"(T) q.x outside [lb, ub]: {stats['viol']} of {stats['cases']}")
print(f"(I) decomposition not an identity: {stats['ident']}")
print(f"(A4a) dwa below |D(qv - a mv)|: {stats['a4a']}; least dwa/W - 1 = {stats['mina4a']:.3e}")
print(f"(A4b) rho below rho_e: {stats['a4b']}; least rho/rho_e - 1 = {stats['mina4b']:.3e}")
names = ["N1/T1 (key, m.r)", "N2/T2 (basis)", "N3/G3 (main)", "N4/(s ewdet) (weights)", "N5/(s edet) (tables)", "N6/4e-6 (q.m cast)"]
for k in range(6):
    print(f"(N) largest {names[k]:28s} {stats['r'][k]:.6f}   cases above 1: {stats['over'][k]}")
print(f"(B1, B2) integer path, common step: |sigma Theta + B_l - s_l| above delta0_l = delta_l/(1+1e-6)^2: {stats['b1']} of {stats['icases']}; largest ratio to delta0_l {stats['b1max']:.6f}; entries at the clamp 65535: {stats['clamp']}; largest entry {stats['thmax']}")
print(f"(N) largest (N4 + N5)/(s (ewdet + edet)) {stats['n45']:.6f}")
print(f"largest |q.x - est*| / G = {stats['maxtot']:.8f};  largest |q.x - est| / hh = {stats['tight']:.8f}")
