# Every profiler slot of the EXACT queries: the threshold query (threshold2 through the planner, as Index.threshold) at
# about --count rows above t (t as ab_exact.py picks it: midpoint of the stored-vector scores of the prep's c-th and
# (c+1)-th entities), and exact k-NN (knn2) at --knn. Needs a build with the infra profiling bindings
# (patch_profile_bindings.py: Index.profile_threshold, Index.profile_knn). Per cell: mean and median over the queries of
# each Stats::cyc slot (us), the nesting below, and the counts. One warm-up pass, then one profiled pass; plus the
# unprofiled Python-timed median of --reps calls per query.
# Nesting of threshold2 (crates/liminal/src/v2/q.rs threshold2 -> plan2 -> run_planned):
#   QUERY (whole call, prep2 included) = CUT (plan2's cluster cut) + group setup up front (setup_groups: BASIS, GPOST,
#   ROT) + CLUSTER (every cluster's work: CLSETUP, RUNCL [= INIT LVSETUP TABLES REPACK DECODE BOUNDS COMPACT ROTLATE +
#   its own rest], FULL (decide_full: stored-vector scoring of undecided rows), + the cluster loop's own rest) + MERGE
#   + what no slot claims (prep2, plan2 beyond the cut, ...).
# usage: VENV/bin/python -I profile_exact.py DATASET --index DIR [--count 1000] [--knn 10] [--nq 100] [--reps 3]
#        [--core 3] [--npz OUT]      (run under the timing lock, taskset -c 3)
import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/user/ann-work/wt/base/bench/suite")
from ab_exact import thresholds  # noqa: E402
from common import Prep, prep_dir  # noqa: E402

import vexact_py  # noqa: E402

P = dict(ANCHOR=0, CUT=1, BASIS=2, ROT=3, CLSETUP=4, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, FULL=9, INIT=10, PLAN=11,
         SPREAD=12, RUNCL=13, CLUSTER=14, QUERY=15, MERGE=16, COMPACT=17, LVSETUP=18, GPOST=19, ROTLATE=24, ORDER=25,
         CHOICE=30)
C = dict(C_TABLES=20, C_UNITS=21, C_TSURV=22, C_TSMALL=23)
INRUN = ["INIT", "LVSETUP", "TABLES", "REPACK", "DECODE", "BOUNDS", "COMPACT", "ROTLATE"]
ROWS = ["CUT", "PLAN", "ANCHOR", "BASIS", "GPOST", "ROT", "ROTLATE", "CLSETUP", "INIT", "LVSETUP", "TABLES", "REPACK",
        "DECODE", "BOUNDS", "COMPACT", "FULL", "MERGE"]


def report(name, R, un):
    q = R[:, P["QUERY"]]
    sh = lambda x: 100 * x.mean() / q.mean()
    print(f"\n== {name}: QUERY mean {q.mean():.1f} us, median {np.median(q):.1f}; unprofiled mean {un.mean():.1f} median "
          f"{np.median(un):.1f}")
    print(f"   {'slot':<10} {'mean us':>9} {'median':>9} {'% QUERY':>8}")
    for n in ROWS:
        x = R[:, P[n]]
        if not x.any():
            continue
        print(f"   {n:<10} {x.mean():9.1f} {np.median(x):9.1f} {sh(x):7.1f}%")
    rc, cl = R[:, P["RUNCL"]], R[:, P["CLUSTER"]]
    inrun = sum(R[:, P[n]] for n in INRUN)
    clo = cl - R[:, P["CLSETUP"]] - rc - R[:, P["FULL"]]
    top = q - (R[:, P["CUT"]] + R[:, P["PLAN"]] + R[:, P["ANCHOR"]] + R[:, P["BASIS"]] + R[:, P["GPOST"]] + R[:, P["ROT"]]
               + cl + R[:, P["MERGE"]])
    print(f"   {'RUNCL':<10} {rc.mean():9.1f} {np.median(rc):9.1f} {sh(rc):7.1f}%   of which in no slot: {(rc - inrun).mean():.1f}")
    print(f"   {'CLUSTER':<10} {cl.mean():9.1f} {np.median(cl):9.1f} {sh(cl):7.1f}%   of which outside CLSETUP/RUNCL/FULL: "
          f"{clo.mean():.1f} ({sh(clo):.1f}%)")
    print(f"   {'top rest':<10} {top.mean():9.1f} {np.median(top):9.1f} {sh(top):7.1f}%   (QUERY - CUT - groups - CLUSTER - MERGE)")
    for n, i in C.items():
        print(f"   {n:<10} {R[:, i].mean():9.1f} {np.median(R[:, i]):9.1f}")
    grp = R[:, P["BASIS"]] + R[:, P["GPOST"]] + R[:, P["ROT"]] + R[:, P["ROTLATE"]]
    cs = sum(R[:, P[n]] for n in ("CLSETUP", "INIT", "LVSETUP", "TABLES"))
    lv = sum(R[:, P[n]] for n in ("DECODE", "BOUNDS", "REPACK", "COMPACT"))
    print(f"   shares: group setup (BASIS+GPOST+ROT+ROTLATE) {sh(grp):.1f}%, cluster setup (CLSETUP+INIT+LVSETUP+TABLES) "
          f"{sh(cs):.1f}%, level reads (DECODE+BOUNDS+REPACK+COMPACT) {sh(lv):.1f}%, FULL {sh(R[:, P['FULL']]):.1f}%, "
          f"cut {sh(R[:, P['CUT']]):.1f}%, merge {sh(R[:, P['MERGE']]):.1f}%, in no slot "
          f"{sh(top + clo + rc - inrun):.1f}%")
    sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--index", required=True)
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("--knn", type=int, default=10)
    ap.add_argument("--nq", type=int, default=0)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--npz", default="")
    a = ap.parse_args()
    data = os.environ.get("SUITE_DATA", "/home/user/suite-data")
    prep = Prep(prep_dir(data, a.dataset))
    os.sched_setaffinity(0, {a.core})
    Q = prep.queries()
    if a.nq:
        Q = Q[: a.nq]
    T = thresholds(data, a.dataset, prep, Q, [a.count], "none")[:, 0]
    ix = vexact_py.Index(a.index, core=a.core)
    print(f"{a.dataset}: index {a.index}; vexact_py {vexact_py.__file__}; {len(Q)} queries; plan {ix.plan.strip().replace(chr(10), " ")}")
    qb = np.zeros(ix.dim, np.float32)
    cells = [(f"threshold at ~{a.count} rows", lambda: ix.profile_threshold(qb, float(T[qi])),
              lambda: ix.threshold(qb, float(T[qi])))]
    if a.knn:
        cells.append((f"exact k-NN k={a.knn}", lambda: ix.profile_knn(qb, a.knn), lambda: ix.knn(qb, a.knn)))
    out = {}
    for name, prof, call in cells:
        R = np.zeros((len(Q), 32))
        un = np.zeros(len(Q))
        for rep in range(2):
            for qi, q in enumerate(Q):
                qb[:] = 0
                qb[: len(q)] = q
                cyc, hz = prof()
                if rep:
                    us = np.array(cyc, np.float64) / hz * 1e6
                    for i in C.values():
                        us[i] = cyc[i]
                    R[qi] = us
                    ts = []
                    for _ in range(a.reps):
                        t0 = time.perf_counter()
                        call()
                        ts.append(time.perf_counter() - t0)
                    un[qi] = np.median(ts) * 1e6
        report(f"{a.dataset} {name}", R, un)
        out[name] = (R, un)
    if a.npz:
        np.savez_compressed(a.npz, **{f"raw_{i}": v[0] for i, v in enumerate(out.values())},
                            **{f"unprof_{i}": v[1] for i, v in enumerate(out.values())}, names=np.array(list(out)))


if __name__ == "__main__":
    main()
