# Referee check R7: the coded sub-centre key with a spread that costs nothing new, the parent's own sigma_p(q)
# (the gate's measurement 4 reads coded keys with no spread and compares with the parents' centre order; the index's
# own order of parents has a spread). Nested cells of the gate, seed 0. Keys: leave-out exact mean; 256-bit and
# 128-bit product-quantiser codes of the mean (256 words a sub-vector, as measurement 4). Spread: none, or
# psi * sigma_parent (best psi on the grid 0..4 by 0.25; the scale sqrt(1 - share) is absorbed in psi).
# Reference: the 2,000-row parents read whole in their own orders mu and mu + psi sigma (exact; a 2,000-row cell's
# statistics carry 4 % of memory at most by the gate's table).
# IDEALISED READER, as the gate's.   python3 r7_spread.py <name> <kind> <size>
import sys, json
import numpy as np
from rcommon import *

name, kind, size = sys.argv[1], sys.argv[2], int(sys.argv[3]); seed = 0
n = meta(name)["n"]
Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32); nq = len(Q); ks = kind_slice(name, kind)
tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz"); T = tr["ids"][:, :K_ANS]; SC = tr["scores"][:, :K_ANS].astype(np.float64)
Ap = np.load(f"{GATE}/{name}/acc_flat_pc2000_s{seed}.npz"); Mp = Ap["m"].astype(np.float32)
mup = Ap["mu"][ks].astype(np.float32); sigp = Ap["sig"][ks].astype(np.float32); ncp = Ap["nc"]; K1 = len(Mp)
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
Ncp = neighbour_counts(a1, T, K1)
PS = np.arange(0, 4.01, 0.25)
par_mu = {r: rows_at(mup, ncp, Ncp, r) for r in (0.9, 0.95)}
par_ps = {r: min(rows_at(mup + p * sigp, ncp, Ncp, r) for p in (0, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6)) for r in (0.9, 0.95)}
A = np.load(f"{GATE}/{name}/acc_nest_pc{size}_s{seed}.npz")
nc, par, m = A["nc"], A["parent"].astype(np.int64), A["m"].astype(np.float32)
sub = np.load(f"{GATE}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
S = len(nc); Nc = neighbour_counts(sub, T, S)
mu2 = leaveout_mu(A["mu"][ks], nc, sub, T, SC)
Rr = np.linalg.qr(np.random.default_rng(3).standard_normal((n, n)))[0].astype(np.float32)
O = m - Mp[par]; Or = O @ Rr
keys = {"leave-out exact mean": mu2}
for bits in (256, 128):
    rng = np.random.default_rng(31 + seed); Ohr = np.zeros_like(Or)
    for p in np.array_split(np.arange(n), bits // 8):
        C = ekmeans(Or[:, p], min(256, S // 2), rng, 15); Ohr[:, p] = C[nearest(Or[:, p], C)]
    keys[f"{bits}-bit code"] = (Q @ (Mp[par] + Ohr @ Rr.T).T).astype(np.float32)
sp = sigp[:, par]
print(f"\n## {name} {kind}, nested cells of {size} rows; parents read whole: mu order {par_mu[0.9][0]:,.0f} rows ({par_mu[0.9][1]:.1f} parents)"
      f" at recall 0.9, {par_mu[0.95][0]:,.0f} at 0.95; mu + psi sigma {par_ps[0.9][0]:,.0f} ({par_ps[0.9][1]:.1f} parents), {par_ps[0.95][0]:,.0f}")
print("| key | rows 0.9, no spread | rows 0.9, + psi sigma_parent (psi) | parents' mu + psi sigma over it | rows 0.95, no spread | rows 0.95, + psi sigma_parent | parents' mu + psi sigma over it |")
print("|---|---|---|---|---|---|---|")
res = {}
for kn, key in keys.items():
    row = []
    for r in (0.9, 0.95):
        r0 = rows_at(key, nc, Nc, r)[0]
        best = min((rows_at(key + p * sp, nc, Nc, r)[0], p) for p in PS)
        row += [r0, best[0], best[1], par_ps[r][0] / best[0]]
    res[kn] = row
    print(f"| {kn} | {row[0]:,.0f} | {row[1]:,.0f} ({row[2]}) | {row[3]:.2f} | {row[4]:,.0f} | {row[5]:,.0f} ({row[6]}) | {row[7]:.2f} |")
    log(kn)
json.dump(dict(parents_mu=par_mu, parents_mupsi=par_ps, keys=res), open(f"{OUT}/r7_{name}_{kind}_{size}.json", "w"), indent=1, default=float)
