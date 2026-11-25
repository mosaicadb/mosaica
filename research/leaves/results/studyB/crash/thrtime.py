# thrtime.py INDEXDIR DS OUT.json: the suite's threshold queries (200-query subset, both shares) on a saved index, 3 timed
# calls each on core 11, the median per query; the median over each kind's queries per share. To compare two wheels.
import json, os, sys, time
import numpy as np
idx, ds, out = sys.argv[1:4]
P = os.path.join((os.path.expanduser("~") + "/code/liminal-leaves-env/data/prep"), ds)
os.sched_setaffinity(0, {11})
import vexact_py
ix = vexact_py.Index(idx, core=11)
Q = np.load(os.path.join(P, "queries.npy")).astype(np.float32)
T = np.load(os.path.join(P, "thresholds.npy"))
qb = np.zeros(ix.dim, np.float32)
res = {}
for j in range(T.shape[1]):
    for kind, qs in (("text", range(100)), ("image", range(1000, 1100))):
        ms = []
        for qi in qs:
            qb[:Q.shape[1]] = Q[qi]
            ts = []
            for _ in range(3):
                t0 = time.perf_counter()
                ix.threshold(qb, float(T[qi, j]))
                ts.append((time.perf_counter() - t0) * 1e3)
            ms.append(float(np.median(ts)))
        res[f"{j}-{kind}"] = float(np.median(ms))
json.dump(res, open(out, "w"))
print(res)
