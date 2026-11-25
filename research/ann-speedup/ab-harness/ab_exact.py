# Exact-query mode of the A/B harness: paired, interleaved timing of two builds' EXACT queries -- the threshold query
# (Index.threshold(q, t, verify=False): threshold2 through the planner) at several selectivities, and exact k-NN
# (Index.knn(q, k)) -- with every answer compared between the arms. Same protocol as ab.py: both builds' vexact_py
# loaded in one process (private .so copies) pinned to the timing core, each arm on its own index copy
# (ab_prepare.py), the (arm, query type) cells of each query run in an order shuffled per query and repetition
# (seeded), 1 untimed pass (answers kept and compared) then --reps timed passes, a query's time the median of its reps;
# the timing lock is taken for the opens and per block of --block queries.
#
# Thresholds: per query and target count c (--counts, default 10,100,1000,10000 rows above t), t is the midpoint of the
# scores of the prep's c-th and (c+1)-th entities (order.npy: entity ids by f64 similarity to the f32 corpus), each
# scored here as the f64 product of the f64 query with the entity's STORED vector (the fit's Xs.npy, f16, which the
# index scores; row of an entity via perm.npy). So about c entities score at least t; the answer size is reported.
# Threads: the index's pool has ONE thread, pinned to the core (Index(core=...)); threshold2's rayon par_iter
# (setup_groups' basis products, the per-block rotations) runs inside that pool, i.e. single-threaded on that core.
#
# Output: per (arm, cell) median / mean / p90 ms; then per cell A vs B: median and mean ms, the paired geometric mean
# over queries of each query's B/A, the answer size, and identical-answer counts; the geomean of the paired ratios
# over threshold cells, and over all cells. Exit status 1 if any answer differs between the arms.
# usage: python -I ab_exact.py DATASET --a VENV_A:IDX_A --b VENV_B:IDX_B [--counts 10,100,1000,10000] [--knn 10]
#        [--nq 100] [--reps 3] [--block 20] [--core 3] [--lock FILE] [--filter none] [--seed S] [--raw OUT.npz]
import argparse
import math
import os
import random
import sys
import tempfile
import time
import shutil

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/user/ann-work/wt/base/bench/suite")
from ab import Lock, load_build, log, open_index  # noqa: E402
from common import Prep, prep_dir  # noqa: E402


def thresholds(data, dataset, prep, Q, counts, filt):
    """t[qi, j]: the midpoint of the stored-vector scores of the prep's counts[j]-th and (counts[j]+1)-th entities."""
    fit = os.path.join(data, "fit", dataset)
    Xs = np.load(os.path.join(fit, "Xs.npy"), mmap_mode="r")
    perm = np.load(os.path.join(fit, "perm.npy"))
    pos = np.empty(len(perm), np.int64)
    pos[perm.astype(np.int64)] = np.arange(len(perm))
    order = prep.order(filt)
    T = np.zeros((len(Q), len(counts)))
    for qi, q in enumerate(Q):
        for j, c in enumerate(counts):
            e = order[qi, [c - 1, c]].astype(np.int64)
            x = np.asarray(Xs[np.sort(pos[e])], np.float64)
            if pos[e[0]] > pos[e[1]]:
                x = x[::-1]
            s = x[:, : len(q)] @ np.asarray(q, np.float64)
            T[qi, j] = (s[0] + s[1]) / 2
    return T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--a", required=True, help="VENV:INDEXDIR of arm A (the reference)")
    ap.add_argument("--b", required=True, help="VENV:INDEXDIR of arm B")
    ap.add_argument("--counts", default="10,100,1000,10000", help="threshold cells: about this many rows above t")
    ap.add_argument("--knn", type=int, default=10, help="exact k-NN cell at this k (0: none)")
    ap.add_argument("--filter", default="none")
    ap.add_argument("--nq", type=int, default=0)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--block", type=int, default=20, help="queries per hold of the timing lock")
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--lock", default="/home/user/ann-work/timing.lock")
    ap.add_argument("--seed", default="")
    ap.add_argument("--raw", default="")
    a = ap.parse_args()
    data = os.environ.get("SUITE_DATA", "/home/user/suite-data")
    prep = Prep(prep_dir(data, a.dataset))
    os.sched_setaffinity(0, {a.core})
    counts = [int(x) for x in a.counts.split(",") if x]
    Q = prep.queries()
    if a.nq:
        Q = Q[: a.nq]
    t0 = time.time()
    T = thresholds(data, a.dataset, prep, Q, counts, a.filter)
    log(f"# thresholds from stored (f16) vectors at the prep's ranks {counts}: {time.time() - t0:.1f} s")
    arms = {}
    tmp = tempfile.mkdtemp(prefix="ab-so-", dir=os.environ.get("AB_TMP", "/tmp"))
    for lab, spec in (("A", a.a), ("B", a.b)):
        venv, idx = spec.split(":", 1)
        mod, so = load_build(venv, lab, tmp)
        bt = os.path.join(venv, "vexact-build.txt")
        desc = dict(l.strip().split("=", 1) for l in open(bt) if "=" in l) if os.path.exists(bt) else {}
        arms[lab] = dict(venv=venv, idx=idx, mod=mod)
        log(f"# {lab}: venv {venv} (commit {desc.get('commit', '?')[:10]} dirty {desc.get('dirty_files', '?')} "
            f"diff {desc.get('diff_sha1', '?')} {desc.get('flavour', '?')}); index {idx}")
    lock = Lock(a.lock)
    with lock:
        for lab, arm in arms.items():
            ix, dt, text = open_index(arm["mod"], arm["idx"], a.core, arm["idx"].rstrip("/") + ".ab-open.log")
            if "[build2]" in text and "opened it instead" not in text:
                log(f"# WARNING {lab}: the open ENCODED the index under the lock (run ab_prepare.py first)")
            rp = next((l.split("] ", 1)[1] for l in text.splitlines() if l.startswith("[repack]")), "?")
            arm["ix"] = ix
            log(f"# {lab}: opened in {dt:.1f} s; {rp}; plan: {ix.plan.strip().replace(chr(10), ' ')}")
    vis = prep.vis(a.filter)
    for arm in arms.values():
        arm["ix"].set_visible(None if vis is None else vis.astype(np.int64))
    kinds = [(f"thr@{c}", j) for j, c in enumerate(counts)] + ([(f"knn@{a.knn}", None)] if a.knn else [])
    cells = []  # (arm, kind, call(q, qi))
    for lab, arm in arms.items():
        x = arm["ix"]
        for name, j in kinds:
            if j is None:
                cells.append((lab, name, lambda q, qi, x=x: x.knn(q, a.knn)))
            else:
                cells.append((lab, name, lambda q, qi, x=x, j=j: x.threshold(q, float(T[qi, j]), False)))
    nk = len(kinds)
    qb = np.zeros(arms["A"]["ix"].dim, np.float32)
    rng = random.Random(f"{a.seed}{a.dataset}/{a.filter}/exact")
    tm = np.zeros((len(cells), len(Q)))
    size = np.zeros((nk, len(Q)))
    same = np.zeros((nk, len(Q)), bool)
    shown = 0
    log(f"{a.dataset}: {arms['A']['ix'].clusters} clusters, {len(Q)} queries, filter {a.filter}, {a.reps} repetitions, "
        f"cells {[k for k, _ in kinds]}, core {a.core}")
    t_all = time.time()
    for b0 in range(0, len(Q), a.block):
        with lock:
            for qi in range(b0, min(len(Q), b0 + a.block)):
                q = Q[qi]
                qb[:] = 0
                qb[: len(q)] = q
                ts = [[] for _ in cells]
                ans = [None] * len(cells)
                for rep in range(a.reps + 1):
                    perm = list(range(len(cells)))
                    rng.shuffle(perm)
                    for j in perm:
                        t0 = time.perf_counter()
                        got = cells[j][2](qb, qi)
                        dt = time.perf_counter() - t0
                        if rep:
                            ts[j].append(dt)
                        else:
                            ans[j] = got
                tm[:, qi] = [np.median(x) * 1e3 for x in ts]
                for k in range(nk):
                    ga, gb = ans[k], ans[nk + k]
                    size[k, qi] = len(ga)
                    same[k, qi] = np.array_equal(ga, gb)
                    if not same[k, qi] and shown < 10:
                        shown += 1
                        d = sorted(set(ga.tolist()) ^ set(gb.tolist()))
                        log(f"  DIFF q{qi} {kinds[k][0]}: |A| {len(ga)} |B| {len(gb)}; symmetric difference {d[:10]}")
        log(f"# queries {b0}..{min(len(Q), b0 + a.block) - 1} done ({time.time() - t_all:.0f} s; lock waited "
            f"{lock.waited:.0f} s so far)")
    gm = lambda xs: math.exp(np.mean(np.log(xs))) if len(xs) else float("nan")
    log("")
    log(f"== exact queries {a.dataset} ({a.filter}): B / A (A = {arms['A']['venv']}, B = {arms['B']['venv']}); "
        f"{len(Q)} queries x {a.reps} reps; a query's time = median of its reps")
    log(f"   {'cell':<10} {'rows':>8} {'med A':>8} {'med B':>8} {'mean A':>8} {'mean B':>8} {'p90 A':>8} {'p90 B':>8} "
        f"{'B/A med':>7} {'B/A mean':>8} {'paired':>7} {'same':>6}")
    pr_thr, pr_all = [], []
    for k, (name, j) in enumerate(kinds):
        A, B = tm[k], tm[nk + k]
        pr = gm(B / A)
        pr_all.append(pr)
        if j is not None:
            pr_thr.append(pr)
        log(f"   {name:<10} {size[k].mean():8.0f} {np.median(A):8.3f} {np.median(B):8.3f} {A.mean():8.3f} {B.mean():8.3f} "
            f"{np.percentile(A, 90):8.3f} {np.percentile(B, 90):8.3f} {np.median(B) / np.median(A):7.3f} "
            f"{B.mean() / A.mean():8.3f} {pr:7.3f} {int(same[k].sum()):>3}/{len(Q)}")
    log(f"== geomean of the paired ratios: threshold cells {gm(pr_thr):.3f} ({len(pr_thr)}), all cells {gm(pr_all):.3f}"
        f" ({len(pr_all)}); answers identical in {int(same.sum())} of {same.size}")
    log(f"# total {time.time() - t_all:.0f} s; lock waited {lock.waited:.0f} s")
    if a.raw:
        np.savez_compressed(a.raw, ms=tm, size=size, same=same, thresholds=T, kinds=np.array([k for k, _ in kinds]),
                            note=np.array("ms rows: arm A's kinds then arm B's; cols: queries"))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if same.all() else 1)


if __name__ == "__main__":
    main()
