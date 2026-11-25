# Two small checks.
# (1) The retention ceiling of Proposition 2.3 on the test queries: the centred mean of the best b scores over the
#     centred mean of the best 10, b = 31 and 100 (truth files hold 100 scores), centred at the field's mean q.xbar.
# (2) A cell's description as a choice of key: shared-codebook cells with the composed key q.(m_parent + w_j) against
#     the same cells' exact means, test rows and the ratio predicted from build pairs by exp(delta Xi).
#   python3 extras.py <name> <seed> <size> <G>
import sys, json
import numpy as np
from p09lib import *

name, seed, size, G = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
meta = json.load(open(f"{PREP}/{name}/meta.json"))
PM = np.load(f"{W9}/{name}/parent_means_s{seed}.npz"); Mp = PM["M"]; xbar = PM["xbar"]
print("(1) retention ceiling")
for kind in meta["kinds"]:
    Q = np.load(f"{PREP}/{name}/q_{kind}.npy"); sc = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["scores"].astype(np.float64)
    yb = (Q @ xbar)[:, None]
    for b in (31, 100):
        c = (sc[:, :b] - yb).mean(1) / (sc[:, :10] - yb).mean(1)
        print(f"  {name} {kind}: b = {b}: mean ceiling {c.mean():.3f}, ratio of means {(sc[:, :b] - yb).mean() / (sc[:, :10] - yb).mean():.3f}")
print("(2) composed key against the same cells' exact means")
a, par, info = build_add(name, seed, size, G, Mp)
ref = np.load(f"{W9}/{name}/assign_add{G}_pc{size}_s{seed}.npy")
print("  rebuilt assignment equals the stored one:", bool((a == ref).all()))
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
K2 = info["K2"]; full = a1.astype(np.int64) * K2
# codeword index of each compacted cell: recover from one member row
first = np.zeros(int(a.max()) + 1, np.int64); first[a[::-1]] = np.arange(len(a))[::-1]
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
Xf = corpus_rows(name, first); Rf = Xf - Mp[par]
j = np.array([nearest(Rf[i:i + 1], info["W"][info["grp"][par[i]]])[0] for i in range(len(par))])
Mcomp = (Mp[par] + info["W"][info["grp"][par], j]).astype(np.float32)
r = cell_means(name, {"c": a}); Mex, nc = r["c"]
sn = np.load(f"{GA}/{name}/sample_nn.npz"); Qb = corpus_rows(name, sn["rows"])
res = {}
for kind in meta["kinds"]:
    Q = np.load(f"{PREP}/{name}/q_{kind}.npy"); t = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    for tag, M in (("exact mean", Mex), ("composed key", Mcomp)):
        ev = evaluate(M, nc, a, Q, t["ids"], t["scores"], betas=BETAS[:1])
        res[(kind, tag)] = (rows_at(ev, 0.9), rows_at(ev, 0.95))
for tag, M, selfr in (("exact mean", Mex, sn["rows"]), ("composed key", Mcomp, None)):
    ev = evaluate(M, nc, a, Qb, sn["nn"], sn["sc"], self_rows=selfr)
    R, _ = rate(ev)
    res[("build", tag)] = (np.quantile(R, 0.1), np.quantile(R, 0.05), nc.sum() * np.quantile(ev["U"], 0.9), nc.sum() * np.quantile(ev["U"], 0.95))
for kind in meta["kinds"]:
    e, c = res[(kind, "exact mean")], res[(kind, "composed key")]
    print(f"  {name} {kind} size {size}: test rows exact mean {e[0]:.0f} / {e[1]:.0f}, composed key {c[0]:.0f} / {c[1]:.0f}; "
          f"ratio {c[0] / e[0]:.2f} / {c[1] / e[1]:.2f}")
e, c = res[("build", "exact mean")], res[("build", "composed key")]
print(f"  build pairs: Xi_0.9 {e[0]:.3f} -> {c[0]:.3f}, Xi_0.95 {e[1]:.3f} -> {c[1]:.3f}; predicted ratio {np.exp(e[0] - c[0]):.2f} / {np.exp(e[1] - c[1]):.2f}; "
      f"N*M_r ratio {c[2] / e[2]:.2f} / {c[3] / e[3]:.2f}")
