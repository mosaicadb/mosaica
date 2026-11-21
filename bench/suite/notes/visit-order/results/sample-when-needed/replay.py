"""Replay of the approximate k-NN's level widths over `study_layered_dump` files: ways to need fewer width samples.

Test set: the benchmark queries' dump at every level (first M clusters of each query's k-NN order). Per query, t is the
true k-th best score among the dumped rows (the replay's simplification: the reader uses the running k-th best, so
absolute shares are pessimistic; compare rules with each other). Every dumped cluster is read on the index path. A row
goes on from deterministic level l when mid_l + min(W_l, h_l) >= t (mid and h its interval's midpoint and
half-width), and from randomised level R when mid_R + min(psi h_R / c_R, h_R) >= t (c_R the group's certified
constant there), as the reader has it; it reaches its stored vector when it passes every level. Rules for W_l:
- certified: h_l;
- derived (1fc22a5): psi rho_g,l h_l, rho from the build's weights;
- sampled s (ef8ae58): s rows spread evenly over a cluster of at least 2 s rows, read at the group's first randomised
  level coding every block: d = a_R - a_l, tau^2 = mean d^2 - mean v_R - (mean d)^2, m = mean(d - tau (a_R - mu_c) /
  sigma_c), zeta = max((t - mu_c) / sigma_c, 0), f = clamp(1 - tau^2 / sigma_c^2, 0, 1), W = m + (zeta + psi sqrt f)
  tau; smaller clusters, or no spread, certified. The sampled rows stay candidates;
- (A) derived x a stored correction, from training dumps (deterministic levels only) of corpus rows as queries (the
  row itself left out) or of held-out real queries: per row z = (score - mid_l) / (rho h_l), pooled over the training
  (query, cluster) pairs of a unit (the index, a group, a cluster; a cluster with fewer than MIN_PAIRS pairs takes its
  group's): "ratio" W = psi rms(z) rho h; "shift" W = (mean z + psi sd z) rho h;
- (B) the sampled width (s 128) on the first K clusters of at least 2 s rows, derived elsewhere; "held": sampled while
  fewer than k of the true neighbours have reached their stored vectors in the clusters before (an oracle under the
  replay's final t: the most such a rule could give);
- (Z) the sampled width's formula with no sample: tau_l = rho h_l per row (or times (A)'s stored cluster ratio), m = 0,
  W = (zeta + psi sqrt f) tau with zeta and f from the order's mu_c and sigma_c as above;
- (W) the theory session's query-dependent rule (study_w_rule): W = psi tau h_row / rms(h) over the cluster's rows,
  tau^2 W1, W2 or W2d's prediction of mean (D.u)^2; "k" times a per-group, per-level scalar, the interval midpoints'
  rms error over D.u's on corpus rows (w_pairs.py);
- (C) a cluster flagged when its corpus-row ratio rms(z) is outside 1 +- 0.1 at either deterministic level: sampled
  there, derived elsewhere (clusters without training pairs are not flagged).
Per rule and psi: the share of the true k kept, and per query the rows past the deterministic levels, the rows reaching
stored vectors and the rows sampled; then each interpolated along psi to 0.9 and 0.95 kept, with a cost estimate
(costs.txt).
usage: python3 -I replay.py NAME TEST_PREFIX PREP_DIR DATA_PREFIX DATA_ROWS.npy REAL_PREFIX [--costs laion|yahoo|inat]
"""
import argparse
import ast
import json

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("test")
ap.add_argument("prep")
ap.add_argument("data")
ap.add_argument("data_rows")
ap.add_argument("real")
ap.add_argument("--costs", required=True)
ap.add_argument("--json")
ap.add_argument("--inat-past", help="c_past for iNaturalist (costs.txt)")
ap.add_argument("--w", help="study_w_rule's table for the test queries: adds the W rules (w_pairs.py)")
ap.add_argument("--wk", help="w_pairs.py's midpoint scalars per group and level (JSON): adds the W rules times them")
a = ap.parse_args()
KK = 10
MIN_PAIRS = 3
PSIS = np.array([0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8, 10, 13])
# per-unit costs in us (costs.txt): a row past the deterministic levels, a stored vector read, a cluster's 128-row
# sample (a sample of s rows costs s / 128 of it)
COSTS = {"laion": (0.064, 0.06, 27.0), "yahoo": (0.095, 0.04, 23.0), "inat": (float(a.inat_past or 0.064), 0.24, 45.0)}[a.costs]


class Dump:
    def __init__(self, prefix):
        meta = dict(line.rstrip("\n").split(" ", 1) for line in open(prefix + ".meta"))
        self.nq, self.K, self.M, self.L, self.ndl = (int(meta[x]) for x in ("nq", "k", "m", "levels", "ndl"))
        self.rho = np.array(ast.literal_eval(meta["rho"]), np.float64)
        self.csgl = ast.literal_eval(meta["csgl"]) if "csgl" in meta else None
        self.rates = ast.literal_eval(meta["rates"]) if "rates" in meta else None
        self.level_bytes = ast.literal_eval(meta["level_bytes"])
        self.idx = np.fromfile(prefix + ".idx", np.uint32).reshape(self.nq, self.M, 2)
        self.clu = np.fromfile(prefix + ".clu", np.float32).reshape(self.nq, self.K, 4)
        w = 5 + 2 * self.L
        self.raw = np.memmap(prefix + ".rows", np.float32, mode="r").reshape(-1, w)
        self.ent = np.memmap(prefix + ".rows", np.uint32, mode="r").reshape(-1, w)[:, 0]
        self.off = np.concatenate([[0], np.cumsum(self.idx[:, :, 1].astype(np.int64).ravel())])
        self.grp = np.load(prefix + ".grp.npy")

    def clusters(self, qi):
        for j in range(self.M):
            c, nr = int(self.idx[qi, j, 0]), int(self.idx[qi, j, 1])
            if c == 0xFFFFFFFF or nr == 0:
                continue
            lo, hi = self.off[qi * self.M + j], self.off[qi * self.M + j + 1]
            r = np.asarray(self.raw[lo:hi], np.float64)
            lv = r[:, 5:].reshape(-1, self.L, 2)
            yield c, np.asarray(self.ent[lo:hi]), r[:, 1], (lv[:, :, 0] + lv[:, :, 1]) / 2, (lv[:, :, 1] - lv[:, :, 0]) / 2


def first_full(rates_g):
    seen = np.zeros(len(rates_g[0]), bool)
    for lr, r in enumerate(rates_g):
        seen |= np.array(r) > 0
        if seen.all():
            return lr
    return None


# ---- training: pooled z = e / (rho h) per cluster and level
def train(prefix, self_rows=None):
    D = Dump(prefix)
    ndl = D.ndl
    acc = np.zeros((D.K, ndl, 3))  # n, sum z, sum z^2
    pairs = np.zeros(D.K, int)
    per_pair = []  # (cluster, level, rms z) per (query, cluster)
    for qi in range(D.nq):
        for c, ent, ex, mid, h in D.clusters(qi):
            keep = np.ones(len(ex), bool) if self_rows is None else ent != self_rows[qi]
            if keep.sum() < 2:
                continue
            g = D.grp[c]
            pairs[c] += 1
            for l in range(ndl):
                z = (ex[keep] - mid[keep, l]) / (D.rho[g, l] * h[keep, l])
                acc[c, l] += (len(z), z.sum(), (z * z).sum())
                per_pair.append((c, l, np.sqrt(np.mean(z * z))))
    return D, acc, pairs, np.array(per_pair)


def units(acc, pairs, grp, ng):
    """rms, mean, sd of z per (cluster | group | index) and level; clusters below MIN_PAIRS take their group's."""
    def st(x):
        n = np.maximum(x[..., 0], 1)
        mean, ms = x[..., 1] / n, x[..., 2] / n
        return np.sqrt(ms), mean, np.sqrt(np.maximum(ms - mean * mean, 0))
    gacc = np.zeros((ng,) + acc.shape[1:])
    for c in range(len(acc)):
        gacc[grp[c]] += acc[c]
    ix = st(acc.sum(0))
    gs = st(gacc)
    cs = st(acc)
    out = {"index": [np.broadcast_to(v, acc.shape[:2]) for v in ix],
           "group": [v[grp] for v in gs],
           "cluster": [np.where((pairs >= MIN_PAIRS)[:, None], cv, gv[grp]) for cv, gv in zip(cs, gs)]}
    return out, cs


T = Dump(a.test)
ng = T.rho.shape[0]
order = np.load(f"{a.prep}/order.npy", mmap_mode="r")
self_rows = np.load(a.data_rows)
Dd, acc_d, pairs_d, pp_d = train(a.data, self_rows)
Dr, acc_r, pairs_r, pp_r = train(a.real)
assert np.allclose(Dd.rho, T.rho, rtol=1e-5) and np.allclose(Dr.rho, T.rho, rtol=1e-5), "training and test dumps disagree on rho"
U_d, cs_d = units(acc_d, pairs_d, T.grp, ng)
U_r, cs_r = units(acc_r, pairs_r, T.grp, ng)
ratio_flag = (np.abs(cs_d[0] - 1) > 0.1).any(1) & (pairs_d >= 1)

# ---- test replay
RULES = ["certified", "derived", "sampled 128", "sampled 64"]
for tr in ("data", "real"):
    for gran in ("index", "group", "cluster"):
        for var in ("ratio", "shift"):
            RULES.append(f"A {tr} {gran} {var}")
RULES += [f"B K={K}" for K in (1, 2, 4, 8)] + ["B held", "C data flags", "Z derived", "Z data cluster", "Z real cluster"]
WTAU = {}
if a.w:
    wt = np.loadtxt(a.w, comments="#")
    for row in wt:
        WTAU.setdefault((int(row[0]), int(row[1])), np.zeros((T.ndl, 3)))[int(row[3])] = np.sqrt(np.maximum(row[11:14], 0))
    WK = np.array(json.load(open(a.wk))["k"]) if a.wk else None
    RULES += ["W1", "W2", "W2d"] + (["W1 k", "W2 k", "W2d k"] if a.wk else [])
NP = len(PSIS)
res = {r: np.zeros((NP, 5)) for r in RULES}  # kept, present, past det, stored, sampled rows
test_pairs = {}  # per (query, cluster): rms z on the test queries, for the stored ratios' prediction error
flag_visits = [0, 0]
cover = [0, 0]
nq_used = 0
bytes_past = []


def sampled_w(qi, c, mid, h, t, s):
    """per level, per psi, the sampled width (None when the cluster keeps its certified widths)."""
    n = len(mid)
    g = T.grp[c]
    lr = first_full(T.rates[g])
    if n < 2 * s or lr is None or T.ndl + lr >= T.L:
        return None
    sel = np.unique(np.linspace(0, n - 1, s).astype(int))
    R = T.ndl + lr
    aR, vR = mid[sel, R], np.square(h[sel, R] / T.csgl[g][lr])
    mu_c, sg = float(T.clu[qi, c, 0]), float(T.clu[qi, c, 1])
    if not sg > 0:
        return None
    out = []
    for l in range(T.ndl):
        d = aR - mid[sel, l]
        tau = np.sqrt(max(np.mean(d * d) - np.mean(vR) - np.mean(d) ** 2, 0.0))
        if tau <= 0:
            return None
        m = np.mean(d - tau * (aR - mu_c) / sg)
        zeta = max((t - mu_c) / sg, 0.0)
        f = min(max(1 - tau * tau / (sg * sg), 0.0), 1.0)
        out.append(m + (zeta + PSIS * np.sqrt(f)) * tau)  # NP
    return np.array(out)  # ndl x NP


for qi in range(T.nq):
    top = set(np.asarray(order[qi, :KK]).tolist())
    cls = list(T.clusters(qi))
    found = np.concatenate([ex[np.isin(ent, list(top))] for c, ent, ex, mid, h in cls]) if cls else np.array([])
    if len(found) == 0:
        continue
    nq_used += 1
    t = float(found.min())
    held = {r: np.zeros(NP) for r in ("B held",)}
    eligible_seen = 0
    for c, ent, ex, mid, h in cls:
        g = T.grp[c]
        hit = np.isin(ent, list(top))
        n = len(ex)
        # randomised levels, per psi (common to every rule): pass, and the rows entering each level
        rpass = np.ones((NP, n), bool)
        for R in range(T.ndl, T.L):
            lr = R - T.ndl
            wR = np.minimum(PSIS[:, None] / T.csgl[g][lr] * h[None, :, R], h[None, :, R])
            rpass &= mid[None, :, R] + wR >= t
        dh = h[:, :T.ndl]
        dm = mid[:, :T.ndl]
        zt = np.array([(ex - dm[:, l]) / (T.rho[g, l] * dh[:, l]) for l in range(T.ndl)])
        test_pairs[(qi, c)] = np.sqrt(np.mean(zt * zt, axis=1))
        cover[0] += 1
        cover[1] += pairs_d[c] >= MIN_PAIRS

        def det_pass(W):  # W: ndl x NP x n (or broadcastable)
            ok = np.ones((NP, n), bool)
            for l in range(T.ndl):
                ok &= dm[None, :, l] + np.minimum(W[l], dh[None, :, l]) >= t
            return ok

        def add(rule, dpass, sampled):
            full = dpass & rpass
            x = res[rule]
            x[:, 0] += (full & hit[None]).sum(1)
            x[:, 1] += hit.sum()
            x[:, 2] += dpass.sum(1)
            x[:, 3] += full.sum(1)
            x[:, 4] += sampled
            return full

        cert = det_pass(np.broadcast_to(dh.T[:, None, :], (T.ndl, NP, n)))
        add("certified", cert, 0)
        Wd = np.array([PSIS[:, None] * T.rho[g, l] * dh[None, :, l] for l in range(T.ndl)])
        der = det_pass(Wd)
        full_d = add("derived", der, 0)
        sw = {}
        for s in (128, 64):
            w = sampled_w(qi, c, mid, h, t, s)
            sw[s] = w
            if w is None:
                add(f"sampled {s}", cert, 0)
            else:
                add(f"sampled {s}", det_pass(w[:, :, None]), s)
        for tr, U in (("data", U_d), ("real", U_r)):
            for gran in ("index", "group", "cluster"):
                rms, mean, sd = (v[c] for v in U[gran])
                Wr = np.array([PSIS[:, None] * rms[l] * T.rho[g, l] * dh[None, :, l] for l in range(T.ndl)])
                add(f"A {tr} {gran} ratio", det_pass(Wr), 0)
                Ws = np.array([(mean[l] + PSIS[:, None] * sd[l]) * T.rho[g, l] * dh[None, :, l] for l in range(T.ndl)])
                add(f"A {tr} {gran} shift", det_pass(Ws), 0)
        # (B): the sampled width on the first K eligible clusters
        w128 = sw[128]
        samp = det_pass(w128[:, :, None]) if w128 is not None else None
        for K in (1, 2, 4, 8):
            if w128 is not None and eligible_seen < K:
                add(f"B K={K}", samp, 128)
            else:
                add(f"B K={K}", der, 0)
        # held: per psi, sampled while fewer than k true neighbours have been kept so far
        if w128 is not None:
            on = held["B held"] < KK
            dp = np.where(on[:, None], samp, der)
            full = add("B held", dp, np.where(on, 128, 0))
        else:
            full = add("B held", der, 0)
        held["B held"] += (full & hit[None]).sum(1)
        if w128 is not None:
            eligible_seen += 1
        # (Z): the sampled formula without a sample: tau = (stored ratio) rho h per row, m = 0
        mu_c, sg = float(T.clu[qi, c, 0]), float(T.clu[qi, c, 1])
        zeta = max((t - mu_c) / sg, 0.0) if sg > 0 else 0.0
        for rule, ratio in (("Z derived", np.ones(T.ndl)), ("Z data cluster", U_d["cluster"][0][c]), ("Z real cluster", U_r["cluster"][0][c])):
            Wz = []
            for l in range(T.ndl):
                tau = ratio[l] * T.rho[g, l] * dh[:, l]
                f = np.clip(1 - tau * tau / (sg * sg), 0, 1) if sg > 0 else np.ones(n)
                Wz.append((zeta + PSIS[:, None] * np.sqrt(f)[None, :]) * tau[None, :])
            add(rule, det_pass(np.array(Wz)), 0)
        # (W): psi tau h_row / rms(h) over the cluster's rows, tau from study_w_rule (times the midpoint scalar)
        if a.w:
            wtau = WTAU[(qi, c)]
            rmsh = np.sqrt(np.mean(dh * dh, axis=0))
            for wi, wname in enumerate(("W1", "W2", "W2d")):
                for scale, suffix in ((None, ""), (WK, " k")):
                    if suffix and WK is None:
                        continue
                    Ww = np.array([PSIS[:, None] * wtau[l, wi] * (1.0 if scale is None else scale[g][l]) * dh[None, :, l] / rmsh[l] for l in range(T.ndl)])
                    add(wname + suffix, det_pass(Ww), 0)
        # (C)
        flag_visits[0] += 1
        if ratio_flag[c] and w128 is not None:
            flag_visits[1] += 1
            add("C data flags", samp, 128)
        else:
            add("C data flags", der, 0)
        # randomised-level bytes per row past the deterministic levels (derived, psi 4)
        pi = int(np.searchsorted(PSIS, 4.0))
        enter = der[pi].copy()
        b = np.zeros(n)
        for R in range(T.ndl, T.L):
            b[enter] = T.level_bytes[R] - T.level_bytes[T.ndl - 1]
            lr = R - T.ndl
            enter &= mid[:, R] + np.minimum(PSIS[pi] / T.csgl[g][lr] * h[:, R], h[:, R]) >= t
        if der[pi].any():
            bytes_past.append((b[der[pi]].sum(), der[pi].sum()))


def at(rule, target):
    x = res[rule]
    kept = x[:, 0] / np.maximum(x[:, 1], 1)
    per = x[:, 2:] / nq_used
    for i in range(NP):
        if kept[i] >= target:
            if i == 0 or kept[i] == kept[i - 1]:
                return PSIS[i], per[i]
            fr = (target - kept[i - 1]) / (kept[i] - kept[i - 1])
            return PSIS[i - 1] + fr * (PSIS[i] - PSIS[i - 1]), per[i - 1] + fr * (per[i] - per[i - 1])
    return None, None


cp, cf, cs = COSTS
q3 = lambda v: " / ".join(f"{x:.2f}" for x in np.quantile(v, [0.1, 0.5, 0.9])) if len(v) else "-"
out = {"name": a.name, "queries": nq_used, "rules": {}}
print(f"## {a.name}: {nq_used} test queries, first {T.M} clusters; groups {ng}; training {Dd.nq} corpus rows, {Dr.nq} real queries")
print(f"costs (us): row past the deterministic levels {cp}, stored vector {cf}, sampled cluster {cs}; "
      f"randomised-level bytes per row past them (derived, psi 4): {sum(x[0] for x in bytes_past) / max(sum(x[1] for x in bytes_past), 1):.0f}")
print(f"{'rule':<26} | kept 0.90: psi, past det, stored, sampled, cost us | kept 0.95: psi, past det, stored, sampled, cost us")
for r in RULES:
    cells = []
    out["rules"][r] = {}
    for target in (0.9, 0.95):
        p, v = at(r, target)
        if p is None:
            cells.append(f"{'not reached':>40}")
            continue
        cost = cp * v[0] + cf * v[1] + cs * v[2] / 128
        out["rules"][r][str(target)] = dict(psi=float(p), past=float(v[0]), stored=float(v[1]), sampled=float(v[2]), cost=float(cost))
        cells.append(f"{p:5.2f} {v[0]:8.0f} {v[1]:7.0f} {v[2]:6.0f} {cost:7.0f}")
    print(f"{r:<26} | {cells[0]} | {cells[1]}")
x = res["derived"]
print("kept by psi, derived / sampled 128 / Z derived: " + "  ".join(f"{p:g}: {res['derived'][i, 0] / max(res['derived'][i, 1], 1):.3f}/{res['sampled 128'][i, 0] / max(res['sampled 128'][i, 1], 1):.3f}/{res['Z derived'][i, 0] / max(res['Z derived'][i, 1], 1):.3f}" for i, p in enumerate(PSIS)))

# ---- (A)'s stored ratio: its spread, corpus rows against real queries, and against the test queries
print("(A) rms z = actual error over derived width, per level")
for l in range(T.ndl):
    print(f"  level {l}: index: corpus rows {U_d['index'][0][0, l]:.3f}, real {U_r['index'][0][0, l]:.3f}; "
          f"groups p10/50/90 corpus {q3(np.unique(U_d['group'][0][:, l]))}, real {q3(np.unique(U_r['group'][0][:, l]))}")
    okc = (pairs_d >= MIN_PAIRS) & (pairs_r >= MIN_PAIRS)
    print(f"    clusters (>= {MIN_PAIRS} training pairs: corpus {int((pairs_d >= MIN_PAIRS).sum())}, real {int((pairs_r >= MIN_PAIRS).sum())}, both {int(okc.sum())} of {T.K}): "
          f"p10/50/90 corpus {q3(cs_d[0][pairs_d >= MIN_PAIRS, l])}, real {q3(cs_r[0][pairs_r >= MIN_PAIRS, l])}; corpus over real, per cluster {q3(cs_d[0][okc, l] / cs_r[0][okc, l])}")
    # the test queries' per-pair rms z against each stored value: |log(stored / test)|
    tp = np.array([(c, v[l]) for (qq, c), v in test_pairs.items()])
    cc = tp[:, 0].astype(int)
    line = []
    for tr, U in (("corpus", U_d), ("real", U_r)):
        for gran in ("index", "group", "cluster"):
            pred = U[gran][0][cc, l]
            line.append(f"{tr} {gran} {np.median(np.abs(np.log(pred / tp[:, 1]))):.3f}")
    print(f"    test pairs: rms z p10/50/90 {q3(tp[:, 1])}; median |log(stored / test pair)|: " + ", ".join(line))
print(f"(C) clusters flagged: {int(ratio_flag.sum())} of {int((pairs_d >= 1).sum())} with corpus-row pairs ({T.K} in all); "
      f"test cluster visits flagged and sampled {flag_visits[1]} of {flag_visits[0]}; test visits with >= {MIN_PAIRS} corpus pairs {cover[1]} of {cover[0]}")
if a.json:
    out["flags"] = dict(flagged=int(ratio_flag.sum()), with_pairs=int((pairs_d >= 1).sum()), K=T.K, visits=flag_visits)
    json.dump(out, open(a.json, "w"), indent=1)
