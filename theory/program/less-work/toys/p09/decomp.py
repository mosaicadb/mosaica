# Two-term decomposition of the out-ranking mass U = Gbar_q(a): for two arrangements A, B of the same corpus and the
# same (query, answer) pairs, the field of keys of one evaluated at the answer-cell keys of the other.
#   python3 decomp.py <name> <seed> <size> <arrA> <arrB> [queryset]
# Prints N * quantile_r of U for (field, keys) in AA, AB, BA, BB, r = 0.9, 0.95; and the isotropic share
# sum_c eta_c |m_c|^2 (1 - SSE/N), centred and uncentred, beside the share in the queries' metric.
import sys, json
import numpy as np
from p09lib import *

name, seed, size, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
qs = sys.argv[6] if len(sys.argv) > 6 else None
meta = json.load(open(f"{PREP}/{name}/meta.json"))
kind = qs or f"test_{list(meta['kinds'])[0]}"
if kind.startswith("test_"):
    Q = np.load(f"{PREP}/{name}/q_{kind[5:]}.npy"); t = np.load(f"{PREP}/{name}/truth_q_{kind[5:]}.npz")
    ids, sc, selfr = t["ids"][:, :10], t["scores"][:, :10], None
else:
    sn = np.load(f"{GA}/{name}/sample_nn.npz"); Q = corpus_rows(name, sn["rows"]); ids, sc, selfr = sn["nn"], sn["sc"], sn["rows"]


def load(arr):
    if arr == "nest":
        return np.load(f"{SC}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    if arr == "flat":
        return np.load(f"{SC}/{name}/flat_pc{size}_s{seed}.npz")["assign"]
    if arr == "parent":
        return np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
    return np.load(f"{W9}/{name}/assign_{arr}_pc{size}_s{seed}.npy")


asg = {A: load(A), B: load(B)}
mf = f"{W9}/{name}/means_{A}_{B}_pc{size}_s{seed}.npz"
import os
if not os.path.exists(mf):
    r = cell_means(name, asg)
    np.savez(mf, MA=r[A][0], nA=r[A][1], MB=r[B][0], nB=r[B][1], xbar=r["xbar"], T=r["T"])
R = np.load(mf)
Ms = {A: (R["MA"], R["nA"]), B: (R["MB"], R["nB"])}; xbar = R["xbar"]; T = R["T"]
N = Ms[A][1].sum()
for t in (A, B):
    M, nc = Ms[t]; eta = nc / N
    iso = eta @ (M.astype(np.float64) ** 2).sum(1)
    th = theta(M, nc, Q, T, xbar)
    print(f"{t}: K {len(nc)}  iso share uncentred {iso:.5f}  centred {(iso - xbar @ xbar) / (1 - xbar @ xbar):.5f}  "
          f"theta per-query mean {th[0].mean():.5f}  ratio of traces {th[1].sum() / th[2].sum():.5f}  "
          f"size cv {nc.std() / nc.mean():.3f}")
res = {}
keys = {}; fields = {}
nq = len(Q)
U = {k: np.zeros((nq, 10)) for k in ("AA", "AB", "BA", "BB")}
aK = {A: np.zeros((nq, 10)), B: np.zeros((nq, 10))}
for b0 in range(0, nq, 250):
    sl = slice(b0, min(nq, b0 + 250)); nb = sl.stop - sl.start; ar = np.arange(nb)
    srt = {}; cm = {}
    for t in (A, B):
        M, nc = Ms[t]; eta = nc / N
        Y = (Q[sl] @ M.T).astype(np.float64)
        if selfr is not None:
            c0 = asg[t][selfr[sl]]
            Y[ar, c0] = np.where(nc[c0] > 1, (Y[ar, c0] * nc[c0] - 1) / np.maximum(nc[c0] - 1, 1), -np.inf)
        aK[t][sl] = np.take_along_axis(Y, asg[t][ids[sl]], 1)
        o = np.argsort(Y, axis=1)                                    # ascending
        srt[t] = np.take_along_axis(Y, o, 1)
        cm[t] = np.cumsum(eta[o][:, ::-1], 1)[:, ::-1]               # mass with key >= sorted value
    for f, fl in (("A", A), ("B", B)):
        for k, kl in (("A", A), ("B", B)):
            for i in range(nb):
                p = np.searchsorted(srt[fl][i], aK[kl][sl][i], side="left")
                p = np.minimum(p, srt[fl].shape[1] - 1)
                U[f + k][b0 + i] = cm[fl][i, p]
print("N*M_r  (field, keys)        r=0.9     r=0.95")
for k in ("AA", "AB", "BA", "BB"):
    lab = f"field {A if k[0] == 'A' else B:8s} keys {A if k[1] == 'A' else B:8s}"
    print(f"  {lab}  {N * np.quantile(U[k], 0.9):9.0f} {N * np.quantile(U[k], 0.95):9.0f}   E ln U {np.log(U[k]).mean():.3f}")
d = aK[A] - aK[B]
print(f"answer-key difference {A} - {B}: mean {d.mean():.4f}  sd {d.std():.4f}; mean keys {aK[A].mean():.4f} {aK[B].mean():.4f}; "
      f"lower 10% quantile {np.quantile(aK[A], 0.1):.4f} {np.quantile(aK[B], 0.1):.4f}; answers' mean score {sc.mean():.4f}")
