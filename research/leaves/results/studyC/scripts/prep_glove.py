# prep_glove.py: study C's GloVe-100 sizes in the leaves-val layout. The population is ANN-Benchmarks' glove-100-angular
# train set (1,183,514 rows), normalised in f32 (a zero row stays zero) and stored as f16 (data/prep/gv-1.18m/
# corpus16.npy). Sizes 0.1M and 0.3M are the first rows of one seeded permutation, sorted, so they nest (rows.npy).
# Queries: the first 1,000 of the test set, unit f64; no learn sample (GloVe's queries are in distribution, fit
# without --query-sample). Truth per size in f64 over the stored f16 vectors: order.npy (top 100, ids local to the
# size), knn_thr.npy (k 10 and 100) and thresholds.npy (shares 1e-4 and 1e-2), each the midpoint between the k-th and
# (k+1)-th similarity. Every query is timed for exact and threshold queries as well (no exact_queries subset).
import json, os, sys
import numpy as np

SRC = (os.path.expanduser("~") + "/code/vexact-data/glove-100-angular")
OUT = (os.path.expanduser("~") + "/code/liminal-leaves-env/data/prep")
SEED = 20261125
NQ = 1000
K, SHARES = [10, 100], [1e-4, 1e-2]

X = np.load(f"{SRC}/train.npy").astype(np.float32)
N, d = X.shape
nr = np.linalg.norm(X, axis=1, keepdims=True)
X16 = np.where(nr > 0, X / np.where(nr > 0, nr, 1), 0).astype(np.float16)
del X
Q = np.load(f"{SRC}/test.npy")[:NQ].astype(np.float64)
Q /= np.linalg.norm(Q, axis=1, keepdims=True)
perm = np.random.RandomState(SEED).permutation(N)
sizes = {"gv-0.1m": np.sort(perm[:100_000]), "gv-0.3m": np.sort(perm[:300_000]), "gv-1.18m": np.arange(N)}
os.makedirs(f"{OUT}/gv-1.18m", exist_ok=True)
np.save(f"{OUT}/gv-1.18m/corpus16.npy", X16)
X64 = X16.astype(np.float64)
res = {s: dict(order=np.zeros((NQ, 100), np.int32), knn=np.zeros((NQ, 2)), thr=np.zeros((NQ, 2))) for s in sizes}
for q0 in range(0, NQ, 50):
    S = Q[q0:q0 + 50] @ X64.T
    for s, rows in sizes.items():
        Ss = S[:, rows]
        n = len(rows)
        ks = sorted({k for k in K} | {round(sh * n) for sh in SHARES} | {100})
        idx = [x for k in ks for x in (k - 1, k)]
        for i in range(len(Ss)):
            v = -Ss[i]
            p = np.partition(v, sorted(set(idx)))
            mid = lambda k: (-p[k - 1] - p[k]) / 2  # noqa: E731
            res[s]["knn"][q0 + i] = [mid(k) for k in K]
            res[s]["thr"][q0 + i] = [mid(round(sh * n)) for sh in SHARES]
            top = np.argpartition(v, 100)[:100]
            res[s]["order"][q0 + i] = top[np.argsort(v[top], kind="stable")]
    print(f"queries to {q0 + 50}", flush=True)
for s, rows in sizes.items():
    o = f"{OUT}/{s}"
    os.makedirs(o, exist_ok=True)
    if s != "gv-1.18m":
        np.save(f"{o}/rows.npy", rows.astype(np.int64))
    np.save(f"{o}/queries.npy", Q)
    np.save(f"{o}/query_ids.npy", np.arange(NQ, dtype=np.int64))
    np.save(f"{o}/order.npy", res[s]["order"])
    np.save(f"{o}/knn_thr.npy", res[s]["knn"])
    np.save(f"{o}/thresholds.npy", res[s]["thr"])
    meta = dict(name=s, N=int(len(rows)), d=int(d), nq=NQ, query_kinds=["glove"] * NQ, k=K, shares=SHARES, filters={},
                source="glove-100-angular", ood=False, scale=True, truth_queries=list(range(NQ)), order_depth=100,
                population=None if s == "gv-1.18m" else "gv-1.18m",
                truth="f64 over the stored f16 vectors (prep_glove.py)")
    json.dump(meta, open(f"{o}/meta.json", "w"))
    print(s, len(rows), flush=True)
