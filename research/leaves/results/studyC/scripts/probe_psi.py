import sys, time, numpy as np, os
fit, ds = sys.argv[1:3]
import vexact_py
ix = vexact_py.Index(fit, core=11)
P = f"{os.path.expanduser('~')}/code/liminal-leaves-env/data/prep/{ds}"
Q = np.load(f"{P}/queries.npy").astype(np.float32); o = np.load(f"{P}/order.npy")
qb = np.zeros(ix.dim, np.float32)
for psi in (3, 4, 5, 6, 8, 10, 12, 16, 20, 24):
    rec, ms = [], []
    for qi in range(200):
        qb[:Q.shape[1]] = Q[qi]
        t = time.perf_counter(); got = ix.knn_approx(qb, 10, psi); ms.append((time.perf_counter() - t) * 1e3)
        rec.append(len(set(got.tolist()) & set(o[qi, :10].tolist())) / 10)
    print(psi, round(np.mean(rec), 4), round(np.median(ms), 3), flush=True)
