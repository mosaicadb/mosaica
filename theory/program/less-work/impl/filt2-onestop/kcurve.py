# The one-price dial across k, unfiltered, replayed (rp.py; library mu, sigma, rad s; the rule kappa, m, f of the
# index's k = 10 calibration). Per k of KGRID: gamma per target calibrated on the training queries at that k (truth
# to depth 1,000, truth2.py); on the test queries what that gamma delivers, and what the gamma read off a curve through
# the STORED k delivers at every k (held-out k between and beyond them):
#   own       the k's own gamma (a calibration at every k)
#   near      the stored k nearest in log k (design a, nearest)
#   lin       piecewise linear in log k through the stored k (design a, interpolated; constant beyond the ends)
#   quad      least squares quadratic in log k over the stored k (design b; extrapolated beyond)
# STORED: {1, 10, 100, 1000} ("s4"), {1, 10, 100} ("s3", to see extrapolation to 200 .. 1,000) and
# {1, 3, 10, 30, 100, 300, 1000} ("s7"; held out: 2, 5, 20, 50, 200, 500).
# Also each k under grow = 2 (the first-priced set grown to 2 kappa k rows: direction 4) and kappa 1 / 4 / 16 at the
# k's own gamma (whether one rule serves every k). Today's stop (today2.py sweep) at the psi meeting each target on the
# test queries at that k, and at the psi of k = 10 on the training queries (what a user gets today at any k).
#   python3 kcurve.py <name> <kind>  ->  out/kcurve_<name>_<kind>.json
import json, os, sys
import numpy as np
import rp
from common2 import W1, W2, HERE, TARGETS, KGRID, log

name, kind = sys.argv[1], sys.argv[2]
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
cal = json.load(open(f"{W1}/{name}/calib.json"))["kinds"][kind]["cal"]
kappa = float(cal["targets"][0][2]); m = int(cal["rules"][0][0]); f = float(cal["rules"][0][1])
nc, ecl = St["nc"].astype(np.float64), St["ecl"].astype(np.int64)
K = len(nc)
tp = f"{W2}/{name}/today2_{kind}.npz"
TD = rp.Today(tp) if os.path.exists(tp) else None
log(name, kind, "rule", kappa, m, f, "today sweep", tp if TD else None)
STORED = {"s4": [1, 10, 100, 1000], "s3": [1, 10, 100], "s7": [1, 3, 10, 30, 100, 300, 1000]}


def curve_gamma(gk, ks, k, how):
    x = np.log(np.array(ks, float)); y = np.array([gk[kk] for kk in ks]); lk = np.log(k)
    if how == "near":
        return float(y[np.argmin(np.abs(x - lk))])
    if how == "lin":
        return float(np.interp(lk, x, y))
    c = np.polyfit(x, y, 2)
    return float(np.polyval(c, lk))


res = dict(name=name, kind=kind, rule=dict(kappa=kappa, m=m, f=f), ks={})
# g0: m clusters priced first (as built); g2: grown to 2 kappa k rows; gk: grown, and kappa scaled down past
# k = 10 so that kappa k stays at its k = 10 value (kappa(k) = clamp(kappa 10 / k, 1, kappa))
VARIANTS = [("g0", 0.0, False), ("g2", 2.0, False), ("gk", 2.0, True)]
kap_of = lambda k, scale: max(1.0, min(kappa, kappa * 10 / k)) if scale else kappa
for tag, grow, scale in VARIANTS:
    gam = {}
    Ptr, Pte = {}, {}
    # with kappa scaled, also its knee kappa 10 (where kappa reaches 1), stored by the calibration ("s7k")
    knee = int(round(kappa * 10))
    for k in sorted(set(KGRID) | ({knee} if scale else set())):
        Nct = rp.found_of(T2["train_deep"], k, ecl, K)
        Pt = rp.plan(St["MU_train"], St["SD_train"], St["RS_train"], nc, k, kap_of(k, scale), m, f, grow)
        gam[k] = {r: rp.calibrate(Pt["g"], Nct, k, r) for r in TARGETS}
        log(tag, "k", k, "gamma", {r: round(g, 3) for r, g in gam[k].items()}, "no root (train)", float(np.mean(~np.isfinite(Pt["tau"]))))
    for k in KGRID:
        Nc = rp.found_of(T2["test_deep"], k, ecl, K)
        P = rp.plan(St["MU_test"], St["SD_test"], St["RS_test"], nc, k, kap_of(k, scale), m, f, grow)
        row = res["ks"].setdefault(str(k), {})
        for r in TARGETS:
            e = row.setdefault(str(r), {})
            g = tag
            e[f"{g}_own"] = dict(gamma=gam[k][r], **rp.deliver(P, gam[k][r], Nc, k))
            for sname, ks in list(STORED.items()) + ([("s7k", sorted(set(STORED["s7"]) | {knee}))] if scale else []):
                for how in ("near", "lin", "quad"):
                    gg = curve_gamma({kk: gam[kk][r] for kk in ks}, ks, k, how)
                    e[f"{g}_{sname}_{how}"] = dict(gamma=gg, **rp.deliver(P, gg, Nc, k))
            if tag == "g0":
                gt = rp.calibrate(P["g"], Nc, k, r)          # the test queries' own gamma (a bound)
                e["g0_test"] = dict(gamma=gt, **rp.deliver(P, gt, Nc, k))
                for kap in (1.0, 4.0, 16.0):
                    if kap == kappa:
                        continue
                    Ptk = rp.plan(St["MU_train"], St["SD_train"], St["RS_train"], nc, k, kap, m, f, grow)
                    gk = rp.calibrate(Ptk["g"], rp.found_of(T2["train_deep"], k, ecl, K), k, r)
                    Pk = rp.plan(St["MU_test"], St["SD_test"], St["RS_test"], nc, k, kap, m, f, grow)
                    e[f"kappa{kap:g}"] = dict(gamma=gk, **rp.deliver(Pk, gk, Nc, k))
                if TD is not None and TD.has("none", k):
                    e["today_set"] = TD.at("none", k, TD.psi_for("none", k, r))
                    e["today_k10psi"] = TD.at("none", k, TD.psi_for("none", 10, r, "train"))
            o = e[f"{g}_own"]; s = e[f"{g}_s4_lin"]; ts = e.get("today_set")
            log(f"{tag} k {k:<4} {r}: own g {o['gamma']:.2f} rec {o['recall']:.3f} rows {o['rows']:.0f} | s4 lin g {s['gamma']:.2f} "
                f"rec {s['recall']:.3f} rows {s['rows']:.0f} | quad {e[f'{g}_s4_quad']['recall']:.3f} near {e[f'{g}_s4_near']['recall']:.3f} "
                f"| s3 lin {e[f'{g}_s3_lin']['recall']:.3f} quad {e[f'{g}_s3_quad']['recall']:.3f}"
                + (f" | today@set psi {ts['psi']:.2f} rows {ts['rows']:.0f}" if ts else ""))
    res[f"gamma_{tag}"] = {str(k): v for k, v in gam.items()}
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/kcurve_{name}_{kind}.json", "w"), indent=1)
log("written")
