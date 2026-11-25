# A neighbour-graph refinement of prep's partition (the hard form of `smooth`; chapter 8, section 8.4 lists a
# neighbour-graph partition as never run).  Start from prep's cells; in each of 3 synchronous sweeps a row moves to the
# cell that holds most of its 10 approximate nearest rows (cand.py's graph) if that cell holds strictly more of them
# than its own cell plus W0 (its own vote), and if the target cell is under 1.5 times the mean size at the start of the
# sweep.  Keys: the refined cells' exact means and spreads.  IDEALISED READER; rows over prep's rows of the same seed.
#   python3 graphlp.py <name> <seeds> [W0]
import sys, json, csv
import numpy as np
import scipy.sparse as sp
from p09lib import *

name = sys.argv[1]; seeds = [int(x) for x in sys.argv[2].split(",")]; W0 = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6]
meta = json.load(open(f"{PREP}/{name}/meta.json")); kinds = list(meta["kinds"])
nbr = np.load(f"{W9}/{name}/knn10.npz")["nbr"]; N = len(nbr)
tests = {}
for kind in kinds:
    t = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    tests[kind] = (np.load(f"{PREP}/{name}/q_{kind}.npy"), t["ids"][:, :10], t["scores"][:, :10])
Qtest = np.concatenate([tests[k][0] for k in kinds]).astype(np.float32); toff = np.cumsum([0] + [len(tests[k][0]) for k in kinds])
out = []
for seed in seeds:
    base = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"].astype(np.int64); K = int(base.max()) + 1
    L = base.copy()
    for sweep in range(3):
        NL = L[nbr]; own = (NL == L[:, None]).sum(1) + W0
        best_c = np.zeros(N, np.int64); best_v = np.zeros(N)
        for j in range(10):
            v = (NL == NL[:, j:j + 1]).sum(1)
            up = v > best_v; best_v[up] = v[up]; best_c[up] = NL[up, j]
        size = np.bincount(L, minlength=K)
        move = (best_v > own) & (size[best_c] < 1.5 * N / K)
        L[move] = best_c[move]
        log(name, "seed", seed, "sweep", sweep, "moved", int(move.sum()))
    asg = {"base": base, "graphlp": L}
    acc = {t: [np.zeros((K, Qtest.shape[1])), np.zeros((K, len(Qtest)), np.float32), np.zeros((K, len(Qtest)), np.float32)] for t in asg}
    for s, X in corpus_chunks(name):
        m = len(X); ar = np.arange(m); S = X @ Qtest.T; S2 = S * S
        for t, a in asg.items():
            A = sp.csr_matrix((np.ones(m, np.float32), (a[s:s + m], ar)), shape=(K, m))
            acc[t][0] += A @ X; acc[t][1] += A @ S; acc[t][2] += A @ S2
    res = {}
    for t, a in asg.items():
        ncf = np.bincount(a, minlength=K).astype(np.float64); keep = ncf > 0
        remap = -np.ones(K, np.int64); remap[keep] = np.arange(keep.sum()); a2 = remap[a]; nc = ncf[keep]
        M = acc[t][0][keep] / nc[:, None]
        mu = (acc[t][1][keep] / nc[:, None]).T.astype(np.float64); sig = np.sqrt(np.maximum((acc[t][2][keep] / nc[:, None]).T - mu ** 2, 0))
        row = dict(dataset=name, seed=seed, cand=t, K=len(nc), iso=(nc / N) @ (M ** 2).sum(1), size_cv=nc.std() / nc.mean(),
                   nn_own=float((a[nbr[::7]] == a[::7, None]).mean()))
        for k, kind in enumerate(kinds):
            Q, ids, sc = tests[kind]; sl = slice(toff[k], toff[k + 1]); best = {}
            for psi in PSIS:
                ev = evaluate(None, nc, a2, None, ids, sc, Ypre=mu[sl] + psi * sig[sl], betas=BETAS[:1])
                for r in (0.9, 0.95, 0.99):
                    v = rows_at(ev, r)
                    if psi == 0:
                        row[f"{kind}_rows{int(r * 100)}_mu"] = v
                    best[r] = min(best.get(r, np.inf), v)
            for r in (0.9, 0.95, 0.99):
                row[f"{kind}_rows{int(r * 100)}_mupsi"] = best[r]
        res[t] = row; out.append(row)
    for kind in kinds:
        print(f"{name} seed {seed} {kind}: graphlp over base, mu 0.9/0.95/0.99: " +
              " / ".join(f"{res['graphlp'][f'{kind}_rows{r}_mu'] / res['base'][f'{kind}_rows{r}_mu']:.3f}" for r in (90, 95, 99)) +
              "; mu+psi sigma: " + " / ".join(f"{res['graphlp'][f'{kind}_rows{r}_mupsi'] / res['base'][f'{kind}_rows{r}_mupsi']:.3f}" for r in (90, 95, 99)) +
              f"; nn_own {res['base']['nn_own']:.3f} -> {res['graphlp']['nn_own']:.3f}; size cv {res['base']['size_cv']:.2f} -> {res['graphlp']['size_cv']:.2f}; "
              f"iso {res['base']['iso']:.4f} -> {res['graphlp']['iso']:.4f}; base rows mu+psi {res['base'][f'{kind}_rows90_mupsi']:.0f}", flush=True)
with open(f"{W9}/{name}/graphlp_w{W0:g}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
