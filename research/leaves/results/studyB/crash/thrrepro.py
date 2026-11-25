# thrrepro.py INDEXDIR DS: open a saved index (as a later process does) and run the suite's threshold queries on the
# 200-query subset, printing each query before it runs, to find whether the segfault seen in-process reproduces.
import faulthandler, os, sys
import numpy as np
faulthandler.enable()
idx, ds = sys.argv[1:3]
E = (os.path.expanduser("~") + "/code/liminal-leaves-env")
P = os.path.join(E, "data/prep", ds)
C = int(os.environ.get("CORE", "11")); os.sched_setaffinity(0, {C})
import vexact_py
ix = vexact_py.Index(idx, core=C)
Q = np.load(os.path.join(P, "queries.npy")).astype(np.float32)
T = np.load(os.path.join(P, "thresholds.npy"))
qb = np.zeros(ix.dim, np.float32)
qs = [int(x) for x in os.environ["QS"].split(",")] if os.environ.get("QS") else list(range(100)) + list(range(1000, 1100))
for j in range(T.shape[1]):
    for qi in qs:
        qb[:Q.shape[1]] = Q[qi]
        print(j, qi, flush=True)
        r = ix.threshold(qb, float(T[qi, j]))
print("all done", flush=True)
