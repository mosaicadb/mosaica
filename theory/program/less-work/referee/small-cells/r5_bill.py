# Referee check R5: a like-for-like count for "a private code per cell, read lazily inside opened parents" against
# plain flat clusters, with the number of parents opened as its own term (test S10's input).
# Nested cells of the gate (seed 0); keys: leave-out exact mean, and the 256-bit product-quantiser codes of the mean
# (8-bit sub-vectors as measurement 4; 4-bit sub-vectors). Policy "best P" of the gate's measurement 1: the sub-centres
# of the P best parents (by mu_p + 3 sigma_p) are keyed, their cells read in decreasing key, nothing else is read.
# For each P: rows to recall 0.9 (if reachable), keys formed. Then, for a cost c_open rows-equivalent per opened parent
# and c_key per key, the P that minimises rows + c_open P + c_key keys, beside flat clusters of every size
# (the gate's out/lo_all.csv: leave-out mu + psi sigma rows and cells read; a flat cell read is an opening).
# Each P also records the cells read (a cell read inside an opened parent is a "run" in the open-cost study's terms;
# r8_tables.py prices it). The centre scan is left out on both sides (a stored level above the centres is assumed to make it equal), which
# favours the flat sizes below 2,000 rows.
# With R5_SPREAD=1 every nested key carries the parent's own spread, key + psi sigma_parent (psi the best on the grid
# 0..4 by 0.25 with every parent open), so that both sides of the comparison have a spread.
# IDEALISED READER, as the gate's.   [R5_SPREAD=1] python3 r5_bill.py <name> <kind> <size>
import sys, json, csv, os
import numpy as np
from rcommon import *

name, kind, size = sys.argv[1], sys.argv[2], int(sys.argv[3]); seed = 0
n = meta(name)["n"]
Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32); nq = len(Q); ks = kind_slice(name, kind)
tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz"); T = tr["ids"][:, :K_ANS]; SC = tr["scores"][:, :K_ANS].astype(np.float64)
Ap = np.load(f"{GATE}/{name}/acc_flat_pc2000_s{seed}.npz"); Mp = Ap["m"].astype(np.float32)
mup = Ap["mu"][ks].astype(np.float64); sigp = Ap["sig"][ks].astype(np.float64); K1 = len(Mp)
A = np.load(f"{GATE}/{name}/acc_nest_pc{size}_s{seed}.npz")
nc, par, m = A["nc"], A["parent"].astype(np.int64), A["m"].astype(np.float32)
mu = A["mu"][ks].astype(np.float32)
sub = np.load(f"{GATE}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
S = len(nc); N = int(nc.sum())
Nc = neighbour_counts(sub, T, S)
mu2 = leaveout_mu(mu, nc, sub, T, SC); del mu
nsub = np.bincount(par, minlength=K1).astype(np.float64)
Rr = np.linalg.qr(np.random.default_rng(3).standard_normal((n, n)))[0].astype(np.float32)
O = m - Mp[par]; Or = O @ Rr
keys = {"leave-out exact mean": mu2}
for words, per in ((256, 8), (16, 4)):
    M = 256 // per; rng = np.random.default_rng(31 + seed); Ohr = np.zeros_like(Or)
    for p in np.array_split(np.arange(n), M):
        C = ekmeans(Or[:, p], min(words, S // 2), rng, 15); Ohr[:, p] = C[nearest(Or[:, p], C)]
    keys[f"256-bit code, {words} words a sub-vector"] = (Q @ (Mp[par] + Ohr @ Rr.T).T).astype(np.float32)
    log("coded", words)
SPREAD = bool(os.environ.get("R5_SPREAD"))
if SPREAD:
    sp = sigp[:, par].astype(np.float32)
    for kn in list(keys):
        best = min((rows_at(keys[kn] + p * sp, nc, Nc, 0.9)[0], p) for p in np.arange(0, 4.01, 0.25))
        keys[kn] = keys[kn] + np.float32(best[1]) * sp
        log(kn, "psi", best[1], "rows", round(best[0]))
    del sp
rankp = np.argsort(np.argsort(-(mup + 3 * sigp), 1), 1)[:, par]            # rank of each cell's parent, nq x S
PG = [2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, K1]
tie = 1e-9 * np.arange(S)[None, :]
curves_P = {}
for kn, key in keys.items():
    rowsP = []
    for P in PG:
        inc = rankp < P
        kk = np.where(inc, key - tie, -1e9)
        order = np.argsort(-kk, 1, kind="stable")
        ncm = np.where(inc, nc[None, :], 0.0); Nm = np.where(inc, Nc, 0)
        rows = np.concatenate([[0], np.cumsum(np.take_along_axis(ncm, order, 1), 1).mean(0)])
        rec = np.concatenate([[0], np.cumsum(np.take_along_axis(Nm, order, 1), 1).mean(0) / K_ANS])
        rw, cr = at(rows, rec, 0.9)
        rowsP.append((P, float(rw), float(inc.sum(1).mean()), float(cr)))        # P, rows, keys formed, cells read
        del inc, kk, order, ncm, Nm
    curves_P[kn] = rowsP
    log(kn, [(x[0], None if np.isnan(x[1]) else round(x[1])) for x in rowsP])
# flat sizes from the gate's leave-out table
flat = {}
for r in csv.DictReader(open("/home/user/liminal/theory/program/less-work/gates/small-cells/out/lo_all.csv")):
    if (r["dataset"], r["kind"], r["seed"], r["arrangement"], r["keys"], r["recall"]) == (name, kind, "0", "flat", "leaveout", "0.9"):
        flat[int(r["size"])] = (float(r["rows_mupsi"]), float(r["cells_mupsi"]), int(r["K"]))
print(f"\n## {name} {kind}: nested cells of {size} rows in 2,000-row parents, recall 0.9; rows to recall by P parents opened"
      + ("; every key + psi sigma_parent" if SPREAD else "; keys without a spread"))
print("| P | " + " | ".join(keys) + " |"); print("|---|" + "---|" * len(keys))
for i, P in enumerate(PG):
    print(f"| {P} | " + " | ".join("–" if np.isnan(curves_P[k][i][1]) else f"{curves_P[k][i][1]:,.0f}" for k in keys) + " |")
print("\nflat cells, leave-out mu + psi sigma (rows, cells read): " + "; ".join(f"{b}: {v[0]:,.0f}, {v[1]:.0f}" for b, v in sorted(flat.items())))
print("\n| c_open (rows) | c_key (rows) | best flat: size, total | " + " | ".join(f"{k}: P, rows, keys, total" for k in keys) + " | best nested / best flat |")
print("|---|---|---|" + "---|" * (len(keys) + 1))
out = []
for c_open in (0, 30, 100, 300, 600):
    for c_key in (0.1, 1.0, 2.0):
        bf = min(((v[0] + c_open * v[1]), b) for b, v in flat.items())
        cells = []; bestn = np.inf
        for k in keys:
            cand = [(rw + c_open * P + c_key * kf, P, rw, kf) for P, rw, kf, _ in curves_P[k] if not np.isnan(rw)]
            t = min(cand); cells.append(f"{t[1]}, {t[2]:,.0f}, {t[3]:,.0f}, {t[0]:,.0f}")
            if "code" in k:
                bestn = min(bestn, t[0])
        print(f"| {c_open} | {c_key} | {bf[1]}, {bf[0]:,.0f} | " + " | ".join(cells) + f" | {bestn / bf[0]:.2f} |")
        out.append(dict(c_open=c_open, c_key=c_key, best_flat=bf, best_coded=bestn))
json.dump(dict(curves=curves_P, flat=flat, bill=out), open(f"{OUT}/r5_{name}_{kind}_{size}{'_spread' if SPREAD else ''}.json", "w"), indent=1)
