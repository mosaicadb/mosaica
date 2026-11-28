# The effective k under visible sets between random and region (tilt.py), k = 10, replayed as keff.py: gamma off the
# unfiltered k-curve (stored k 1, 3, 10, 30, 100, 300, 1,000) at k N / N_vis and at the local share, the clusters priced
# first grown to 2 kappa k visible rows; stage 3 (gamma fitted on the set's test queries) as the bound; today's stop
# at the set's psi (today2.py tilt) and at the unfiltered psi. Where does the effective k stop holding, in dispersion?
#   python3 tiltrep.py <name> <kind>  ->  out/tilt_<name>_<kind>.json
import json, os, sys
import numpy as np
import rp
from common2 import W1, W2, HERE, TARGETS, log

name, kind = sys.argv[1], sys.argv[2]
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
TL = np.load(f"{W2}/{name}/tilt_{kind}.npz")
cal = json.load(open(f"{W1}/{name}/calib.json"))["kinds"][kind]["cal"]
kappa = float(cal["targets"][0][2]); m = int(cal["rules"][0][0]); f = float(cal["rules"][0][1])
nc, ecl = St["nc"].astype(np.float64), St["ecl"].astype(np.int64)
K, NALL = len(nc), nc.sum()
TD = rp.Today(f"{W2}/{name}/today2t_{kind}.npz") if os.path.exists(f"{W2}/{name}/today2t_{kind}.npz") else None
TU = rp.Today(f"{W2}/{name}/today2_{kind}.npz")
S7 = [1, 3, 10, 30, 100, 300, 1000]
curve = {}
for kk in S7:
    Pt = rp.plan(St["MU_train"], St["SD_train"], St["RS_train"], nc, kk, kappa, m, f, 2.0)
    curve[kk] = {r: rp.calibrate(Pt["g"], rp.found_of(T2["train_deep"], kk, ecl, K), kk, r) for r in TARGETS}
gam_at = lambda r, keff: np.interp(np.log(np.maximum(keff, 1.0)), np.log(S7), [curve[x][r] for x in S7])
res = dict(name=name, kind=kind, sets={})
k = 10
for key in sorted([x for x in TL.files if x.startswith("disp_")], key=lambda x: float(TL[x])):
    fs = key[len("disp_"):]
    nv = TL[f"nvis_{fs}"].astype(np.float64)
    Nc = rp.found_of(TL[f"test_truth_{fs}"], k, ecl, K)
    P = rp.plan(St["MU_test"], St["SD_test"], St["RS_test"], nv, k, kappa, m, f, 2.0, NCt=nc)
    row = dict(disp=float(TL[key]), nvis=int(nv.sum()), targets={})
    for r in TARGETS:
        e = {}
        g = float(gam_at(r, k * NALL / nv.sum()))
        e["keff_glob"] = dict(gamma=g, **rp.deliver(P, g, Nc, k))
        gl = gam_at(r, k / np.maximum(P["share"], 1e-6))
        e["keff_loc"] = dict(gamma=float(np.median(gl)), **rp.deliver(P, gl, Nc, k))
        gt = rp.calibrate(P["g"], Nc, k, r)
        e["stage3"] = dict(gamma=gt, **rp.deliver(P, gt, Nc, k))
        if TD is not None:
            e["today_set"] = TD.at(fs, k, TD.psi_for(fs, k, r))
            e["today_unf"] = TD.at(fs, k, TU.psi_for("none", 10, r, "train"))
        row["targets"][str(r)] = e
        b = e["today_set"]["rows"] if e.get("today_set") else np.nan
        log(f"{fs} disp {row['disp']:.1f} {r}: glob {e['keff_glob']['recall']:.3f}/{e['keff_glob']['rows'] / b:.2f} "
            f"loc {e['keff_loc']['recall']:.3f}/{e['keff_loc']['rows'] / b:.2f} s3 {e['stage3']['rows'] / b:.2f} "
            + (f"unf {e['today_unf']['recall']:.3f}/{e['today_unf']['rows'] / b:.2f}" if e.get("today_unf") else ""))
    res["sets"][fs] = row
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/tilt_{name}_{kind}.json", "w"), indent=1)
log("written")
