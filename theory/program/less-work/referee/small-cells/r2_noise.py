# Referee check R2: Proposition 2.2's law (share of the log gain kept under key noise = 1/(1 + rho_e)) against data.
# The gate's S4 (a) adds noise of variance rho_e * vb to every cell's exact key, vb the row-weighted mean square of
# (mu_cell - mu_parent) over ALL cells of the corpus for that query. This script asks whether the offsets' variance
# is the same in the parents that matter, and repeats the test with (b) noise scaled to each parent's own offset
# variance, (c) keys without memory (leave-out) as base and as reference, (d) both.
# Also the quantities of Lemma 2.5: answers per answer-holding cell, the answer's height zeta over its cell's other
# rows in their sd, the shift of the key in sd of the offsets (global, as the gate, and local to the answer's parent).
# IDEALISED READER, as the gate's.   python3 r2_noise.py <name> <kind>     (nested cells of the gate, seed 0)
import sys, json
import numpy as np
from rcommon import *

name, kind = sys.argv[1], sys.argv[2]; seed = 0
Q = np.load(f"{PREP}/{name}/q_{kind}.npy"); nq = len(Q); ks = kind_slice(name, kind)
tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz"); T = tr["ids"][:, :K_ANS]; SC = tr["scores"][:, :K_ANS].astype(np.float64)
Ap = np.load(f"{GATE}/{name}/acc_flat_pc2000_s{seed}.npz")
mup = Ap["mu"][ks].astype(np.float64); sigp = Ap["sig"][ks].astype(np.float64); ncp = Ap["nc"]; K1 = len(ncp)
N = int(ncp.sum())
res = {}
for size in (31, 125):
    A = np.load(f"{GATE}/{name}/acc_nest_pc{size}_s{seed}.npz")
    nc, par = A["nc"], A["parent"].astype(np.int64)
    mu = A["mu"][ks].astype(np.float64); sig = A["sig"][ks].astype(np.float64)
    sub = np.load(f"{GATE}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    S = len(nc); w = nc / N
    order = np.argsort(par, kind="stable"); st = np.concatenate([[0], np.flatnonzero(np.diff(par[order])) + 1])
    Nc = neighbour_counts(sub, T, S)
    L = sub[T]; parL = par[L]
    d = mu - mup[:, par]
    vb = (d ** 2) @ w                                                   # global, per query (the gate's)
    vc = np.add.reduceat((nc[None, :] * d * d)[:, order], st, axis=1) / ncp[None, :]   # per (query, parent)
    rank = np.argsort(-mup, axis=1)
    out = dict(cells=S)
    for Pt in (1, 5, 20):
        ix = rank[:, :Pt]
        out[f"offset_var_top{Pt}_parents_over_global"] = float((np.take_along_axis(vc * ncp[None, :], ix, 1).sum(1)
                                                                / ncp[ix].sum(1) / vb).mean())
    vcL = np.take_along_axis(vc, parL, 1)
    out["offset_var_answer_parents_over_global"] = float((vcL / vb[:, None]).mean())
    out["offset_var_answer_parents_over_global_median"] = float(np.median(vcL / vb[:, None]))
    dL = np.take_along_axis(d, L, 1)
    out["answer_cell_offset_in_global_sd"] = float((dL / np.sqrt(vb)[:, None]).mean())
    out["answer_cell_offset_in_local_sd"] = float((dL / np.sqrt(vcL)).mean())
    # ---- leave-out statistics (Lemma 2.5)
    qi = np.repeat(np.arange(nq), K_ANS)
    S1 = np.zeros_like(mu); S2 = np.zeros_like(mu)
    np.add.at(S1, (qi, L.ravel()), SC.ravel()); np.add.at(S2, (qi, L.ravel()), (SC ** 2).ravel())
    n_ = nc[None, :] - Nc; safe = n_ > 0
    mu2 = np.where(safe, (nc[None, :] * mu - S1) / np.maximum(n_, 1), mu - 1.0)
    m2 = np.where(safe, (nc[None, :] * (sig ** 2 + mu ** 2) - S2) / np.maximum(n_, 1), 0)
    sig2 = np.sqrt(np.maximum(m2 - mu2 ** 2, 0))
    held = (Nc > 0) & safe
    hq, hc = np.nonzero(held)
    a_cnt = Nc[hq, hc]
    out["answers_per_answer_cell"] = float(a_cnt.mean())
    mu2L = np.take_along_axis(mu2, L, 1); sig2L = np.take_along_axis(sig2, L, 1)
    zeta = (SC - mu2L) / np.maximum(sig2L, 1e-9)
    out["zeta_mean"] = float(zeta.mean()); out["zeta_median"] = float(np.median(zeta))
    sh = (mu - mu2)[hq, hc]
    out["shift_mean_global_sd"] = float((sh / np.sqrt(vb)[hq]).mean()); out["shift_median_global_sd"] = float(np.median(sh / np.sqrt(vb)[hq]))
    out["shift_mean_local_sd"] = float((sh / np.sqrt(vc[hq, par[hc]])).mean())
    out["shift_median_local_sd"] = float(np.median(sh / np.sqrt(vc[hq, par[hc]])))
    out["shift_mean_in_sigma_w"] = float((sh / np.maximum(sig2[hq, hc], 1e-9)).mean())
    out["lemma_single_answer_shift_in_sigma_w"] = float((zeta / np.take_along_axis(nc[None, :].repeat(nq, 0), L, 1)).mean())
    ks_ = (mu + 3 * sig) - (mu2 + 3 * sig2)
    out["key_mu+3sigma_boost_in_sigma_w_mean"] = float((ks_[hq, hc] / np.maximum(sig2[hq, hc], 1e-9)).mean())
    out["key_mu+3sigma_boost_in_local_offset_sd"] = float((ks_[hq, hc] / np.sqrt(vc[hq, par[hc]])).mean())
    # ---- noise tests
    rng = np.random.default_rng(1234)
    tie = 1e-9 * np.arange(S)[None, :]
    rp = rows_at(mup[:, par] - tie, nc, Nc)[0]
    rx = rows_at(mu, nc, Nc)[0]; rxl = rows_at(mu2, nc, Nc)[0]
    out["rows_parents"] = rp; out["rows_exact"] = rx; out["rows_leaveout"] = rxl
    d2 = mu2 - mup[:, par]
    tests = []
    for rho in (0.25, 0.5, 1, 2, 4):
        z = rng.standard_normal(mu.shape)
        zg = z * np.sqrt(rho * vb)[:, None]
        zl = z * np.sqrt(rho * vc[:, par])
        lam = 1 / (1 + rho)
        row = dict(rho_e=rho, predicted=lam)
        for nm, base, noise, ref in (("global_exact", d, zg, rx), ("local_exact", d, zl, rx),
                                     ("global_leaveout", d2, zg, rxl), ("local_leaveout", d2, zl, rxl)):
            for shr in ("shrunk", "unshrunk"):
                key = mup[:, par] + (base + noise) * (lam if shr == "shrunk" else 1.0)
                rw = rows_at(key, nc, Nc)[0]
                row[f"{nm}_{shr}"] = float(np.log(rp / rw) / np.log(rp / ref))
        # what the law gives if the noise ratio that matters is the one in the answers' parents
        row["predicted_at_answer_parents"] = float((1 / (1 + rho * vb[:, None] / vcL)).mean())
        tests.append(row)
        log(name, size, rho, {k: round(v, 3) for k, v in row.items()})
    out["noise"] = tests
    res[size] = out
    print(f"\n## {name} {kind}, nested cells of {size} rows")
    for k, v in out.items():
        if k != "noise":
            print(f"  {k}: {v:.4g}")
    cols = [c for c in tests[0]]
    print("| " + " | ".join(cols) + " |"); print("|" + "---|" * len(cols))
    for t in tests:
        print("| " + " | ".join("%.3g" % t[c] for c in cols) + " |")
json.dump(res, open(f"{OUT}/r2_{name}_{kind}.json", "w"), indent=1)
