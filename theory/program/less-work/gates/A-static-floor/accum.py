# One pass over the corpus: for every query (test and training sets) and every partition, each cluster's exact
# mean score mu_c = q.m_c (m_c the mean of the cluster's rows) and exact spread sigma_c(q) (sd of q.x over its rows);
# the same for the sub-cells of the seed-0 partitions (test queries only); and each centre's norm, for the build-time
# functionals. Idealised: exact sigma from all rows, not the library's rank-16 sketch.
#   python3 accum.py <name>   -> WORK/<name>/acc_pc<M>_s<seed>.npz, acc_sub_pc<M>.npz, qsets.npz
import glob, os, re, sys
import numpy as np
import scipy.sparse as sp
from common import WORK, PCS, SEEDS, log, corpus_chunks, part_path, query_sets

name = sys.argv[1]
qs = query_sets(name)
names = list(qs)
Qall = np.concatenate([qs[k][0] for k in names]).astype(np.float32)
sl = {}; o = 0
for k in names:
    sl[k] = (o, o + len(qs[k][0])); o += len(qs[k][0])
test_rows = np.concatenate([np.arange(*sl[k]) for k in names if qs[k][3] == "test"])
np.savez(f"{WORK}/{name}/qsets.npz", names=np.array(names), bounds=np.array([sl[k] for k in names]))
Qt = Qall[test_rows]

parts = [(pc, s) for pc in PCS for s in SEEDS]
for f in sorted(glob.glob(f"{WORK}/{name}/part_pc*_s*.npz")):
    pc, s = map(int, re.findall(r"pc(\d+)_s(\d+)", f)[0])
    if (pc, s) not in parts:
        parts.append((pc, s))
P = []
for pc, s in parts:
    a = np.load(part_path(name, pc, s))["assign"]
    P.append(dict(pc=pc, seed=s, assign=a, K=int(a.max()) + 1))
SUB = []
for pc in PCS:
    f = f"{WORK}/{name}/sub_pc{pc}_s0.npz"
    if os.path.exists(f):
        d = np.load(f); SUB.append(dict(pc=pc, assign=d["sub"], K=int(d["sub"].max()) + 1, parent=d["parent"]))
log(name, "queries", Qall.shape, "partitions", len(P), "sub-cell partitions", len(SUB))

nQ, n = Qall.shape
for p in P:
    p["s1"] = np.zeros((p["K"], nQ)); p["s2"] = np.zeros((p["K"], nQ)); p["m"] = np.zeros((p["K"], n))
for p in SUB:
    p["s1"] = np.zeros((p["K"], len(Qt)), np.float32); p["s2"] = np.zeros((p["K"], len(Qt)), np.float32)
xsum = np.zeros(n)
for s, Xc in corpus_chunks(name, 10000):
    m = len(Xc)
    S = Xc @ Qall.T                     # chunk x nQ
    S2 = S * S
    St = np.ascontiguousarray(S[:, test_rows]); St2 = St * St
    xsum += Xc.sum(0, dtype=np.float64)
    ar = np.arange(m)
    for p in P:
        A = sp.csr_matrix((np.ones(m, np.float32), (p["assign"][s:s + m], ar)), shape=(p["K"], m))
        p["s1"] += A @ S; p["s2"] += A @ S2; p["m"] += A @ Xc
    for p in SUB:
        A = sp.csr_matrix((np.ones(m, np.float32), (p["assign"][s:s + m], ar)), shape=(p["K"], m))
        p["s1"] += A @ St; p["s2"] += A @ St2
    if s % 200000 == 0:
        log(s)
N = len(P[0]["assign"])
for p in P:
    nc = np.bincount(p["assign"], minlength=p["K"]).astype(np.float64)
    mu = (p["s1"] / nc[:, None]).T
    var = (p["s2"] / nc[:, None]).T - mu ** 2
    mc = p["m"] / nc[:, None]
    C = np.load(part_path(name, p["pc"], p["seed"]))["C"].astype(np.float64)
    np.savez(f"{WORK}/{name}/acc_pc{p['pc']}_s{p['seed']}.npz", nc=nc, mu=mu.astype(np.float32),
             sig=np.sqrt(np.maximum(var, 0)).astype(np.float32), mnorm2=(mc ** 2).sum(1),
             mdotC=(mc * C).sum(1), xbar=xsum / N)
for p in SUB:
    nc = np.bincount(p["assign"], minlength=p["K"]).astype(np.float64)
    mu = (p["s1"] / nc[:, None]).T
    var = (p["s2"] / nc[:, None]).T - mu ** 2
    np.savez(f"{WORK}/{name}/acc_sub_pc{p['pc']}.npz", nc=nc, parent=p["parent"], mu=mu.astype(np.float32),
             sig=np.sqrt(np.maximum(var, 0)).astype(np.float32), test_rows=test_rows)
log("done")
