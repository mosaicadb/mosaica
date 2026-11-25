# Do two builds give identical answers on the same queries? Loads both builds' vexact_py (as ab.py does: private .so
# copies, one process) on their own index copies (ab_prepare.py's), with B opened on A's measured constants, so that
# the planner's inputs are the same and an exact refactor must give bit-identical approximate answers. Untimed: runs
# on cores 0-2, no lock. Compares, per filter and query:
#   - knn_approx(q, k, psi) ids at each psi, and the plan (explain_approx: path, clusters visited / direct / index,
#     groups, spreads, rows touched, stored vectors read, modelled cost);
#   - exact k-NN (knn, k) ids;  - exact threshold (threshold) ids at the prep's thresholds (each answer share).
# Prints counts of differing answers and plans, the first few differences, and exits 1 if any answer differs.
# The constants caches are left as they were (each arm's own, or none).
# usage: python -I ab_check.py DATASET --a VENV_A:IDX_A --b VENV_B:IDX_B [--psi 3,4,5,6] [--filters ...] [--nq 100]
#        [--k 10] [--no-exact] [--own-constants]
import argparse
import os
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, "/home/user/ann-work/infra")
sys.path.insert(0, "/home/user/ann-work/wt/base/bench/suite")
from common import Prep, prep_dir  # noqa: E402

PLAN_KEYS = ("path", "visited", "direct", "index", "groups", "spreads", "batched", "touched", "full_reads", "cost")


def load_build(venv, tag, tmp):
    import glob
    import importlib.machinery
    import importlib.util
    sos = glob.glob(os.path.join(venv, "lib", "python3*", "site-packages", "vexact_py", "vexact_py*.so"))
    dst = os.path.join(tmp, tag)
    os.makedirs(dst)
    dst = os.path.join(dst, os.path.basename(sos[0]))
    shutil.copy2(sos[0], dst)
    loader = importlib.machinery.ExtensionFileLoader("vexact_py", dst)
    spec = importlib.util.spec_from_file_location("vexact_py", dst, loader=loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def quiet_open(mod, idx, logpath):
    fd = os.open(logpath, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    saved = os.dup(2)
    os.dup2(fd, 2)
    try:
        return mod.Index(idx)
    finally:
        os.dup2(saved, 2)
        os.close(fd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--psi", default="2,3,4,5,6,8")
    ap.add_argument("--filters", default="none,random-1,random-25,region-1,region-25")
    ap.add_argument("--nq", type=int, default=0)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--no-exact", action="store_true", help="skip the exact knn / threshold comparison")
    ap.add_argument("--own-constants", action="store_true", help="each arm on its own constants (plans may differ)")
    a = ap.parse_args()
    data = os.environ.get("SUITE_DATA", "/home/user/suite-data")
    prep = Prep(prep_dir(data, a.dataset))
    tmp = tempfile.mkdtemp(prefix="abcheck-so-")
    (va, ia), (vb, ib) = a.a.split(":", 1), a.b.split(":", 1)
    ma, mb = load_build(va, "A", tmp), load_build(vb, "B", tmp)
    FA, FB = os.path.join(ia, "compute-constants.txt"), os.path.join(ib, "compute-constants.txt")
    had = {p: (open(p).read() if os.path.exists(p) else None) for p in (FA, FB)}
    try:
        A = quiet_open(ma, ia, ia.rstrip("/") + ".check-open.log")
        B = quiet_open(mb, ib, ib.rstrip("/") + ".check-open.log")
        if not a.own_constants:
            key = next(l for l in open(FB) if l.startswith("key="))
            with open(FB, "w") as fo:
                fo.write(key + "".join(l for l in open(FA) if not l.startswith("key=")))
            B = None
            B = quiet_open(mb, ib, ib.rstrip("/") + ".check-open.log")
    finally:
        for p, text in had.items():  # the caches as they were
            if text is None:
                if os.path.exists(p):
                    os.remove(p)
            else:
                with open(p, "w") as fo:
                    fo.write(text)
        shutil.rmtree(tmp, ignore_errors=True)
    ca, cb = A.measured_costs, B.measured_costs
    print(f"A constants {ca}\nB constants {cb}\nsame constants: {ca == cb}")
    Q = prep.queries()
    if a.nq:
        Q = Q[: a.nq]
    qb = np.zeros(A.dim, np.float32)
    psis = [float(x) for x in a.psi.split(",")]
    bad_ans = bad_plan = n_ans = 0
    shown = 0
    for f in a.filters.split(","):
        vis = prep.vis(f)
        for x in (A, B):
            x.set_visible(None if vis is None else vis.astype(np.int64))
        ths = prep.thresholds(f)
        fa = fp = 0
        for qi, q in enumerate(Q):
            qb[:] = 0
            qb[: len(q)] = q
            calls = [(f"knn_approx psi={v:g}", lambda x, v=v: x.knn_approx(qb, a.k, v)) for v in psis]
            if not a.no_exact:
                calls.append(("knn exact", lambda x: x.knn(qb, a.k)))
                for j, share in enumerate(prep.filter_shares(f)):
                    calls.append((f"threshold {share:g}", lambda x, j=j: x.threshold(qb, float(ths[qi, j]))))
            for name, call in calls:
                ra, rb = call(A), call(B)
                n_ans += 1
                if not np.array_equal(ra, rb):
                    fa += 1
                    if shown < 10:
                        shown += 1
                        print(f"  DIFF {f} q{qi} {name}: A {ra[:12].tolist()} B {rb[:12].tolist()}")
            for v in psis:
                ea, eb = A.explain_approx(qb, a.k, v), B.explain_approx(qb, a.k, v)
                da = {k: ea.get(k) for k in PLAN_KEYS}
                db = {k: eb.get(k) for k in PLAN_KEYS}
                if da != db:
                    fp += 1
                    if shown < 10:
                        shown += 1
                        print(f"  PLAN {f} q{qi} psi={v:g}: A {da} B {db}")
        print(f"{f:<10}: {fa} answers differ, {fp} plans differ ({len(Q)} queries; {len(psis)} psi"
              f"{'' if a.no_exact else ' + exact knn + thresholds'})", flush=True)
        bad_ans += fa
        bad_plan += fp
    print(f"== {a.dataset}: {bad_ans} of {n_ans} answers differ; {bad_plan} plans differ")
    sys.exit(1 if bad_ans else 0)


main()
