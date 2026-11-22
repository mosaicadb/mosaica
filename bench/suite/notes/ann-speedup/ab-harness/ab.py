# Phase 2 of ab.sh: paired, interleaved timing of two builds of vexact_py (approximate k-NN, knn_approx over psi) on
# one dataset, in ONE process pinned to the timing core. Each build's extension module is loaded from its own venv
# (a private copy of the .so, so two arms are always two modules, even from one venv), and each arm opens its own
# copy of the index (ab_prepare.py made and encoded it). For each query the (arm, psi) cells run in an order shuffled
# per query and repetition (seeded), as notes/visit-order/scripts/ab_orders.py does, so machine drift and cache state
# fall on both arms alike. The timing lock is taken per filter (and for the opens, which time the constants and the
# repack thresholds on this core); never while encoding (ab_prepare.py does that on cores 0-2).
#
# Per (filter, arm, psi): mean recall@k against the prep's truth, mean rows touched, the median over queries of each
# query's median time (us), the p90 over queries, and the plan counts (visited / direct / index / groups / spreads).
# Lines are ab_orders.py's format (`ab_curves.py` and `builds_table.py` parse them). Then a summary: recall and median
# ms per psi side by side, and time to recall 0.8 / 0.9 / 0.95 / 0.99 per filter (points over psi in order of recall,
# linear interpolation as ab_curves.py; psi = inf never on the curve) with B / A, and their geometric means.
#
# usage: python -I ab.py DATASET --a VENV_A:IDX_A --b VENV_B:IDX_B [--psi 1.5,2,...] [--filters none,...] [--nq 100]
#        [--reps 3] [--k 10] [--core 3] [--lock /home/user/ann-work/timing.lock] [--share-constants] [--seed S]
import argparse
import fcntl
import glob
import importlib.machinery
import importlib.util
import math
import os
import random
import shutil
import sys
import tempfile
import time

import numpy as np

SUITE = "/home/user/ann-work/wt/base/bench/suite"
sys.path.insert(0, SUITE)
from common import Prep, prep_dir  # noqa: E402

PSI = "2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,8"
TARGETS = (0.8, 0.9, 0.95, 0.99)


def log(*a):
    print(*a, flush=True)


def load_build(venv, tag, tmp):
    """The vexact_py extension of `venv`, loaded from a private copy of its .so as its own module."""
    sos = glob.glob(os.path.join(venv, "lib", "python3*", "site-packages", "vexact_py", "vexact_py*.so"))
    if len(sos) != 1:
        sys.exit(f"{venv}: expected one vexact_py*.so, found {sos}")
    dst = os.path.join(tmp, tag)
    os.makedirs(dst)
    dst = os.path.join(dst, os.path.basename(sos[0]))
    shutil.copy2(sos[0], dst)
    loader = importlib.machinery.ExtensionFileLoader("vexact_py", dst)
    spec = importlib.util.spec_from_file_location("vexact_py", dst, loader=loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod, sos[0]


class Lock:
    """flock(2) on the shared timing lock (the same lock `flock FILE cmd` takes)."""

    def __init__(self, path):
        self.path = path
        self.waited = 0.0

    def __enter__(self):
        self.fd = open(self.path, "a")
        t = time.time()
        fcntl.flock(self.fd, fcntl.LOCK_EX)
        self.waited += time.time() - t
        self.t = time.time()
        return self

    def __exit__(self, *a):
        self.held = time.time() - self.t
        fcntl.flock(self.fd, fcntl.LOCK_UN)
        self.fd.close()


def open_index(mod, idx, core, logpath):
    """mod.Index(idx, core=core) with the library's log (fd 2) captured to logpath; (index, seconds, log text)."""
    fd = os.open(logpath, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    saved = os.dup(2)
    os.dup2(fd, 2)
    t = time.time()
    try:
        ix = mod.Index(idx, core=core)
    finally:
        os.dup2(saved, 2)
        os.close(fd)
    return ix, time.time() - t, open(logpath).read()


def constants_kv(path):
    return open(path).read()


def reach(pts, target):
    """Time to reach recall `target` from (recall, us, psi) points: in order of recall (ties by time), linear
    interpolation from the origin as ab_curves.py; None when the largest point does not reach it."""
    pts = sorted((r, us) for r, us, p, *_ in pts if math.isfinite(p))
    prev = (0.0, 0.0)
    for r, us in pts:
        if r >= target:
            r0, x0 = prev
            return us if r == r0 else x0 + (us - x0) * (target - r0) / (r - r0)
        prev = (r, us)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--a", required=True, help="VENV:INDEXDIR of arm A (the reference)")
    ap.add_argument("--b", required=True, help="VENV:INDEXDIR of arm B")
    ap.add_argument("--psi", default=PSI)
    ap.add_argument("--filters", default="none,random-1,random-25,region-1,region-25")
    ap.add_argument("--nq", type=int, default=0, help="the first this many queries (0: all, 100)")
    ap.add_argument("--reps", type=int, default=3, help="timed repetitions per (query, cell), after one untimed")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--lock", default="/home/user/ann-work/timing.lock")
    ap.add_argument("--share-constants", action="store_true",
                    help="B opens with A's measured constants (same plans for an exact refactor; B's own cache restored after)")
    ap.add_argument("--seed", default="")
    ap.add_argument("--raw", default="", help="save per-query times and recalls (npz) here")
    a = ap.parse_args()
    data = os.environ.get("SUITE_DATA", "/home/user/suite-data")
    prep = Prep(prep_dir(data, a.dataset))
    os.sched_setaffinity(0, {a.core})
    psis = [float(x) for x in a.psi.split(",")]
    arms = {}
    tmp = tempfile.mkdtemp(prefix="ab-so-", dir=os.environ.get("AB_TMP", "/tmp"))
    for lab, spec in (("A", a.a), ("B", a.b)):
        venv, idx = spec.split(":", 1)
        mod, so = load_build(venv, lab, tmp)
        arms[lab] = dict(venv=venv, idx=idx, mod=mod, so=so)
        bt = os.path.join(venv, "vexact-build.txt")
        desc = dict(l.strip().split("=", 1) for l in open(bt) if "=" in l) if os.path.exists(bt) else {}
        log(f"# {lab}: venv {venv} (commit {desc.get('commit', '?')[:10]} dirty {desc.get('dirty_files', '?')} "
            f"diff {desc.get('diff_sha1', '?')} {desc.get('flavour', '?')}) so {so}; index {idx}")
    lock = Lock(a.lock)
    t_all = time.time()
    # the opens: under the lock, on the timing core (they time the constants when not cached, and the repack thresholds)
    with lock:
        for lab, arm in arms.items():
            F = os.path.join(arm["idx"], "compute-constants.txt")
            M = os.path.join(arm["idx"], "compute-constants.core3.txt")
            had = os.path.exists(F)
            ix, dt, text = open_index(arm["mod"], arm["idx"], a.core, arm["idx"].rstrip("/") + ".ab-open.log")
            if "[build2]" in text and "opened it instead" not in text:
                log(f"# WARNING {lab}: the open ENCODED the index under the lock (run ab_prepare.py first)")
            if not had and os.path.exists(F):
                shutil.copy2(F, M)  # timed here, on the timing core: kept for later runs (ab_prepare.py checks it)
            how = "read from cache" if had else "timed now on core %d" % a.core
            arm["ix"] = ix
            arm["open_s"] = dt
            rp = next((l.split("] ", 1)[1] for l in text.splitlines() if l.startswith("[repack]")), "?")
            log(f"# {lab}: opened in {dt:.1f} s; {rp}; constants {how}: {ix.measured_costs}")
        if a.share_constants:
            A, B = arms["A"], arms["B"]
            FA = os.path.join(A["idx"], "compute-constants.txt")
            FB = os.path.join(B["idx"], "compute-constants.txt")
            keyB = next(l for l in open(FB) if l.startswith("key="))
            backup = open(FB).read()
            body = "".join(l for l in open(FA) if not l.startswith("key="))
            with open(FB, "w") as fo:
                fo.write(keyB + body)
            B["ix"] = None
            ix, dt, text = open_index(B["mod"], B["idx"], a.core, B["idx"].rstrip("/") + ".ab-open.log")
            with open(FB, "w") as fo:
                fo.write(backup)
            B["ix"] = ix
            rp = next((l.split("] ", 1)[1] for l in text.splitlines() if l.startswith("[repack]")), "?")
            log(f"# B: reopened with A's constants (shared) in {dt:.1f} s; {rp}: {ix.measured_costs}")
    ca, cb = arms["A"]["ix"].measured_costs, arms["B"]["ix"].measured_costs
    rat = {k: cb[k] / ca[k] for k in ca if isinstance(ca[k], float) and ca[k] > 0}
    log("# constants B/A: " + " ".join(f"{k} {v:.2f}" for k, v in rat.items()))
    off = [k for k, v in rat.items() if not 0.87 <= v <= 1.15]
    if off:
        log(f"# WARNING: the arms' measured constants differ by more than 15% ({', '.join(off)}): plans may differ for "
            "that reason alone (timing noise of the constants, up to 2x across machine states here). Compare with "
            "--share-constants, or --retime both arms in one session, before crediting a speed-up to the code.")
    ix0 = arms["A"]["ix"]
    Q = prep.queries()
    if a.nq:
        Q = Q[: a.nq]
    qb = np.zeros(ix0.dim, np.float32)
    log(f"{a.dataset}: {ix0.clusters} clusters, {len(Q)} queries, k {a.k}, {a.reps} repetitions; arms A, B; "
        f"core {a.core}; psi {a.psi}")
    results = {}  # (filter, arm) -> [(recall, med_us, psi, p90_us, per-query us, per-query recall)]
    raw = {}
    for f in a.filters.split(","):
        vis = prep.vis(f)
        order = prep.order(f)
        cells = []
        for lab, arm in arms.items():
            x = arm["ix"]
            x.set_visible(None if vis is None else vis.astype(np.int64))
            for v in psis:
                cells.append((lab, v, lambda q, x=x, v=v: x.knn_approx(q, a.k, v),
                              lambda q, x=x, v=v: x.explain_approx(q, a.k, v)))
        rng = random.Random(f"{a.seed}{a.dataset}/{f}")
        T = np.zeros((len(cells), len(Q)))
        rec = np.zeros((len(cells), len(Q)))
        info = [[] for _ in cells]
        t_f = time.time()
        with lock:
            for qi, q in enumerate(Q):
                qb[:] = 0
                qb[: len(q)] = q
                want = set(order[qi, : a.k].tolist())
                ts = [[] for _ in cells]
                for rep in range(a.reps + 1):
                    perm = list(range(len(cells)))
                    rng.shuffle(perm)
                    for j in perm:
                        call, expl = cells[j][2], cells[j][3]
                        t0 = time.perf_counter()
                        got = call(qb)
                        dt = time.perf_counter() - t0
                        if rep:
                            ts[j].append(dt)
                        else:
                            rec[j, qi] = len(want & set(got.tolist())) / max(1, len(want))
                            info[j].append(expl(qb))
                T[:, qi] = [np.median(x) * 1e6 for x in ts]
        for j, (lab, v, _, _) in enumerate(cells):
            m = lambda key: np.mean([e[key] for e in info[j]])
            med, p90 = float(np.median(T[j])), float(np.percentile(T[j], 90))
            results.setdefault((f, lab), []).append((float(rec[j].mean()), med, v, p90, T[j], rec[j]))
            log(f"{f:<10} {lab:<3} psi={v:g}: {rec[j].mean():.3f} {m('touched'):8.0f} rows {med:8.1f} us  p90 {p90:8.1f} us"
                f"  visited {m('visited'):.1f} direct {m('direct'):.1f} index {m('index'):.1f} groups {m('groups'):.2f}"
                f" spreads {m('spreads'):.1f} stored {m('full_reads'):.0f}")
        raw[f] = (T, rec)
        log(f"# {f}: {time.time() - t_f:.0f} s (lock held {lock.held:.0f} s, waited {lock.waited:.0f} s so far)")
    # summary
    gm = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs)) if len(xs) else float("nan")
    log("")
    log(f"== summary {a.dataset}: B / A (A = {arms['A']['venv']}, B = {arms['B']['venv']}); "
        f"{len(Q)} queries x {a.reps} reps; ms = median over queries of each query's median")
    log("   B/A: ratio of the two medians; pair: geometric mean over queries of each query's B/A (paired, tighter, "
        "meaningful when both arms read the same rows); mean: ratio of the mean times")
    allr, tr, prs, mallr = [], [], [], []
    for f in a.filters.split(","):
        A, B = results[(f, "A")], results[(f, "B")]
        log(f"-- {f}")
        log(f"   {'psi':>5} {'rec A':>6} {'rec B':>6} {'ms A':>8} {'ms B':>8} {'B/A':>6} {'pair':>6} {'mean':>6} "
            f"{'p90 A':>8} {'p90 B':>8}")
        fpr = []
        for (ra, ma, v, pa, ta, _), (rb, mb, _, pb, tb, _) in zip(A, B):
            pr = gm(tb / ta)
            fpr.append(pr)
            log(f"   {v:5g} {ra:6.3f} {rb:6.3f} {ma / 1e3:8.3f} {mb / 1e3:8.3f} {mb / ma:6.3f} {pr:6.3f} "
                f"{tb.mean() / ta.mean():6.3f} {pa / 1e3:8.3f} {pb / 1e3:8.3f}")
        prs += fpr
        parts, mparts = [], []
        for t in TARGETS:
            ua, ub = reach(A, t), reach(B, t)
            va = reach([(r, ta.mean(), v) for r, _, v, _, ta, _ in A], t)
            vb = reach([(r, tb.mean(), v) for r, _, v, _, tb, _ in B], t)
            if va is not None and vb is not None:
                mallr.append(vb / va)
                mparts.append(f"{t}: x{vb / va:.3f}")
            if ua is None or ub is None:
                parts.append(f"{t}: -")
                continue
            r = ub / ua
            allr.append(r)
            if t >= 0.9:
                tr.append(r)
            parts.append(f"{t}: {ua / 1e3:.3f} / {ub / 1e3:.3f} ms x{r:.3f}")
        log("   time to recall (A / B ms, B/A): " + "   ".join(parts))
        log(f"   the same on mean times: {'   '.join(mparts)};  paired geomean over psi {gm(fpr):.3f}")
    log(f"== geometric mean of B/A time to recall: all targets {gm(allr):.3f} ({len(allr)} cells), "
        f"0.9/0.95/0.99 {gm(tr):.3f} ({len(tr)} cells); min {min(allr, default=float('nan')):.3f} "
        f"max {max(allr, default=float('nan')):.3f}; on mean times {gm(mallr):.3f}; "
        f"paired per-query geomean over all (filter, psi) {gm(prs):.3f}")
    if a.raw:
        np.savez_compressed(a.raw, psi=np.array(psis), filters=np.array(list(raw)),
                            **{f"T_{f}": raw[f][0] for f in raw}, **{f"rec_{f}": raw[f][1] for f in raw},
                            note=np.array("T_<filter>, rec_<filter>: rows = arm A's psis then arm B's, cols = queries; us"))
    log(f"# total {time.time() - t_all:.0f} s; lock held per filter, waited {lock.waited:.0f} s in all")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
