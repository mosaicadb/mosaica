# Ten k-means seeds, LAION, 2,000 rows a cluster (gate A's ten partitions): rows read by the idealised reader on the
# test queries (mu key and mu + psi sigma), the split-half reliability of the seed effect, and the build-time
# functionals of proposal 09 on 5,000 corpus rows used as queries and 5,000 training captions.
#   python3 seeds.py  -> W9/laion/seeds.csv, seeds_acc.npz
import os, csv
import numpy as np
import scipy.sparse as sp
from p09lib import *

name = "laion"; PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6]
parts = []
for seed in range(10):
    f = f"{PREP}/{name}/part_pc2000_s{seed}.npz"
    if not os.path.exists(f):
        f = f"{GA}/{name}/part_pc2000_s{seed}.npz"
    parts.append(np.load(f)["assign"])
sets = {}
for kind in ("image", "text"):
    t = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    sets[f"test_{kind}"] = (np.load(f"{PREP}/{name}/q_{kind}.npy"), t["ids"][:, :10], t["scores"][:, :10], None)
sn = np.load(f"{GA}/{name}/sample_nn.npz")
sets["trainrows"] = (corpus_rows(name, sn["rows"]), sn["nn"], sn["sc"], sn["rows"])
t = np.load(f"{PREP}/{name}/truth_qtrain_text.npz")
sets["traintext"] = (np.load(f"{PREP}/{name}/qtrain_text.npy")[:5000], t["ids"][:5000, :10], t["scores"][:5000, :10], None)
names = list(sets); Qall = np.concatenate([sets[k][0] for k in names]).astype(np.float32)
off = np.cumsum([0] + [len(sets[k][0]) for k in names]); nQ = len(Qall)
accf = f"{W9}/{name}/seeds_acc.npz"
if not os.path.exists(accf):
    Ks = [int(a.max()) + 1 for a in parts]
    s1 = [np.zeros((K, nQ), np.float32) for K in Ks]; s2 = [np.zeros((K, nQ), np.float32) for K in Ks]
    msum = [np.zeros((K, Qall.shape[1])) for K in Ks]
    for s, X in corpus_chunks(name, 4000):
        S = X @ Qall.T; S2 = S * S; m = len(X); ar = np.arange(m)
        for i, a in enumerate(parts):
            A = sp.csr_matrix((np.ones(m, np.float32), (a[s:s + m], ar)), shape=(Ks[i], m))
            s1[i] += A @ S; s2[i] += A @ S2; msum[i] += A @ X
        if s % 200000 == 0:
            log("pass", s)
    np.savez(accf, **{f"s1_{i}": s1[i] for i in range(10)}, **{f"s2_{i}": s2[i] for i in range(10)},
             **{f"m_{i}": msum[i] for i in range(10)})
A = np.load(accf)
out = []
for i, a in enumerate(parts):
    nc = np.bincount(a).astype(np.float64); N = nc.sum(); eta = nc / N
    mu = (A[f"s1_{i}"] / nc[:, None]).T.astype(np.float64)                 # nQ x K
    sig = np.sqrt(np.maximum((A[f"s2_{i}"] / nc[:, None]).T - mu ** 2, 0))
    Mc = A[f"m_{i}"] / nc[:, None]
    iso = eta @ (Mc ** 2).sum(1)
    mb = mu @ eta; between = (mu ** 2) @ eta - mb ** 2
    tot = (A[f"s2_{i}"].T.astype(np.float64)).sum(1) / N - mb ** 2
    th = between / tot
    row = dict(seed=i, K=len(nc), iso=iso, size_cv=nc.std() / nc.mean())
    for k, nm in enumerate(names):
        Q, ids, sc, selfr = sets[nm]; sl = slice(off[k], off[k + 1])
        row[f"theta_{nm}"] = th[sl].mean(); row[f"theta_tr_{nm}"] = between[sl].sum() / tot[sl].sum()
        Y0 = mu[sl].copy()
        if selfr is not None:                                               # the row leaves its own cluster's mean
            c0 = a[selfr]; ar = np.arange(len(c0))
            Y0[ar, c0] = (Y0[ar, c0] * nc[c0] - 1) / (nc[c0] - 1)
        best = None
        for psi in PSIS:
            ev = evaluate(None, nc, a, None, ids, sc, Ypre=Y0 + psi * sig[sl], betas=BETAS)
            R, _ = rate(ev)
            d = dict(rows90=rows_at(ev, 0.9), rows95=rows_at(ev, 0.95), NM90=N * np.quantile(ev["U"], 0.9),
                     NM95=N * np.quantile(ev["U"], 0.95), Xi90=np.quantile(R, 0.1), Xi95=np.quantile(R, 0.05),
                     ElnU=np.log(ev["U"]).mean(), psi=psi)
            if nm.startswith("test"):
                h = len(ids) // 2
                for hh, s_ in (("h1", slice(0, h)), ("h2", slice(h, None))):
                    e2 = evaluate(None, nc, a, None, ids[s_], sc[s_], Ypre=(Y0 + psi * sig[sl])[s_], betas=BETAS[:1])
                    d[f"rows95_{hh}"] = rows_at(e2, 0.95); d[f"rows90_{hh}"] = rows_at(e2, 0.9)
            if psi == 0:
                for kk, v in d.items():
                    row[f"{nm}_mu_{kk}"] = v
            crit = d["rows95"] if nm.startswith("test") else d["NM95"]      # test: best psi on test rows (gate A's); build: on its own M
            if best is None or crit < best[0]:
                best = (crit, d)
        for kk, v in best[1].items():
            row[f"{nm}_mupsi_{kk}"] = v
        log("seed", i, nm, "mu rows95", round(row[f"{nm}_mu_rows95"]), "mupsi rows95", round(best[1]["rows95"]), "psi", best[1]["psi"])
    out.append(row)
with open(f"{W9}/{name}/seeds.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
