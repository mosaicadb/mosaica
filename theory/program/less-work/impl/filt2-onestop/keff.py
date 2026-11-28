# The one-price stop under visible sets, replayed (rp.py), at k = 1, 10 and 100. gamma is read off the UNFILTERED
# k-curve (gamma calibrated on the training queries at k = 1, 3, 10, 30, 100, 300, 1,000, piecewise linear in log k,
# constant past the ends; the same rule kappa, m, f as the index's k = 10 calibration) at an effective k:
#   keff_glob   k N / N_vis (the visible set's share of the index)
#   keff_loc    k / (visible share of the rows of the first-priced clusters), per query
# with the first-priced set as built (grow 0, m clusters) or grown to 2 kappa k visible rows (grow 2, direction 4).
# Direction 2 (each cluster's statistics of its visible rows) replaces mu, sigma in the tau-hat solve and the cut by
#   d2x   the visible rows' exact mean and sd per (query, cluster) (truth2.py; an oracle; per query for top / bottom)
#   d2c   the visible rows' mean (q . their centroid, exact) and sigma_c sqrt(tr C_vis / tr C) (fixed sets only)
# Direction 3 (calibrating per set on example queries): gamma fitted at the target on N training queries under the set
# (the same plan; N 100 / 200 / 500 / 1,000, 5 draws below 1,000), carried to the test queries.
# Baselines: stage 1 (filt1: the k = 10 gamma, n_c -> n_c^vis), stage 3 (gamma fitted on the test queries of the set:
# the bound), today's stop at the set's psi (test) and at the unfiltered psi of that k (training queries).
#   python3 keff.py <name> <kind>  ->  out/keff_<name>_<kind>.json
import json, os, sys
import numpy as np
import rp
from common2 import W1, W2, HERE, SETS, FIXED, INCL, TARGETS, KGRID, log, scan_first

name, kind = sys.argv[1], sys.argv[2]
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
Tr = np.load(f"{W1}/{name}/truth_{kind}.npz")
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
cal = json.load(open(f"{W1}/{name}/calib.json"))["kinds"][kind]["cal"]
kappa = float(cal["targets"][0][2]); m = int(cal["rules"][0][0]); f = float(cal["rules"][0][1])
nc, ecl = St["nc"].astype(np.float64), St["ecl"].astype(np.int64)
K, NALL = len(nc), nc.sum()
tp = f"{W2}/{name}/today2_{kind}.npz"
TD = rp.Today(tp if os.path.exists(tp) else f"{W1}/{name}/today_{kind}.npz")
log(name, kind, "rule", kappa, m, f, "today", TD.T.fid if hasattr(TD.T, "fid") else tp)
KS = [1, 10, 100]
DRAWS = 5
rng = np.random.default_rng(7)

MUt, SDt, RSt = St["MU_train"], St["SD_train"], St["RS_train"]
MU, SD, RS = St["MU_test"], St["SD_test"], St["RS_test"]
# the unfiltered k-curve, per grow
curve = {}
for grow in (0.0, 2.0):
    curve[grow] = {}
    for kk in [1, 3, 10, 30, 100, 300, 1000]:
        Pt = rp.plan(MUt, SDt, RSt, nc, kk, kappa, m, f, grow)
        Nct = rp.found_of(T2["train_deep"], kk, ecl, K)
        curve[grow][kk] = {r: rp.calibrate(Pt["g"], Nct, kk, r) for r in TARGETS}
    log("curve grow", grow, {kk: round(v[0.9], 2) for kk, v in curve[grow].items()})
# the curve with kappa scaled past k = 10 (kcurve.py "gk": kappa(k) = clamp(kappa 10 / k, 1, kappa)), grown; key "k"
kap_of = lambda k: max(1.0, min(kappa, kappa * 10 / k))
curve["k"] = {}
for kk in sorted({1, 3, 10, 30, 100, 300, 1000, int(round(kappa * 10))}):   # with the knee, as the calibration stores
    Pt = rp.plan(MUt, SDt, RSt, nc, kk, kap_of(kk), m, f, 2.0)
    curve["k"][kk] = {r: rp.calibrate(Pt["g"], rp.found_of(T2["train_deep"], kk, ecl, K), kk, r) for r in TARGETS}
log("curve, kappa scaled", {kk: round(v[0.9], 2) for kk, v in curve["k"].items()})


S7 = [1, 3, 10, 30, 100, 300, 1000]   # the k a calibration stores (kcurve.py "s7"); k_eff past 1,000 uses 1,000's


def gam_at(grow, r, keff):
    ks = sorted(curve[grow])
    x = np.log(np.array(ks, float)); y = np.array([curve[grow][kk][r] for kk in ks])
    return np.interp(np.log(np.maximum(keff, 1.0)), x, y)


# direction 3 per query (k = 10): tau-hat shifted by (observed - predicted) k-th best over the first j clusters read
# (rp.shift_of), those j always read; gamma calibrated so on the unfiltered training queries, carried to an effective
# k by the uncorrected curve's difference gamma(k_eff) - gamma(10)
JC = [2, 4]
gcorr = {}
for j in JC:
    sh = rp.shift_of(MUt, SDt, nc, Tr["train_J_none"], Tr["train_top_none"], j, 10)
    Pt = rp.plan(MUt, SDt, RSt, nc, 10, kappa, m, f, 2.0, tau_shift=sh)
    Pt["g"][np.arange(len(sh))[:, None], Tr["train_J_none"][:, :j]] = -np.inf
    Nct = rp.found_of(T2["train_deep"], 10, ecl, K)
    gcorr[j] = {r: rp.calibrate(Pt["g"], Nct, 10, r) for r in TARGETS}
log("gamma with the per-query correction", gcorr)


def corr_plan(fs, nv, j):
    sh = rp.shift_of(MU, SD, nv, Tr[f"test_J_{fs}"], Tr[f"test_top_{fs}"], j, 10)
    P = rp.plan(MU, SD, RS, nv, 10, kappa, m, f, 2.0, NCt=nc, tau_shift=sh)
    J = Tr[f"test_J_{fs}"][:, :j]
    live = np.broadcast_to(nv, MU.shape)[np.arange(len(sh))[:, None], J] > 0
    gj = P["g"][np.arange(len(sh))[:, None], J]
    P["g"][np.arange(len(sh))[:, None], J] = np.where(live, -np.inf, gj)
    return P, sh


res = dict(name=name, kind=kind, rule=dict(kappa=kappa, m=m, f=f), gamma_corr={str(j): v for j, v in gcorr.items()}, curve={str(g): {str(kk): v for kk, v in c.items()} for g, c in curve.items()}, sets={})
for fs in SETS:
    nv = Tr[f"nvis_{fs}"].astype(np.float64)
    nvis = nv.sum()
    sf, _, lim = scan_first(nv, nc)
    vmx, vsx = T2[f"test_vm_{fs}"].astype(np.float64), T2[f"test_vs_{fs}"].astype(np.float64)
    vmt, vst = T2[f"train_vm_{fs}"].astype(np.float64), T2[f"train_vs_{fs}"].astype(np.float64)
    tr2 = T2[f"tr2_{fs}"] if fs in FIXED else None
    for k in KS:
        if fs not in ("none", "random-25", "region-25", "top-25", "bottom-25") and k != 10:
            continue
        Nc = rp.found_of(Tr[f"test_truth_{fs}"], k, ecl, K)
        Nct = rp.found_of(T2[f"train_truth_{fs}"] if fs != "none" else T2["train_deep"], k, ecl, K)
        row = dict(set=fs, k=k, nvis=int(nvis), scan_first=sf, scan_lim=lim, targets={})
        kg = k * NALL / nvis
        plans = {}
        for grow in (0.0, 2.0):
            plans[("lib", grow)] = rp.plan(MU, SD, RS, nv, k, kappa, m, f, grow, NCt=nc)
        plans[("d2x", 2.0)] = rp.plan(MU, SD, RS, nv, k, kappa, m, f, 2.0, vmx, vsx, NCt=nc)
        if tr2 is not None or fs in INCL:
            # in-cluster sets: the visible mean with the library's sigma (what d2c would see were such a set fixed:
            # its centroid moves along the query, its trace hardly)
            sdc = SD * np.sqrt(np.where(np.isfinite(tr2), tr2, 1.0))[None, :] if tr2 is not None else SD
            plans[("d2c", 2.0)] = rp.plan(MU, SD, RS, nv, k, kappa, m, f, 2.0, vmx, sdc, NCt=nc)
            plans[("d2p", 2.0)] = rp.plan(MU, SD, RS, nv, k, kappa, m, f, 2.0, vmx, sdc, NCt=nc, screen_lib=True)
        P_tr = rp.plan(MUt, SDt, RSt, nv, k, kappa, m, f, 2.0)
        plans[("libk", 2.0)] = rp.plan(MU, SD, RS, nv, k, kap_of(kg), m, f, 2.0, NCt=nc)
        row["share_loc"] = {str(p): float(np.percentile(plans[("lib", 2.0)]["share"], p)) for p in (10, 50, 90)}
        row["noroot"] = {f"grow{g:g}": float(np.mean(~np.isfinite(plans[("lib", g)]["tau"]))) for g in (0.0, 2.0)}
        for r in TARGETS:
            e = {}
            e["stage1"] = dict(gamma=curve[0.0][10][r] if k == 10 else curve[0.0][10][r], **rp.deliver(plans[("lib", 0.0)], curve[0.0][10][r], Nc, k))
            e["k_only"] = dict(gamma=float(gam_at(2.0, r, k)), **rp.deliver(plans[("lib", 2.0)], gam_at(2.0, r, k), Nc, k))
            for grow in (0.0, 2.0):
                P = plans[("lib", grow)]
                g = float(gam_at(grow, r, kg))
                e[f"keff_glob_g{grow:g}"] = dict(gamma=g, **rp.deliver(P, g, Nc, k))
                gl = gam_at(grow, r, k / np.maximum(P["share"], 1e-6))
                e[f"keff_loc_g{grow:g}"] = dict(gamma=float(np.median(gl)), **rp.deliver(P, gl, Nc, k))
            gk_ = float(gam_at("k", r, kg))
            e["keff_glob_gk"] = dict(gamma=gk_, kappa=kap_of(kg), **rp.deliver(plans[("libk", 2.0)], gk_, Nc, k))
            # the reader's guard: the first cluster's visible rows' mean z (filt1's moments of the first cluster by mu + 4 rad s)
            # below -0.5 over at least 30 rows hands the query to today's stop at the unfiltered psi of this k's target
            if k == 10 and TD.has(fs, k):
                zm = Tr[f"test_zm_{fs}"][:, 0]
                hand = (zm[:, 0] >= 30) & (zm[:, 1] / np.maximum(zm[:, 0], 1) < -0.5)
                rq, hv = rp.deliver(plans[("libk", 2.0)], gk_, Nc, k, perq=True)
                tq, tr_ = TD.at_q(fs, k, TD.psi_for("none", 10, r, "train"))
                first = nv[Tr[f"test_J_{fs}"][:, 0]]
                e["guard"] = dict(handed=float(hand.mean()), recall=float(np.where(hand, tq, rq).mean()),
                                  rows=float(np.where(hand, tr_ + first, hv).mean()))
            for d2 in ("d2x", "d2c", "d2p"):
                if (d2, 2.0) not in plans:
                    continue
                P = plans[(d2, 2.0)]
                g = float(gam_at(2.0, r, kg))
                e[f"{d2}_glob"] = dict(gamma=g, **rp.deliver(P, g, Nc, k))
                gl = gam_at(2.0, r, k / np.maximum(P["share"], 1e-6))
                e[f"{d2}_loc"] = dict(gamma=float(np.median(gl)), **rp.deliver(P, gl, Nc, k))
                e[f"{d2}_k"] = dict(gamma=float(gam_at(2.0, r, k)), **rp.deliver(P, gam_at(2.0, r, k), Nc, k))
                gt = rp.calibrate(P["g"], Nc, k, r)
                e[f"{d2}_stage3"] = dict(gamma=gt, **rp.deliver(P, gt, Nc, k))
            if k == 10:
                for j in JC:
                    Pc, sh = corr_plan(fs, nv, j)
                    g = gcorr[j][r] + float(gam_at(2.0, r, kg) - gam_at(2.0, r, 10))
                    e[f"corr{j}"] = dict(gamma=g, shift_med=float(np.median(sh)), **rp.deliver(Pc, g, Nc, k))
                    gt = rp.calibrate(Pc["g"], Nc, k, r)
                    e[f"corr{j}_stage3"] = dict(gamma=gt, **rp.deliver(Pc, gt, Nc, k))
            P = plans[("lib", 2.0)]
            gt = rp.calibrate(P["g"], Nc, k, r)
            e["stage3"] = dict(gamma=gt, **rp.deliver(P, gt, Nc, k))
            # direction 3: gamma from N example queries under the set
            for N in (100, 200, 500, 1000):
                out = []
                for d in range(DRAWS if N < 1000 else 1):
                    idx = rng.choice(1000, N, replace=False) if N < 1000 else np.arange(1000)
                    gN = rp.calibrate(P_tr["g"][idx], Nct[idx], k, r)
                    out.append(dict(gamma=gN, **rp.deliver(P, gN, Nc, k)))
                e[f"d3_{N}"] = dict(gamma=float(np.mean([o["gamma"] for o in out])), recall=float(np.mean([o["recall"] for o in out])),
                                    worst=float(min(o["recall"] for o in out)), rows=float(np.mean([o["rows"] for o in out])),
                                    clusters=float(np.mean([o["clusters"] for o in out])), sigmas=float(np.mean([o["sigmas"] for o in out])))
            if TD.has(fs, k):
                e["today_set"] = TD.at(fs, k, TD.psi_for(fs, k, r))
                pk = k if TD.has("none", k, "train") else 10
                e["today_unf"] = TD.at(fs, k, TD.psi_for("none", pk, r, "train"))
            row["targets"][str(r)] = e
            ts = e.get("today_set")
            tr_ = ts["rows"] if ts else np.nan
            fmt = lambda a: f"{e[a]['recall']:.3f}/{e[a]['rows'] / tr_:.2f}" if a in e else "-"
            log(f"{fs:<10} k {k:<3} {r}: today@set rows {tr_:.0f} | s1 {fmt('stage1')} glob0 {fmt('keff_glob_g0')} glob2 {fmt('keff_glob_g2')} globk {fmt('keff_glob_gk')} guard {fmt('guard')} "
                f"loc2 {fmt('keff_loc_g2')} d2x {fmt('d2x_glob')} d2xl {fmt('d2x_loc')} d2c {fmt('d2c_glob')} d2p {fmt('d2p_glob')} c2 {fmt('corr2')} c4 {fmt('corr4')} s3 {fmt('stage3')} d3_200 {fmt('d3_200')} "
                f"d3w {e['d3_200']['worst']:.3f} unf {(e['today_unf']['recall'] if e.get('today_unf') else np.nan):.3f}")
        res["sets"][f"{fs}@{k}"] = row
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/keff_{name}_{kind}.json", "w"), indent=1)
log("written")
