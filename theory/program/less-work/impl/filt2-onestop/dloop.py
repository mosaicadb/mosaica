# Lead D: gamma tuned live across queries for a reused visible set, without exact queries. The static stop (the
# reader's rule: effective k, kappa scaled, grown; rp.py) answers a stream of queries; every PERIOD-th query also reads
# the next X clusters past its stop (in zeta order) and records how many items enter its top k (here: true top-k items
# gained, an optimistic stand-in for "the answer changed"). gamma follows a stochastic-approximation loop toward the
# observed-gain rate that the target gives unfiltered (fitted on the training queries: g*(r) = the mean gain at the
# target's gamma), starting from the curve's gamma at the effective k. Reported per set: the queries until the running
# gamma settles within 0.05 of its final value, the delivered recall over the last half of the stream, its rows over
# today's at the set's psi, and the extra rows the sampled reads cost.
#   python3 dloop.py <name> <kind>  ->  out/dloop_<name>_<kind>.json
import json, sys
import numpy as np
import rp
from common2 import W1, W2, HERE, TARGETS, log

name, kind = sys.argv[1], sys.argv[2]
PERIOD, X, ETA, REPEAT = 20, 4, 0.5, 4
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
Tr = np.load(f"{W1}/{name}/truth_{kind}.npz")
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
TL = np.load(f"{W2}/{name}/tilt_{kind}.npz")
TD = rp.Today(f"{W2}/{name}/today2_{kind}.npz")
TT = rp.Today(f"{W2}/{name}/today2t_{kind}.npz")
cal = json.load(open(f"{W1}/{name}/calib.json"))["kinds"][kind]["cal"]
kappa = float(cal["targets"][0][2]); m = int(cal["rules"][0][0]); f = float(cal["rules"][0][1])
nc, ecl = St["nc"].astype(np.float64), St["ecl"].astype(np.int64)
K, NALL = len(nc), nc.sum()
kap_of = lambda k: max(1.0, min(kappa, kappa * 10 / k))
S7 = sorted({1, 3, 10, 30, 100, 300, 1000, int(round(kappa * 10))})
curve = {kk: {} for kk in S7}
for kk in S7:
    Pt = rp.plan(St["MU_train"], St["SD_train"], St["RS_train"], nc, kk, kap_of(kk), m, f, 2.0)
    for r in TARGETS:
        curve[kk][r] = rp.calibrate(Pt["g"], rp.found_of(T2["train_deep"], kk, ecl, K), kk, r)
gam_at = lambda r, keff: float(np.interp(np.log(max(keff, 1)), np.log(S7), [curve[x][r] for x in S7]))


def per_query(P, Nc, k):
    """Per query: clusters in g order with their g, true items and rows (for any gamma: reads = g <= gamma, top-up)."""
    o = np.argsort(P["g"], axis=1, kind="stable")
    g = np.take_along_axis(P["g"], o, 1)
    fnd = np.take_along_axis(Nc, o, 1)
    rws = np.take_along_axis(P["nv"], o, 1)
    return g, np.cumsum(fnd, 1), np.cumsum(rws, 1)


def at(gq, fq, rq, gamma, k, extra=0):
    """One query at gamma: (recall, rows, the true items X clusters further would add, their rows)."""
    T = int(np.searchsorted(gq, gamma, side="right"))
    tk = int(np.argmax(rq >= k)) + 1 if (rq >= k).any() else len(rq)
    T = max(T, tk)
    T = min(T, len(gq))
    f0 = fq[T - 1] if T else 0
    r0 = rq[T - 1] if T else 0
    T2_ = min(T + extra, len(gq))
    return f0 / k, r0, (fq[T2_ - 1] - f0) / k if extra else 0.0, (rq[T2_ - 1] - r0) if extra else 0.0


# the target gain rate, unfiltered training queries at k = 10
k = 10
Pt = rp.plan(St["MU_train"], St["SD_train"], St["RS_train"], nc, k, kap_of(k), m, f, 2.0)
gq, fq, rq = per_query(Pt, rp.found_of(T2["train_deep"], k, ecl, K), k)
gstar = {}
for r in TARGETS:
    gm = curve[10][r]
    gstar[r] = float(np.mean([at(gq[i], fq[i], rq[i], gm, k, X)[2] for i in range(len(gq))]))
log("target gain rate at the unfiltered gamma", gstar)
res = dict(name=name, kind=kind, period=PERIOD, extra=X, eta=ETA, gstar=gstar, sets={})
SETS = ["random-25", "random-1", "region-25", "region-1", "cap-1", "top-25", "bottom-25", "tilt-0.25", "tilt-0.5", "tilt-1"]
rng = np.random.default_rng(3)
for fs in SETS:
    tilt = fs.startswith("tilt")
    nv = (TL if tilt else Tr)[f"nvis_{fs}"].astype(np.float64)
    truth = TL[f"test_truth_{fs}"] if tilt else Tr[f"test_truth_{fs}"]
    keff = k * NALL / nv.sum()
    P = rp.plan(St["MU_test"], St["SD_test"], St["RS_test"], nv, k, kap_of(keff), m, f, 2.0)
    gq, fq, rq = per_query(P, rp.found_of(truth, k, ecl, K), k)
    nq = len(gq)
    TS = TT if tilt else TD
    row = {}
    for r in TARGETS:
        gamma = gam_at(r, keff)
        order = np.concatenate([rng.permutation(nq) for _ in range(REPEAT)])
        hist, rec, rows, extra_rows = [], [], [], 0.0
        for t, qi in enumerate(order):
            sample = t % PERIOD == 0
            rc, rw, gain, xr = at(gq[qi], fq[qi], rq[qi], gamma, k, X if sample else 0)
            rec.append(rc); rows.append(rw)
            if sample:
                extra_rows += xr
                # stochastic approximation on log scale of the gain: more gain than the target -> read more
                gamma += ETA * (gain - gstar[r]) / max(gstar[r], 1e-3) * 0.1
            hist.append(gamma)
        hist = np.array(hist)
        fin = hist[-1]
        settle = int(np.argmax(np.abs(hist - fin) < 0.05 * max(abs(fin), 1)))
        half = len(order) // 2
        ts = TS.at(fs, k, TS.psi_for(fs, k, r)) if TS.has(fs, k) else None
        b = ts["rows"] if ts else float("nan")
        gt = rp.calibrate(P["g"], rp.found_of(truth, k, ecl, K), k, r)
        e = dict(start=gam_at(r, keff), final=float(fin), stage3=gt, settle_queries=settle,
                 recall_late=float(np.mean(rec[half:])), rows_late=float(np.mean(rows[half:])), rows_today=b,
                 extra_rows_per_query=extra_rows / len(order))
        row[str(r)] = e
        log(f"{fs:<10} {r}: gamma {e['start']:.2f} -> {fin:.2f} (stage 3 {gt:.2f}) settled after {settle} | late recall {e['recall_late']:.3f} "
            f"rows/today {e['rows_late'] / b:.2f} | extra rows a query {e['extra_rows_per_query']:.0f} ({e['extra_rows_per_query'] / b:.3f} of today's)")
    res["sets"][fs] = row
json.dump(res, open(f"{HERE}/out/dloop_{name}_{kind}.json", "w"), indent=1)
log("written")
