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


GRID = np.arange(0, 12, 0.02)


def grid_mats(gq, fq, rq, k):
    """Every query's recall and rows at every gamma of GRID (the reader's top-up to k rows included)."""
    nq = len(gq)
    RG, RR = np.zeros((nq, len(GRID))), np.zeros((nq, len(GRID)))
    for i in range(nq):
        T = np.searchsorted(gq[i], GRID, side="right")
        tk = int(np.argmax(rq[i] >= k)) + 1 if (rq[i] >= k).any() else len(rq[i])
        T = np.minimum(np.maximum(T, tk), len(gq[i]))
        RG[i] = np.where(T > 0, fq[i][T - 1], 0) / k
        RR[i] = np.where(T > 0, rq[i][T - 1], 0)
    return RG, RR


# the target gain rate, unfiltered training queries at k = 10
k = 10
Pt = rp.plan(St["MU_train"], St["SD_train"], St["RS_train"], nc, k, kap_of(k), m, f, 2.0)
gq, fq, rq = per_query(Pt, rp.found_of(T2["train_deep"], k, ecl, K), k)
gstar = {}
for r in TARGETS:
    gm = curve[10][r]
    gstar[r] = float(np.mean([at(gq[i], fq[i], rq[i], gm, k, X)[2] for i in range(len(gq))]))
log("target gain rate at the unfiltered gamma", gstar)
# D2's proxy bias, unfiltered: proxy recall (against the deep reference read) minus true recall at each target's gamma
DREF = 1.0
bias = {}
for r in TARGETS:
    gm, gref0 = curve[10][r], curve[10][0.99] + DREF
    pr_ = np.mean([1 - (at(gq[i], fq[i], rq[i], gref0, k)[0] - at(gq[i], fq[i], rq[i], gm, k)[0]) for i in range(len(gq))])
    tr_ = np.mean([at(gq[i], fq[i], rq[i], gm, k)[0] for i in range(len(gq))])
    bias[r] = float(pr_ - tr_)
log("D2 proxy bias (unfiltered)", bias)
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
        # D2: N sampled queries read on to a deep reference dial (the curve's 0.99 gamma at k_eff + DREF); each one's
        # proxy recall at any gamma = 1 - (true items the deeper read adds) / k; gamma = the least whose mean proxy
        # recall reaches the target plus the proxy's bias measured unfiltered (training queries, at their gamma)
        gref = gam_at(0.99, keff) + DREF
        RG, RR = grid_mats(gq, fq, rq, k)
        ref = np.array([at(gq[i], fq[i], rq[i], gref, k) for i in range(nq)])     # recall, rows at the reference dial
        for Nd in (50, 100, 200):
            outs = []
            for d in range(5):
                idx = rng.choice(nq, Nd, replace=False)
                proxy = 1 - (ref[idx, 0][:, None] - RG[idx])               # per sampled query and grid gamma
                ok = np.flatnonzero((proxy.mean(0) >= r + bias[r] - 1e-12) & (GRID <= gref))
                j = ok[0] if len(ok) else int(np.searchsorted(GRID, gref))
                j = min(j, len(GRID) - 1)
                outs.append(dict(gamma=float(GRID[j]), recall=float(RG[:, j].mean()), rows=float(RR[:, j].mean()), ref_rows=float(ref[idx, 1].mean())))
            e[f"d2_{Nd}"] = dict(gamma=float(np.mean([o["gamma"] for o in outs])), recall=float(np.mean([o["recall"] for o in outs])),
                                 worst=float(min(o["recall"] for o in outs)), rows=float(np.mean([o["rows"] for o in outs])),
                                 ref_rows=float(np.mean([o["ref_rows"] for o in outs])))
        row[str(r)] = e
        d2 = e["d2_200"]
        log(f"{fs:<10} {r}: gamma {e['start']:.2f} -> {fin:.2f} (stage 3 {gt:.2f}) settled after {settle} | late recall {e['recall_late']:.3f} "
            f"rows/today {e['rows_late'] / b:.2f} | extra rows a query {e['extra_rows_per_query']:.0f} ({e['extra_rows_per_query'] / b:.3f} of today's)"
            f" || D2 200: gamma {d2['gamma']:.2f} recall {d2['recall']:.3f} (worst {d2['worst']:.3f}) rows/today {d2['rows'] / b:.2f}, a sampled query reads "
            f"{d2['ref_rows'] / b:.1f} times today's; D2 50: {e['d2_50']['recall']:.3f} (worst {e['d2_50']['worst']:.3f}) {e['d2_50']['rows'] / b:.2f}")
    res["sets"][fs] = row
json.dump(res, open(f"{HERE}/out/dloop_{name}_{kind}.json", "w"), indent=1)
log("written")
