# The real library on this machine: build an index (fit + Rust encode), count what its approximate k-NN reads, and
# time it under the protocol of TIMING.md. Every time written by this script is an absolute time on THIS MACHINE (a
# shared 4-core cloud VM); the figures to quote are ratios between arms timed in one session.
#
#   python3 run_lib.py build  --data laion --pc 2000 --seed 0 [--centres C.npz [--rng-state S.json]] [--tag T]
#   python3 run_lib.py counts IDX [IDX ...]              recall and mean counts per (kind, psi): IDX/counts.json
#   python3 run_lib.py time   IDX [IDX ...] --passes 3 --out NAME [--baseline IDX]
#   python3 run_lib.py run    --data laion --pc 2000 --seed 0   build, counts, then time that one index (3 passes)
#
# IDX is an index directory, or its short name under WORK/idx (e.g. laion_pc2000_s0). `build` runs under
# taskset -c $HARNESS_BUILD_CORES (default 3); `counts` and `time` re-execute themselves under taskset -c 3 with one BLAS thread,
# and wait while a build of this harness holds the build lock. The psi grid is GRID (the leaves study's 3 to 8),
# extended with EXTRA where recall at psi 8 is below 0.99.
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

if __name__ == "__main__" and os.environ.get("HARNESS_PINNED") != "1" and len(sys.argv) > 1 and sys.argv[1] in ("counts", "time"):
    env = dict(os.environ, HARNESS_PINNED="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               RAYON_NUM_THREADS="1")
    os.execvpe("taskset", ["taskset", "-c", "3", sys.executable] + sys.argv, env)

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *[".."] * 5))
PREP = "/home/user/liminal-data/prep"
WORK = "/home/user/liminal-data/work/harness"
IDX = os.path.join(WORK, "idx")
LIMINAL = os.path.join(WORK, "target", "release", "liminal")  # built with RUSTFLAGS="-C target-cpu=native"
BUILD_LOCK = os.path.join(WORK, "BUILD.lock")
TIME_LOCK = os.path.join(WORK, "TIME.lock")
GRID = [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0]
EXTRA = [10.0, 12.0]
TARGETS = [0.9, 0.95, 0.99]
COUNTS = ["visited", "direct", "index", "groups", "spreads", "touched", "full_reads", "past_det", "clusters_open"]
K = 10


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def idx_path(x):
    return x if os.path.isdir(x) and os.path.exists(os.path.join(x, "meta.json")) else os.path.join(IDX, x)


def kinds_of(data):
    meta = json.load(open(os.path.join(PREP, data, "meta.json")))
    return sorted(meta["kinds"])


def alive(lock):
    try:
        pid = int(open(lock).read().split()[0])
        os.kill(pid, 0)
        return True
    except (OSError, ValueError, IndexError):
        return False


def wait_free(lock, what):
    t = time.time()
    while os.path.exists(lock) and alive(lock):
        if time.time() - t > 5:
            log(f"waiting: {what} holds {lock}")
            t = time.time() + 55
        time.sleep(5)


class Lock:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        open(self.path, "w").write(f"{os.getpid()}\n")

    def __exit__(self, *a):
        if os.path.exists(self.path):
            os.remove(self.path)


# ---------------------------------------------------------------- build
def build(a):
    name = f"{a.data}_pc{a.pc}_s{a.seed}" + (f"_{a.tag}" if a.tag else "")
    out = os.path.join(IDX, name)
    if os.path.exists(os.path.join(out, "build.json")) and not a.force:
        log("exists", out)
        return out
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    # build cores: HARNESS_BUILD_CORES (default "3": since 25 November 01:15 the other agents hold cores 0-2; the first
    # builds ran on "2,3" with two threads)
    cores = os.environ.get("HARNESS_BUILD_CORES", "3")
    nt = str(len(cores.split(",")))
    env = dict(os.environ, OPENBLAS_NUM_THREADS=nt, OMP_NUM_THREADS=nt, MKL_NUM_THREADS=nt, RAYON_NUM_THREADS=nt)
    corpus = os.path.join(PREP, a.data, "corpus.npy")
    # the fit's own script, or the wrapper that takes / records the partition's centres (fit_custom.py)
    custom = a.centres or a.dump_centres
    script = os.path.join(HERE, "fit_custom.py") if custom else os.path.join(REPO, "crates", "liminal", "tools", "fit.py")
    args = ["taskset", "-c", cores, sys.executable, script, corpus, out, "--metric", "angular", "--basis", "dual",
            "--per-cluster", str(a.pc), "--seed", str(1000 + a.seed)]
    # out-of-distribution kinds with a training sample shape the dual basis, as bench/systems/liminal.py does
    # (the corpus and the training sample are written first by prep.py, so a build need not wait for its meta.json)
    qs = ["text"] if a.data == "laion" and not a.no_query_sample else []
    assert not qs or os.path.exists(os.path.join(PREP, a.data, "qtrain_text.npy"))
    if qs:
        args += ["--query-sample", os.path.join(PREP, a.data, f"qtrain_{qs[0]}.npy")]
    if a.centres:
        args += ["--centres", a.centres] + (["--rng-state", a.rng_state] if a.rng_state else [])
    if a.dump_centres:
        args += ["--dump-centres", os.path.join(out, "centres.npz"), "--dump-rng-state", os.path.join(out, "rng_state.json")]
    wait_free(TIME_LOCK, "a timing run")
    with Lock(BUILD_LOCK):
        log("fit:", " ".join(args[3:]))
        t0 = time.time()
        r = subprocess.run(args, env=env, capture_output=True, text=True)
        open(os.path.join(out, "fit.log"), "w").write(r.stdout + r.stderr)
        if r.returncode:
            sys.exit(f"fit failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
        fit_s = time.time() - t0
        t0 = time.time()
        r = subprocess.run(["taskset", "-c", cores, LIMINAL, "--v2", "--index", out, "--rebuild"], env=env,
                           capture_output=True, text=True)
        open(os.path.join(out, "rebuild.log"), "w").write(r.stdout + r.stderr)
        if r.returncode:
            sys.exit(f"rebuild failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
        enc_s = time.time() - t0
    # the encoded index holds its own copy of the vectors (opened without Xs.npy, checked): drop the fit's to save disk
    xs_bytes = os.path.getsize(os.path.join(out, "Xs.npy"))
    os.remove(os.path.join(out, "Xs.npy"))
    fm = json.load(open(os.path.join(out, "meta.json")))
    sizes = {}
    for root, _, files in os.walk(out):
        for f in files:
            p = os.path.join(root, f)
            sizes["encoded" if "/encoded" in root else f] = sizes.get("encoded" if "/encoded" in root else f, 0) + os.path.getsize(p)
    info = dict(data=a.data, pc=a.pc, seed=a.seed, fit_seed=1000 + a.seed, K=fm["K"], G=fm["G"], N=fm["N"],
                fit_s=round(fit_s, 1), encode_s=round(enc_s, 1), build_s=round(fit_s + enc_s, 1),
                index_bytes=sizes.get("encoded", 0), xs_bytes_removed=xs_bytes, fit_bytes=sum(v for k, v in sizes.items() if k != "encoded"),
                query_sample=bool(qs), centres=a.centres, rng_state=a.rng_state, script=os.path.basename(script),
                note=f"times: this machine, build on cores {cores} with {nt} thread(s)")
    json.dump(info, open(os.path.join(out, "build.json"), "w"), indent=1)
    log("built", out, info)
    return out


# ---------------------------------------------------------------- counts
def load_queries(data, kind, dim):
    Q = np.load(os.path.join(PREP, data, f"q_{kind}.npy")).astype(np.float32)
    Qp = np.zeros((len(Q), dim), np.float32)
    Qp[:, :Q.shape[1]] = Q
    T = np.load(os.path.join(PREP, data, f"truth_q_{kind}.npz"))["ids"][:, :K]
    return Qp, T


def open_index(path):
    import pyliminal
    return pyliminal.Index(path, core=None)  # the process is already pinned to core 3 (taskset)


def counts(paths, concurrent=False):
    """concurrent: run beside this harness's builds (counts do not depend on load), stopping the builds (SIGSTOP)
    only while an index's first open times its cost constants."""
    if concurrent:
        counts_(paths, pause=True)
        return
    wait_free(BUILD_LOCK, "a build")
    with Lock(TIME_LOCK):  # the first open times the cost constants: no build of ours may run meanwhile
        counts_(paths)


def build_pids():
    out = []
    for d in os.listdir("/proc"):
        if d.isdigit() and int(d) != os.getpid():
            try:
                cl = open(f"/proc/{d}/cmdline", "rb").read().replace(b"\0", b" ").decode()
            except OSError:
                continue
            if IDX in cl and ("fit" in cl or "--rebuild" in cl) and "counts" not in cl:
                out.append(int(d))
    return out


def open_first(p, pause):
    """Open an index; if its cost constants are not cached yet and `pause`, stop this harness's builds meanwhile."""
    import signal
    if not pause or os.path.exists(os.path.join(p, "compute-constants.txt")):
        return open_index(p)
    pids = build_pids()
    for q in pids:
        os.kill(q, signal.SIGSTOP)
    try:
        time.sleep(2)
        log("constants timed with builds stopped:", pids)
        return open_index(p)
    finally:
        for q in pids:
            os.kill(q, signal.SIGCONT)


def counts_(paths, pause=False):
    for p in paths:
        p = idx_path(p)
        out = os.path.join(p, "counts.json")
        if os.path.exists(out):
            log("have", out)
            continue
        b = json.load(open(os.path.join(p, "build.json")))
        ix = open_first(p, pause)  # the first open times and caches the cost constants (compute-constants.txt) on core 3
        res = dict(index=os.path.basename(p), K=ix.clusters, N=ix.n, measured_costs={k: v for k, v in ix.measured_costs.items()},
                   kinds={})
        for kind in kinds_of(b["data"]):
            Q, T = load_queries(b["data"], kind, ix.dim)
            rows = []
            grid = list(GRID)
            j = 0
            while j < len(grid):
                psi = grid[j]
                c = {k: 0.0 for k in COUNTS}
                rec, ms = 0.0, 0.0
                paths_ = {}
                per = np.zeros((len(Q), 4))
                for i, q in enumerate(Q):
                    r = ix.knn_approx(q, K, psi)
                    rec += len(np.intersect1d(r, T[i])) / K
                    d = ix.explain_approx(q, K, psi)
                    for k in COUNTS:
                        c[k] += d[k]
                    ms += d["ms"]
                    paths_[d["path"]] = paths_.get(d["path"], 0) + 1
                    per[i] = (d["visited"], d["touched"], d["full_reads"], d["spreads"])
                n = len(Q)
                row = dict(psi=psi, recall=rec / n, explain_ms=ms / n, paths=paths_, **{k: v / n for k, v in c.items()})
                # where the time goes, on 100 queries (cycles of each phase, profile_approx)
                prof = None
                for q in Q[:100]:
                    cyc, hz = ix.profile_approx(q, K, psi)
                    prof = np.array(cyc, float) if prof is None else prof + np.array(cyc, float)
                row["phase_us"] = {nm: prof[i] / 100 / hz * 1e6 for nm, i in PHASES.items()}
                rows.append(row)
                np.save(os.path.join(p, f"perq_{kind}_psi{psi:g}.npy"), per)
                log(os.path.basename(p), kind, f"psi {psi:g}: recall {row['recall']:.4f} visited {row['visited']:.1f} "
                    f"touched {row['touched']:.0f} full {row['full_reads']:.0f} explain {row['explain_ms']:.2f} ms")
                if j == len(grid) - 1 and psi == GRID[-1] and row["recall"] < max(TARGETS):
                    grid += EXTRA
                j += 1
            res["kinds"][kind] = rows
        json.dump(res, open(out, "w"), indent=1)
        del ix


PHASES = dict(plan=11, spread=12, order=25, choice=30, query=15, runcl=13, cluster=14, merge=16, full=9, tables=5,
              clsetup=4, basis=2, rot=3, gpost=19, decode=7, bounds=8, anchor=0, cut=1)


# ---------------------------------------------------------------- calibration
class Calib:
    """A fixed single-thread workload, timed before and after each pass: a compute part (40 f32 products of 256 x 512
    by 512 x 512, in cache) and a memory part (two sums over a 256 MB array, out of cache). The minimum of 7
    repetitions of each, in ms (the minimum tracks a sustained slowdown and ignores a momentary one). `probe` is a
    short compute-only reading (minimum of 3 x 20 products), taken after every slot of a pass."""

    def __init__(self):
        rng = np.random.default_rng(0)
        self.A = rng.standard_normal((256, 512), dtype=np.float32)
        self.B = rng.standard_normal((512, 512), dtype=np.float32)
        self.M = rng.standard_normal(64 * 1024 * 1024, dtype=np.float32)  # 256 MB

    def run(self):
        comp, mem = [], []
        for _ in range(7):
            t = time.perf_counter()
            for _ in range(40):
                self.A @ self.B
            comp.append(time.perf_counter() - t)
            t = time.perf_counter()
            for _ in range(2):
                self.M.sum()
            mem.append(time.perf_counter() - t)
        return dict(comp_ms=float(np.min(comp)) * 1e3, mem_ms=float(np.min(mem)) * 1e3)

    def probe(self):
        r = []
        for _ in range(3):
            t = time.perf_counter()
            for _ in range(20):
                self.A @ self.B
            r.append(time.perf_counter() - t)
        return float(np.min(r)) * 1e3


def moved(c0, c1):
    return max(abs(c1["comp_ms"] / c0["comp_ms"] - 1), abs(c1["mem_ms"] / c0["mem_ms"] - 1))


# ---------------------------------------------------------------- timing
def time_slot(ix, Q, psi):
    ts = np.empty(len(Q), np.int64)
    for i, q in enumerate(Q):
        t = time.perf_counter_ns()
        ix.knn_approx(q, K, psi)
        ts[i] = time.perf_counter_ns() - t
    return ts


def time_arms(paths, passes, name, tol, max_redo):
    wait_free(BUILD_LOCK, "a build")
    paths = [idx_path(p) for p in paths]
    labels = []
    for p in paths:  # the same index twice is allowed (noise runs): label them apart
        lb = os.path.basename(p)
        while lb in labels:
            lb += "'"
        labels.append(lb)
    info = {lb: json.load(open(os.path.join(p, "counts.json"))) for lb, p in zip(labels, paths)}
    builds = {lb: json.load(open(os.path.join(p, "build.json"))) for lb, p in zip(labels, paths)}
    data = {b["data"] for b in builds.values()}
    assert len(data) == 1, "arms of one dataset only"
    data = data.pop()
    kinds = kinds_of(data)
    grids = {lb: {k: [r["psi"] for r in info[lb]["kinds"][k]] for k in kinds} for lb in labels}
    # every arm's files read once into the page cache first (after a restart they are on disk), timed
    for p in sorted(set(paths)):
        t0 = time.time()
        nb = 0
        for root, _, files in os.walk(p):
            for f in files:
                with open(os.path.join(root, f), "rb") as fh:
                    while True:
                        b = fh.read(1 << 24)
                        if not b:
                            break
                        nb += len(b)
        log(f"read {nb / 1e9:.2f} GB of {os.path.basename(p)} into the page cache in {time.time() - t0:.0f}s")
    ixs = {lb: open_index(p) for lb, p in zip(labels, paths)}  # every arm open for the whole session
    Qs = {kind: load_queries(data, kind, next(iter(ixs.values())).dim)[0] for kind in kinds}
    cal = Calib()
    cal.run()
    ref = cal.run()
    rec = dict(name=name, arms=labels, paths=paths, data=data, kinds=kinds, passes=[], discarded=[], calib_ref=ref,
               tol=tol, design="slot-interleaved: for each kind and psi, every arm in turn (order rotated each pass)",
               note="absolute times: this machine (shared 4-core VM, Xeon 2.1 GHz), one thread pinned to core 3")
    store = {}
    done, tries = 0, 0
    with Lock(TIME_LOCK):
        while done < passes and tries < passes + max_redo:
            tries += 1
            # arms interleaved slot by slot (A B C for each kind and psi), the order rotated each pass
            order = labels[done % len(labels):] + labels[:done % len(labels)]
            c0 = cal.run()
            t0 = time.time()
            res, probes = {}, []
            for kind in kinds:
                for lb in order:  # warm-up of each arm on this kind
                    for q in Qs[kind][:200]:
                        ixs[lb].knn_approx(q, K, 4.5)
                psis = sorted(set().union(*[grids[lb][kind] for lb in labels]))
                for psi in psis:
                    for lb in order:
                        if psi in grids[lb][kind]:
                            res[(lb, kind, psi)] = time_slot(ixs[lb], Qs[kind], psi)
                    probes.append(cal.probe())
            c1 = cal.run()
            mv, drift = moved(c0, c1), moved(ref, c1)
            pr = np.array(probes)
            pas = dict(order=order, calib_before=c0, calib_after=c1, moved=mv, from_ref=drift, s=time.time() - t0,
                       probes_ms=probes, probe_spread=float(pr.max() / pr.min() - 1), load1=os.getloadavg()[0], ok=mv <= tol)
            log(f"pass {done + 1} (try {tries}): {pas['s']:.0f}s, calibration moved {mv * 100:.1f}% "
                f"({drift * 100:.1f}% from the session's reference); probes within the pass spread {pas['probe_spread'] * 100:.1f}%")
            if pas["ok"]:
                done += 1
                for key, ts in res.items():
                    store.setdefault(key, []).append(ts)
                rec["passes"].append(pas)
            else:
                log("pass discarded: the calibration moved by more than", tol)
                rec["discarded"].append(pas)
    rec["complete"] = done >= passes
    # summaries: per arm, kind, psi: each pass's mean and median ms per query
    summ = {}
    for (lb, kind, psi), lst in store.items():
        summ.setdefault(lb, {}).setdefault(kind, []).append(dict(
            psi=psi, mean_ms=[float(t.mean() / 1e6) for t in lst], median_ms=[float(np.median(t) / 1e6) for t in lst],
            p90_ms=[float(np.percentile(t, 90) / 1e6) for t in lst]))
    rec["times"] = summ
    rec["counts"] = info
    os.makedirs(os.path.join(WORK, "timings"), exist_ok=True)
    path = os.path.join(WORK, "timings", name + ".json")
    json.dump(rec, open(path, "w"), indent=1)
    np.savez_compressed(os.path.join(WORK, "timings", name + "_perq.npz"),
                        **{f"{lb}|{kind}|{psi:g}": np.stack(v) for (lb, kind, psi), v in store.items()})
    log("saved", path)
    return path


# ---------------------------------------------------------------- analysis
def at_recall(rows, key, target, values=None):
    """The quantity `key` (or `values`, one per row) at mean recall `target`, interpolated in psi between the grid
    points that bracket it, linearly in recall and geometrically in the quantity; None outside the grid."""
    r = np.array([x["recall"] for x in rows])
    v = np.array([x[key] for x in rows] if values is None else values, float)
    for j in range(len(r) - 1):
        if r[j] <= target <= r[j + 1] and r[j + 1] > r[j]:
            f = (target - r[j]) / (r[j + 1] - r[j])
            lo, hi = max(v[j], 1e-12), max(v[j + 1], 1e-12)
            return float(np.exp(np.log(lo) + f * (np.log(hi) - np.log(lo))))
    if r[0] >= target:  # already above the target at the smallest psi
        return None
    return None


def summarise(path, baseline=None):
    """A table per kind and recall target: each arm's counts and time at the target, and with a baseline arm the
    ratios to it. An arm's time at a psi is the ROBUST MEAN: each query's median over passes, then the mean over
    queries (a momentary stall of the shared machine hits one pass of a few queries, not the median). The time ratio
    is of robust means; beside it, the range over passes of the within-pass ratio of plain means."""
    rec = json.load(open(path))
    z = np.load(path.replace(".json", "_perq.npz"))
    robust = {k: float(np.median(z[k], axis=0).mean() / 1e6) for k in z.files}
    lines = [f"# {rec['name']}: {rec['data']}; {len(rec['passes'])} passes kept, {len(rec['discarded'])} discarded "
             f"(calibration tolerance {rec['tol'] * 100:.0f}%). Absolute ms: this machine, one thread on core 3."]
    out = {}
    for kind in rec["kinds"]:
        for tg in TARGETS:
            for lb in rec["arms"]:
                rows = rec["counts"][lb]["kinds"][kind]
                tim = {t["psi"]: t for t in rec["times"][lb][kind]}
                npass = len(next(iter(tim.values()))["mean_ms"])
                d = {k: at_recall(rows, k, tg) for k in ("visited", "touched", "full_reads", "spreads", "groups", "psi")}
                d["psi"] = at_recall(rows, "psi", tg, [x["psi"] for x in rows])
                d["ms"] = [at_recall(rows, None, tg, [tim[x["psi"]]["mean_ms"][p] for x in rows]) for p in range(npass)]
                d["rob"] = at_recall(rows, None, tg, [robust[f"{lb}|{kind}|{x['psi']:g}"] for x in rows])
                out[(kind, tg, lb)] = d
    if baseline is None:
        baseline = rec["arms"][0]
    lines.append(f"\n| kind | recall | arm | psi | clusters read | rows touched | stored vectors | ms/query (robust mean; this machine) | time / {baseline} (robust [range of per-pass ratios]) | rows / base | clusters / base |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    table = []
    for kind in rec["kinds"]:
        for tg in TARGETS:
            b = out[(kind, tg, baseline)]
            for lb in rec["arms"]:
                d = out[(kind, tg, lb)]
                if d["psi"] is None or b["psi"] is None or None in d["ms"] or None in b["ms"]:
                    lines.append(f"| {kind} | {tg} | {lb} | out of grid | | | | | | | |")
                    table.append(dict(kind=kind, target=tg, arm=lb, ok=False))
                    continue
                rat = [x / y for x, y in zip(d["ms"], b["ms"])]
                med = d["rob"] / b["rob"]
                row = dict(kind=kind, target=tg, arm=lb, ok=True, psi=d["psi"], visited=d["visited"], touched=d["touched"],
                           full_reads=d["full_reads"], groups=d["groups"], ms=d["rob"], ms_passes=d["ms"], ratio=med,
                           ratio_min=min(rat), ratio_max=max(rat), rows_ratio=d["touched"] / b["touched"],
                           clusters_ratio=d["visited"] / b["visited"], vec_ratio=d["full_reads"] / b["full_reads"])
                table.append(row)
                lines.append(f"| {kind} | {tg} | {lb} | {d['psi']:.2f} | {d['visited']:.1f} | {d['touched']:.0f} | "
                             f"{d['full_reads']:.0f} | {row['ms']:.3f} | {med:.3f} [{min(rat):.3f}, {max(rat):.3f}] | "
                             f"{row['rows_ratio']:.3f} | {row['clusters_ratio']:.3f} |")
    return "\n".join(lines), table


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    for s in (b, sub.add_parser("run")):
        s.add_argument("--data", required=True)
        s.add_argument("--pc", type=int, required=True)
        s.add_argument("--seed", type=int, default=0)
        s.add_argument("--tag", default="")
        s.add_argument("--centres", default=None)
        s.add_argument("--rng-state", default=None)
        s.add_argument("--dump-centres", action="store_true")
        s.add_argument("--no-query-sample", action="store_true")
        s.add_argument("--force", action="store_true")
        s.add_argument("--passes", type=int, default=3)
    c = sub.add_parser("counts")
    c.add_argument("idx", nargs="+")
    c.add_argument("--concurrent", action="store_true")
    t = sub.add_parser("time")
    t.add_argument("idx", nargs="+")
    t.add_argument("--passes", type=int, default=3)
    t.add_argument("--out", required=True)
    t.add_argument("--tol", type=float, default=0.05)
    t.add_argument("--max-redo", type=int, default=4)
    t.add_argument("--baseline", default=None)
    s = sub.add_parser("summary")
    s.add_argument("timing")
    s.add_argument("--baseline", default=None)
    a = ap.parse_args()
    if a.cmd == "build":
        build(a)
    elif a.cmd == "counts":
        counts(a.idx, a.concurrent)
    elif a.cmd == "time":
        p = time_arms(a.idx, a.passes, a.out, a.tol, a.max_redo)
        txt, _ = summarise(p, a.baseline)
        print(txt)
    elif a.cmd == "summary":
        txt, _ = summarise(a.timing, a.baseline)
        print(txt)
    elif a.cmd == "run":
        out = build(a)
        me = [sys.executable, os.path.abspath(__file__)]
        subprocess.run(me + ["counts", out], check=True)
        subprocess.run(me + ["time", out, "--passes", str(a.passes), "--out", os.path.basename(out)], check=True)


if __name__ == "__main__":
    main()
