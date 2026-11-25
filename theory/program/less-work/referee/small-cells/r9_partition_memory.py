# Referee check R9: does the leave-out correction leave memory in the PARTITION? The gate's leave-out keys take the
# query's answers out of each cell's mean, but the free nested cells were fitted (k-means inside each parent, all
# rows) with those answers among the rows; a shared codebook is fitted on a sample of the corpus and no single row
# moves it. Here the nested cells are refitted twice from one initialisation per parent: (in) on all the parent's
# rows, as the gate; (out) on the parent's rows less every test query's ten answers, the held-out rows then assigned
# to their nearest sub-centre. Keys in both arms: the cell's mean score without the query's own answers (the gate's
# leave-out mean). The difference in rows is the partition's memory of the answers.
# IDEALISED READER, as the gate's.   python3 r9_partition_memory.py <name> <kind>
import sys, json
import numpy as np
from rcommon import *

name, kind = sys.argv[1], sys.argv[2]; seed = 0
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N, n = mm.shape
Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32); nq = len(Q)
tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz"); T = tr["ids"][:, :K_ANS]; SC = tr["scores"][:, :K_ANS].astype(np.float64)
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]; K1 = int(a1.max()) + 1
held_all = np.zeros(N, bool); held_all[np.unique(T)] = True
order = np.argsort(a1, kind="stable"); bounds = np.searchsorted(a1[order], np.arange(K1 + 1))
SIZES_ = (31, 125)
ARMS = ("in", "out")


def km(X, fit, C, rng, iters=12):
    """the gate's spherical k-means from a given initialisation, fitted on the rows X[fit]"""
    S = X[fit]; K = len(C)
    for _ in range(iters):
        a = (S @ C.T).argmax(1)
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


res = {(m, arm): dict(sub=np.empty(N, np.int64), msum=[], cnt=[], nxt=0) for m in SIZES_ for arm in ARMS}
rng = np.random.default_rng(777)
for c in range(K1):
    idx = np.sort(order[bounds[c]:bounds[c + 1]])
    X = np.asarray(mm[idx]); held = held_all[idx]; free = np.flatnonzero(~held)
    for m in SIZES_:
        s = int(max(1, round(len(idx) / m)))
        init = X[free[rng.choice(len(free), s, replace=False)]].copy()
        for arm in ARMS:
            fit = np.arange(len(idx)) if arm == "in" else free
            C = km(X, fit, init.copy(), np.random.default_rng(1000 + c)) if s > 1 else init
            a = (X @ C.T).argmax(1)
            keep = np.unique(a); remap = -np.ones(s, np.int64); remap[keep] = np.arange(len(keep)); a = remap[a]
            r = res[(m, arm)]
            r["sub"][idx] = r["nxt"] + a
            M = np.zeros((len(keep), n), np.float64); np.add.at(M, a, X.astype(np.float64))
            r["msum"].append(M); r["cnt"].append(np.bincount(a, minlength=len(keep))); r["nxt"] += len(keep)
    if c % 100 == 0:
        log(name, "parent", c, "of", K1)
out = {}
print(f"\n## {name} {kind}: nested cells refitted with and without the test queries' answers ({int(held_all.sum()):,} rows held out of {N:,})")
print("| rows a cell | arm | cells | rows 0.9, leave-out mean | rows 0.95 | rows 0.9, exact mean | clairvoyant rows 0.9 | rows in an answer's cell | answer-holding cells a query |")
print("|---|---|---|---|---|---|---|---|---|")
for m in SIZES_:
    for arm in ARMS:
        r = res[(m, arm)]
        nc = np.concatenate(r["cnt"]).astype(np.float64); Mc = (np.concatenate(r["msum"]) / nc[:, None]).astype(np.float32)
        mu = Q @ Mc.T
        Nc = neighbour_counts(r["sub"], T, len(nc))
        lo = leaveout_mu(mu, nc, r["sub"], T, SC)
        o = dict(cells=len(nc), rows_lo_09=rows_at(lo, nc, Nc, 0.9)[0], rows_lo_095=rows_at(lo, nc, Nc, 0.95)[0],
                 rows_exact_09=rows_at(mu, nc, Nc, 0.9)[0], clair=rows_at(clair_key(Nc, nc, mu), nc, Nc, 0.9)[0],
                 ans_cell=float(nc[r["sub"][T]].mean()), ans_cells=float((Nc > 0).sum(1).mean()))
        out[f"{m}_{arm}"] = o
        print(f"| {m} | fitted {'with' if arm == 'in' else 'without'} the answers | {o['cells']:,} | {o['rows_lo_09']:,.0f} | {o['rows_lo_095']:,.0f} |"
              f" {o['rows_exact_09']:,.0f} | {o['clair']:,.0f} | {o['ans_cell']:.0f} | {o['ans_cells']:.2f} |")
    print(f"| {m} | without / with | | {out[f'{m}_out']['rows_lo_09'] / out[f'{m}_in']['rows_lo_09']:.3f} | {out[f'{m}_out']['rows_lo_095'] / out[f'{m}_in']['rows_lo_095']:.3f} |"
          f" {out[f'{m}_out']['rows_exact_09'] / out[f'{m}_in']['rows_exact_09']:.3f} | {out[f'{m}_out']['clair'] / out[f'{m}_in']['clair']:.3f} | | |")
json.dump(out, open(f"{OUT}/r9_{name}_{kind}.json", "w"), indent=1)
