# studyA.py FITDIR DS OUT.csv OUT.json [--retime]: one open of the index saved in FITDIR (built there before), on core
# 11: with --retime its cached cost constants are deleted first, so the open times them again; without, the file in
# place is used. Then every query of the prep (1,000 text, 1,000 image) at each psi of the phase-4a grid: 3 timed
# knn_approx calls (median and min ms), the recall@10 of the last against the prep's order.npy, and explain_approx's
# counts (units read, rows touched, rows past the deterministic levels, stored vectors read). OUT.json gets the
# constants the open used and the open's own time.
import json, os, sys, time
import numpy as np

fit, ds, out_csv, out_json = sys.argv[1:5]
retime = "--retime" in sys.argv
E = (os.path.expanduser("~") + "/code/liminal-leaves-env")
P = os.path.join(E, "data/prep", ds)
cache = os.path.join(fit, "compute-constants.txt")
if retime and os.path.exists(cache):
    os.remove(cache)
os.sched_setaffinity(0, {11})
import vexact_py  # noqa: E402

t0 = time.time()
ix = vexact_py.Index(fit, core=11)
open_s = time.time() - t0
Q = np.load(os.path.join(P, "queries.npy")).astype(np.float32)
order = np.load(os.path.join(P, "order.npy"))
qb = np.zeros(ix.dim, np.float32)
GRID = [3, 4, 4.5, 5, 5.5, 6, 7, 8]
rows = []
for psi in GRID:
    for qi in range(len(Q)):
        qb[:Q.shape[1]] = Q[qi]
        ts = []
        for _ in range(3):
            t = time.perf_counter()
            got = ix.knn_approx(qb, 10, psi)
            ts.append((time.perf_counter() - t) * 1e3)
        rec = len(set(got.tolist()) & set(order[qi, :10].tolist())) / 10
        d = ix.explain_approx(qb, 10, psi)
        rows.append((psi, qi, float(np.median(ts)), min(ts), rec, d["visited"], d["touched"], d.get("past_det", 0), d["full_reads"]))
with open(out_csv, "w") as f:
    f.write("psi,query,median_ms,min_ms,recall,visited,touched,past_det,full_reads\n")
    for r in rows:
        f.write(",".join(str(x) for x in r) + "\n")
json.dump(dict(open_s=open_s, retime=retime, constants=ix.measured_costs, finished=time.strftime("%H:%M:%S")), open(out_json, "w"), indent=1, default=str)
print(f"{out_csv}: open {open_s:.1f} s")
