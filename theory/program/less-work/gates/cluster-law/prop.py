# Is the far tail carried by a stable set of rows? A learned per-row propensity: the number of TRAINING queries that put
# the row at z >= 3 in its own cluster (from tailsrc.py). Where the test queries' true neighbours sit by it, and the
# simple partial reader (first R clusters whole, then the top fraction f of each cluster by propensity) against
# whole clusters, as partial.py's outer_f. Needs one stored scalar per row and the rows sorted by it.
#   python3 prop.py <name> [pc]   (seed 0)  -> out/prop_<name>_pc<pc>.csv
import csv, sys
import numpy as np
from common import WORK, HERE, RECALLS, K_ANS, log, part_path, query_sets, curves, at, found_matrix

name = sys.argv[1]; pc = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
D = np.load(f"{WORK}/{name}/pass_pc{pc}_s0.npz")
E = np.load(f"{WORK}/{name}/tailsrc_pc{pc}.npz")
qs = query_sets(name)
names = [str(x) for x in D["names"]]; kinds = [str(x) for x in D["kinds"]]
sid = D["sid"]; nc = D["nc"].astype(np.int64); K = len(nc)
assign = np.load(part_path(name, pc, 0))["assign"].astype(np.int64)
MU, SD = D["MU"].astype(np.float64), D["SD"].astype(np.float64)
ev = E["events"]
perm = np.argsort(assign, kind="stable"); cst = np.searchsorted(assign[perm], np.arange(K + 1))
rng = np.random.default_rng(0)
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
RS = [1, 2, 3, 5, 10, 20]
FS = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.75]
out = []
for kind in kinds:
    te, tr = names.index(f"test_{kind}"), names.index(f"train_{kind}")
    prop = ev[tr, 0].astype(np.float64) + 1e-3 * rng.random(len(assign))     # ties broken at random
    pq = np.empty(len(assign))
    for c in range(K):
        idx = perm[cst[c]:cst[c + 1]]
        r = np.empty(len(idx)); r[np.argsort(prop[idx], kind="stable")] = np.arange(len(idx))
        pq[idx] = (r + 0.5) / len(idx)
    # stability: Spearman-free summary, share of test z>=3 events in the top 1% / 10% of rows by training propensity
    tev = ev[te, 0].astype(np.float64)
    for top in (0.01, 0.1):
        out.append(dict(dataset=name, kind=kind, pc=pc, what=f"share of test z>=3 events in top {top:.0%} rows by train propensity (within cluster)",
                        value=float(tev[pq >= 1 - top].sum() / tev.sum())))
    out.append(dict(dataset=name, kind=kind, pc=pc, what="rows with any train z>=3 event", value=float((ev[tr, 0] > 0).mean())))
    Ntr = found_matrix(assign, qs[f"train_{kind}"][1], K)
    mtr = sid == tr
    psi = min((at(*curves(MU[mtr] + p * SD[mtr], nc, Ntr)[:2], 0.95)[0], p) for p in PSIS)[1]
    res = {}
    for role, si in (("train", tr), ("test", te)):
        m = sid == si; mu, sg = MU[m], SD[m]; nq = len(mu)
        T = qs[f"{role}_{kind}"][1][:, :K_ANS].astype(np.int64)
        order = np.argsort(-(mu + psi * sg), axis=1, kind="stable")
        pos = np.empty_like(order); np.put_along_axis(pos, order, np.arange(K)[None, :].repeat(nq, 0), 1)
        nrow = T.ravel(); nqq = np.repeat(np.arange(nq), K_ANS); npos = pos[nqq, assign[nrow]]
        if role == "test":
            for rg, (lo, hi) in {"first": (0, 0), "2-3": (1, 2), "4-10": (3, 9), "11+": (10, 10 ** 9), "not first": (1, 10 ** 9)}.items():
                mm = (npos >= lo) & (npos <= hi)
                out.append(dict(dataset=name, kind=kind, pc=pc, what=f"neighbours ranked {rg}: share in top quartile by propensity",
                                value=float((pq[nrow][mm] >= 0.75).mean())))
                out.append(dict(dataset=name, kind=kind, pc=pc, what=f"neighbours ranked {rg}: median propensity quantile",
                                value=float(np.median(pq[nrow][mm]))))
        ncord = nc[order]
        for R in RS:
            for f in FS:
                rows_pp = np.where(np.arange(K)[None, :] < R, ncord, np.ceil(f * ncord))
                ok = (npos < R) | (pq[nrow] >= 1 - f)
                rw = np.concatenate([[0], np.cumsum(rows_pp, 1).mean(0)])
                rec = np.concatenate([[0], np.cumsum(np.bincount(npos[ok], minlength=K)[:K]) / (nq * K_ANS)])
                res[(role, R, f)] = {r: at(rw, rec, r)[0] for r in RECALLS}
        rw = np.concatenate([[0], np.cumsum(ncord, 1).mean(0)])
        rec = np.concatenate([[0], np.cumsum(np.bincount(npos, minlength=K)[:K]) / (nq * K_ANS)])
        res[(role, "whole")] = {r: at(rw, rec, r)[0] for r in RECALLS}
    for r in RECALLS:
        cands = [(res[("train", R, f)][r], (R, f)) for R in RS for f in FS if not np.isnan(res[("train", R, f)][r])]
        R, f = min(cands)[1]
        out.append(dict(dataset=name, kind=kind, pc=pc, what=f"outer_f[propensity] rows at {r} (R={R}, f={f}, chosen on train)",
                        value=res[("test", R, f)][r]))
        out.append(dict(dataset=name, kind=kind, pc=pc, what=f"whole rows at {r}", value=res[("test", "whole")][r]))
    log(kind, "done")
with open(f"{HERE}/out/prop_{name}_pc{pc}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
for o in out:
    print(o["kind"], o["what"], round(o["value"], 4))
