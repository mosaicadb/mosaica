# Where an approximate k-NN query's time goes on one scale-size index (experiment B of "How query time grows with N"):
# for each psi and each query kind (text 0-99, image 100-199), per query: what it read (explain_approx: clusters
# visited, read directly and on the index path, clusters given a spread, groups set up, rows touched, rows past the
# deterministic levels, stored vectors read) and the cycles of every profiler slot (profile_approx, second of two
# passes), with the query timed unprofiled (knn_approx, median of --reps). Writes one CSV row per (psi, query) and
# prints the means per (psi, kind). The library is the suite's (vexact_py as installed); nothing is changed in it.
# usage: SUITE_DATA=... python -I bench/profile_size.py DATASET INDEX_DIR OUT.csv [--psi 1.5,4.5,5] [--core 11]
#        [--reps 5] [--label default]
import argparse
import csv
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Prep, prep_dir  # noqa: E402

import vexact_py  # noqa: E402

# Stats::cyc slots (crates/liminal/src/v2/q.rs at liminal ce07b42): phases in cycles, then counts
P = dict(ANCHOR=0, CUT=1, BASIS=2, ROT=3, CLSETUP=4, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, FULL=9, INIT=10, PLAN=11,
         SPREAD=12, RUNCL=13, CLUSTER=14, QUERY=15, MERGE=16, COMPACT=17, LVSETUP=18, GPOST=19, ROTLATE=24, ORDER=25,
         CHOICE=30)
C = dict(C_TABLES=20, C_UNITS=21, C_TSURV=22, C_TSMALL=23, C_SPREADS=26, C_DIRECT=27, C_INDEX=28, C_GROUPS=29,
         C_VISITED=31)
INFO = ["path", "visited", "direct", "index", "groups", "spreads", "touched", "past_det", "full_reads", "clusters_open"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("index")
    ap.add_argument("out")
    ap.add_argument("--psi", default="1.5,3,4,4.5,5,5.5,6,7")
    ap.add_argument("--core", type=int, default=11)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--label", default="default")
    a = ap.parse_args()
    prep = Prep(prep_dir(os.environ["SUITE_DATA"], a.dataset))
    os.sched_setaffinity(0, {a.core})
    t = time.time()
    ix = vexact_py.Index(a.index, core=a.core)
    kinds = prep.meta["query_kinds"]
    Q = prep.queries()
    qb = np.zeros(ix.dim, np.float32)
    print(f"{a.dataset} ({a.label}): {ix.clusters} clusters, {prep.N} rows; opened in {time.time() - t:.1f} s; "
          f"vexact_py {vexact_py.__file__}", flush=True)
    cols = ["dataset", "label", "N", "clusters", "psi", "query", "kind", "unprof_us"] + INFO + list(P) + list(C) + ["hz"]
    rows = []
    for psi in [float(x) for x in a.psi.split(",")]:
        for qi, q in enumerate(Q):
            qb[:] = 0
            qb[:len(q)] = q
            for _ in range(2):
                cyc, hz = ix.profile_approx(qb, a.k, psi)
            info = ix.explain_approx(qb, a.k, psi)
            ts = []
            for _ in range(a.reps):
                t0 = time.perf_counter()
                ix.knn_approx(qb, a.k, psi)
                ts.append(time.perf_counter() - t0)
            r = dict(dataset=a.dataset, label=a.label, N=prep.N, clusters=ix.clusters, psi=psi, query=qi,
                     kind=kinds[qi], unprof_us=round(np.median(ts) * 1e6, 2), hz=round(hz))
            r.update({k: info[k] for k in INFO})
            r.update({n: round(cyc[i] / hz * 1e6, 3) for n, i in P.items()})
            r.update({n: cyc[i] for n, i in C.items()})
            rows.append(r)
        for kind in ("text", "image"):
            R = [r for r in rows if r["psi"] == psi and r["kind"] == kind]
            m = lambda k: np.mean([r[k] for r in R])  # noqa: E731
            print(f"psi {psi:g} {kind}: unprof {np.median([r['unprof_us'] for r in R]):.0f} us (median), QUERY "
                  f"{m('QUERY'):.0f} us; visited {m('visited'):.1f} (direct {m('direct'):.1f}, index {m('index'):.1f}),"
                  f" groups {m('groups'):.1f}, touched {m('touched'):.0f}, past_det {m('past_det'):.0f}, "
                  f"full {m('full_reads'):.0f}", flush=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    print(a.out)


main()
