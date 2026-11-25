# Every profiler slot of the approximate k-NN (knn_approx through profile_approx), per (filter, psi): means and medians
# over the queries of each slot's microseconds and of the counts, the per-query sum of the exclusive slots against
# QUERY (what no slot claims), and the derived per-unit costs. A copy of
# research/visit-order/scripts/profile_phases.py --adaptive that prints every slot of crates/liminal/src/v2/q.rs.
#
# Slots (Stats::cyc, crates/liminal/src/v2/q.rs); "excl" = counted once, outside any other slot (the sum vs QUERY):
#   PLAN     excl  the centre scores (Approx::centre_scores)
#   ORDER    excl* the order: keys, stream heap, window refill, stop test. *It also holds the deferred direct batch's
#                  scoring when `rd.kth()` at the top of each loop flushes it, which FULL counts as well: ORDER and
#                  FULL overlap by that flush (so excl sum can exceed QUERY).
#   SPREAD   excl  the clusters' sigmas (subtracted from ORDER)
#   CHOICE   excl  the path choice: pricing, cut_rows (sorted range at the k-th best), the anchor search
#   BASIS    excl  group setup: the query's exact int8 dual-basis product (group_q2r)
#   GPOST    excl  group setup: weights, norms, per-level/per-block query vectors
#   ROT      excl  rotations done at setup_groups (not used by knn_approx: 0)
#   ROTLATE  excl  rotations done when a randomised level first reads them (get_rot, inside run_cluster)
#   CLSETUP  excl  open_cluster + the W2 level width (KnnReader::width)
#   INIT, LVSETUP, TABLES, REPACK, DECODE, BOUNDS, COMPACT  excl  run_cluster's phases
#   FULL     excl* stored-vector (f16) scoring: direct batches (flush) and the index path's survivors / pending rows
#   ANCHOR, CUT, MERGE, CLUSTER: the exact planner's (run_planned) / run2's; 0 here
#   RUNCL    total all of run_cluster (contains INIT..COMPACT and ROTLATE): RUNCL - those = run_cluster's unlabelled
#   QUERY    total the whole call (Adaptive::knn), set by the bindings around it
#   counts: C_TABLES (cluster-level tables built), C_UNITS, C_TSURV (survivors entering levels with tables),
#           C_TSMALL (tables for <= 8 survivors), C_SPREADS (directions projected), C_DIRECT, C_INDEX, C_GROUPS,
#           C_VISITED
# Unlabelled by any slot: prep2 (query f16/f32/f64 copies, Prep2::unit), the visit()'s first-fill scoring before k are
# held on the index path, sorted_range2/cut_params2 and the candidate lists in visit(), group_q2r outside BASIS/GPOST,
# heap/allocations, finish()'s sort, and the bindings' own work.
#
# Also times each query unprofiled (Python perf_counter around knn_approx, median of --reps) to show the profiler's
# own overhead. Raw per-query slot arrays go to --npz.
# usage: SUITE_DATA=... python -I profile_all.py DATASET [--index DIR] [--psi 3,4,5,6] [--nq N]
#        [--filters none,random-1,random-25,region-1,region-25] [--core 3] [--k 10] [--reps 3] [--npz OUT.npz]
import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, "/home/user/ann-work/wt/base/bench/suite")
from common import Prep, prep_dir, work_dir  # noqa: E402

import vexact_py  # noqa: E402

P = dict(ANCHOR=0, CUT=1, BASIS=2, ROT=3, CLSETUP=4, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, FULL=9, INIT=10, PLAN=11,
         SPREAD=12, RUNCL=13, CLUSTER=14, QUERY=15, MERGE=16, COMPACT=17, LVSETUP=18, GPOST=19, ROTLATE=24, ORDER=25,
         CHOICE=30)
C = dict(C_TABLES=20, C_UNITS=21, C_TSURV=22, C_TSMALL=23, C_SPREADS=26, C_DIRECT=27, C_INDEX=28, C_GROUPS=29,
         C_VISITED=31)
# display order: the query's phases, then the group setup, the index path's cluster work, the stored vectors
ROWS = ["PLAN", "SPREAD", "ORDER", "CHOICE", "BASIS", "GPOST", "ROT", "ROTLATE", "CLSETUP", "INIT", "LVSETUP", "TABLES",
        "REPACK", "DECODE", "BOUNDS", "COMPACT", "FULL", "ANCHOR", "CUT", "MERGE"]
EXCL = ROWS  # every row above is exclusive (bar the ORDER/FULL overlap noted)
INRUN = ["INIT", "LVSETUP", "TABLES", "REPACK", "DECODE", "BOUNDS", "COMPACT", "ROTLATE"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--index", default="")
    ap.add_argument("--psi", default="3,4,5,6")
    ap.add_argument("--filters", default="none,random-1,random-25,region-1,region-25")
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--reps", type=int, default=3, help="unprofiled timings per query (median)")
    ap.add_argument("--npz", default="")
    ap.add_argument("--nq", type=int, default=0, help="the first this many queries (0: all)")
    a = ap.parse_args()
    data = os.environ.get("SUITE_DATA", "/home/user/suite-data")
    prep = Prep(prep_dir(data, a.dataset))
    os.sched_setaffinity(0, {a.core})
    path = a.index or os.path.join(work_dir(data, a.dataset, "vexact"), "index")
    t = time.time()
    ix = vexact_py.Index(path, core=a.core)
    Q = prep.queries()
    if a.nq:
        Q = Q[: a.nq]
    qb = np.zeros(ix.dim, np.float32)
    psis = [float(x) for x in a.psi.split(",")]
    filters = a.filters.split(",")
    print(f"{a.dataset}: {ix.clusters} clusters, {prep.N} rows, dim {ix.dim}, k {a.k}, {len(Q)} queries; index {path} "
          f"(opened in {time.time() - t:.1f} s); vexact_py {vexact_py.__file__}")
    mc = ix.measured_costs
    print("measured constants (us): " + ", ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in mc.items()))
    raw = np.zeros((len(filters), len(psis), len(Q), 32), np.float64)
    unprof = np.zeros((len(filters), len(psis), len(Q)))
    hzs = []
    for fi, f in enumerate(filters):
        vis = prep.vis(f)
        ix.set_visible(None if vis is None else vis.astype(np.int64))
        for pi, v in enumerate(psis):
            for rep in range(2):
                for qi, q in enumerate(Q):
                    qb[:] = 0
                    qb[: len(q)] = q
                    cyc, hz = ix.profile_approx(qb, a.k, v)
                    if rep:
                        hzs.append(hz)
                        cyc = np.array(cyc, np.float64)
                        us = cyc / hz * 1e6
                        for name, i in C.items():
                            us[i] = cyc[i]  # counts stay counts
                        raw[fi, pi, qi] = us
                        ts = []
                        for _ in range(a.reps):
                            t0 = time.perf_counter()
                            ix.knn_approx(qb, a.k, v)
                            ts.append(time.perf_counter() - t0)
                        unprof[fi, pi, qi] = np.median(ts) * 1e6
            R = raw[fi, pi]
            q = R[:, P["QUERY"]]
            excl = sum(R[:, P[n]] for n in EXCL)
            inrun = sum(R[:, P[n]] for n in INRUN)
            ng = R[:, C["C_GROUPS"]]
            ni = R[:, C["C_INDEX"]]
            print()
            print(f"== {a.dataset} {f} psi={v:g}: QUERY mean {q.mean():.1f} us, median {np.median(q):.1f} us; "
                  f"unprofiled (python-timed, median of {a.reps}) mean {unprof[fi, pi].mean():.1f} median "
                  f"{np.median(unprof[fi, pi]):.1f} us")
            print(f"   {'slot':<10} {'mean us':>9} {'median':>9} {'% QUERY':>8}   (mean over {len(Q)} queries)")
            for n in ROWS:
                x = R[:, P[n]]
                if n in ("ANCHOR", "CUT", "MERGE", "ROT") and not x.any():
                    continue
                print(f"   {n:<10} {x.mean():9.1f} {np.median(x):9.1f} {100 * x.mean() / q.mean():7.1f}%")
            print(f"   {'sum excl':<10} {excl.mean():9.1f} {np.median(excl):9.1f} {100 * excl.mean() / q.mean():7.1f}%")
            un = q - excl
            print(f"   {'QUERY-sum':<10} {un.mean():9.1f} {np.median(un):9.1f} {100 * un.mean() / q.mean():7.1f}%   "
                  "(unattributed; negative = ORDER/FULL overlap exceeds it)")
            print(f"   {'QUERY':<10} {q.mean():9.1f} {np.median(q):9.1f}")
            rc = R[:, P["RUNCL"]]
            print(f"   {'RUNCL':<10} {rc.mean():9.1f} {np.median(rc):9.1f} {100 * rc.mean() / q.mean():7.1f}%   "
                  f"of which unlabelled inside run_cluster: {(rc - inrun).mean():.1f} us")
            for n in ["C_VISITED", "C_DIRECT", "C_INDEX", "C_GROUPS", "C_SPREADS", "C_TABLES", "C_UNITS", "C_TSURV", "C_TSMALL"]:
                x = R[:, C[n]]
                print(f"   {n:<10} {x.mean():9.2f} {np.median(x):9.1f}")
            grp = R[:, P["BASIS"]] + R[:, P["GPOST"]] + R[:, P["ROT"]] + R[:, P["ROTLATE"]]
            cl = R[:, P["CLSETUP"]] + R[:, P["INIT"]] + R[:, P["LVSETUP"]] + R[:, P["TABLES"]]
            sg = ng.sum()
            si = ni.sum()
            print(f"   derived: groups (BASIS+GPOST+ROT+ROTLATE) {grp.mean():.1f} us = {100 * grp.mean() / q.mean():.1f}% "
                  f"of QUERY; per group set up {grp.sum() / max(sg, 1):.1f} us (BASIS {R[:, P['BASIS']].sum() / max(sg, 1):.1f}, "
                  f"GPOST {R[:, P['GPOST']].sum() / max(sg, 1):.1f}, ROTLATE {R[:, P['ROTLATE']].sum() / max(sg, 1):.1f})")
            print(f"   derived: index-path cluster setup (CLSETUP+INIT+LVSETUP+TABLES) {cl.mean():.1f} us = "
                  f"{100 * cl.mean() / q.mean():.1f}%; per index cluster {cl.sum() / max(si, 1):.1f} us (CLSETUP "
                  f"{R[:, P['CLSETUP']].sum() / max(si, 1):.1f}, INIT {R[:, P['INIT']].sum() / max(si, 1):.1f}, TABLES "
                  f"{R[:, P['TABLES']].sum() / max(si, 1):.1f}, LVSETUP {R[:, P['LVSETUP']].sum() / max(si, 1):.1f}); "
                  f"DECODE+BOUNDS+REPACK+COMPACT per index cluster "
                  f"{sum(R[:, P[n]].sum() for n in ('DECODE', 'BOUNDS', 'REPACK', 'COMPACT')) / max(si, 1):.1f} us")
            sys.stdout.flush()
    print()
    print(f"tsc {np.median(hzs) / 1e9:.3f} GHz")
    if a.npz:
        names = list(P) + list(C)
        np.savez_compressed(a.npz, raw=raw, unprof=unprof, filters=np.array(filters), psi=np.array(psis),
                            slot_names=np.array(names), slot_index=np.array([P.get(n, C.get(n)) for n in names]),
                            hz=np.array(hzs), note=np.array("raw[filter, psi, query, slot]: us for phases, counts for C_*"))


main()
