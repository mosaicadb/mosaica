#!/usr/bin/env python3
# The less-work measurement harness: build an index with the CURRENT library, count what its approximate k-NN reads,
# time arms against each other interleaved (TIMING.md's protocol, gates/harness), and check exact modes for identity.
# Usage and the arm syntax: README.md beside this file. Every absolute time this writes is THIS MACHINE's; quote ratios
# between arms timed in one session.
#
#   lw.py build  --data laion [--pc by-n|M] [--groups by-n|by-k8|G] [--seed S] [--name NAME] [--cli PATH]
#   lw.py counts ARM [ARM ...]
#   lw.py time   ARM [ARM ...] --out NAME [--passes 5] [--kinds text] [--psis auto|all|4,4.5] [--nq 1000]
#   lw.py exact  ARM [ARM ...] --out NAME [--passes 5] [--nq 200]
#   lw.py summary NAME
#
# ARM = [LABEL=]INDEX[+MASK][@PYTHON]: INDEX a directory or a name under IDX; MASK the pyliminal.set_opts mask (an
# integer, or bit names of liminal::v2::opts joined by ','); PYTHON the interpreter whose pyliminal runs the arm (default
# this one). counts / time / exact re-execute themselves under `flock TIME.lock taskset -c 3` with one thread.
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *[".."] * 5))
DATA = "/home/user/liminal-data"
PREP = f"{DATA}/prep"
IDX = f"{DATA}/idx"
OUTD = f"{DATA}/bench"
COUNTS_DIR = f"{OUTD}/counts"
TIMINGS = f"{OUTD}/timings"
TIME_LOCK = f"{DATA}/TIME.lock"
BUILD_LOCK = f"{DATA}/BUILD.lock"  # builds hold it exclusive one at a time (impl CONVENTIONS: /home/user/liminal-data/heavy); time, exact and counts take it too, so they run on a quiet machine
CLI = f"{REPO}/target/release/liminal"
FIT = f"{REPO}/crates/liminal/tools/fit.py"
WORKER = os.path.join(HERE, "worker.py")
K = 10
TARGETS = [0.9, 0.95, 0.99]
GRID = [2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0]
UP = [10.0, 12.0, 16.0, 24.0, 32.0]
DOWN = [1.5, 1.0, 0.5, 0.0]
# bit 1 was ONE_PRICE_STOP (item 4) until the stop came to run by an index's stored calibration; it is now ONE_PRICE_OFF
# (today's stop even where a calibration is active), for timing both readers on one opened index
BITS = dict(MEASURE_PRICED=1 << 0, ONE_PRICE_OFF=1 << 1, CHEAP_OPEN=1 << 2, ROUTING_LEVEL=1 << 3, MEASURE_SHARE=1 << 8, HEAP_STREAM=1 << 9,
            RCP_OFF=1 << 10, CUT_AGAIN=1 << 11, CAND_ALLOC=1 << 12)  # RCP_OFF: item 7's measurement build only (since removed)
ONE_THREAD = dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", RAYON_NUM_THREADS="1")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# the run's query k, visible set and truth (counts / time `--k`, `--vis`, `--truth`, added for filt2): every arm's
# queries ask for k items under the visible set (a .npy of entity ids; `{kind}` in a path is the query kind), and
# counts take recall@k against the truth file (a .npy of ids, one row a query, at least k each). Defaults: k 10, no
# visible set, the prep's truth (as before; cache names unchanged).
RUN = dict(k=K, vis=None, truth=None)


def run_args(kind, truth=False):
    """The worker's extra arguments for this run and kind (none when the run is the default)."""
    d = {}
    if RUN["k"] != K:
        d["k"] = RUN["k"]
    if RUN["vis"]:
        d["vis"] = RUN["vis"].replace("{kind}", kind)
    if truth and RUN["truth"]:
        d["truth"] = RUN["truth"].replace("{kind}", kind)
    return d


def run_tag(kind):
    d = run_args(kind, True)
    return "" if not d else "__r" + hashlib.sha1(repr(sorted(d.items())).encode()).hexdigest()[:8]


def set_run(a):
    RUN.update(k=a.k, vis=a.vis, truth=a.truth)
    if (a.k != K or a.vis) and not a.truth:
        sys.exit("--k other than 10 or --vis needs --truth (the queries' true ids under that k and visible set)")


def pin_and_lock():
    """Re-execute under the timing lock, on core 3, one thread (counts, time and exact)."""
    if os.environ.get("LW_PINNED") == "1":
        return
    env = dict(os.environ, LW_PINNED="1", **ONE_THREAD)
    quiet = len(sys.argv) > 1 and sys.argv[1] in ("time", "exact", "counts")  # counts: an index's first open times its cost constants
    log(f"taking {TIME_LOCK} (waits while another timing or counting run holds it)"
        + (f", then {BUILD_LOCK} exclusive (waits for running builds; holds new ones off)" if quiet else "") + ", then core 3")
    pre = ["flock", TIME_LOCK] + (["flock", "-x", BUILD_LOCK] if quiet else [])
    os.execvpe("flock", pre + ["taskset", "-c", "3", sys.executable] + sys.argv, env)


# ---------------------------------------------------------------- build
def build(a):
    name = a.name or f"{a.data}_pc{a.pc}" + (f"_g{a.groups}" if a.groups != "by-n" else "") + f"_s{a.seed}"
    out = os.path.join(IDX, name)
    if os.path.exists(os.path.join(out, "build.json")) and not a.force:
        log("exists:", out)
        return out
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists without build.json (a failed or running build?); pass --force to replace it")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    nt = str(a.threads)
    env = dict(os.environ, OPENBLAS_NUM_THREADS=nt, OMP_NUM_THREADS=nt, MKL_NUM_THREADS=nt, RAYON_NUM_THREADS=nt)
    corpus = os.path.join(PREP, a.data, "corpus.npy")
    subprocess.run(["flock", TIME_LOCK, "true"])  # a timing run waiting for BUILD.lock goes first (see heavy)
    args = ["flock", BUILD_LOCK, "taskset", "-c", a.cores, sys.executable, "-I", a.fit, corpus, out, "--metric", "angular", "--basis", "dual",
            "--per-cluster", str(a.pc), "--groups", str(a.groups), "--seed", str(1000 + a.seed)]
    # LAION's out-of-distribution text queries shape the dual basis through a training sample, as the gates did
    qs = os.path.join(PREP, a.data, "qtrain_text.npy")
    use_qs = a.data.startswith("laion") and not a.no_query_sample
    if use_qs:
        args += ["--query-sample", qs]
    args += a.fit_args
    log("fit:", " ".join(args))
    t0 = time.time()
    with open(os.path.join(out, "fit.log"), "w") as fh:
        r = subprocess.run(args, env=env, stdout=fh, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f"fit failed: {out}/fit.log")
    fit_s = time.time() - t0
    t0 = time.time()
    log("encode:", a.cli, "--v2 --index", out, "--rebuild")
    with open(os.path.join(out, "rebuild.log"), "w") as fh:
        subprocess.run(["flock", TIME_LOCK, "true"])
        r = subprocess.run(["flock", BUILD_LOCK, "taskset", "-c", a.cores, a.cli, "--v2", "--index", out, "--rebuild"], env=env, stdout=fh,
                           stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f"rebuild failed: {out}/rebuild.log")
    enc_s = time.time() - t0
    xs = os.path.join(out, "Xs.npy")
    xs_bytes = os.path.getsize(xs) if os.path.exists(xs) else 0
    if not a.keep_xs and xs_bytes:  # the encoded index holds its own copy of the vectors (gates/harness checked)
        os.remove(xs)
    fm = json.load(open(os.path.join(out, "meta.json")))
    enc = 0
    for root, _, files in os.walk(os.path.join(out, "encoded")):
        enc += sum(os.path.getsize(os.path.join(root, f)) for f in files)
    lib = json.load(open(os.path.join(out, "encoded", "index.json"))).get("lib")  # the encoding build's fingerprint
    info = dict(data=a.data, lib=lib, pc=a.pc, groups=a.groups, seed=a.seed, fit_seed=1000 + a.seed, K=fm["K"], G=fm["G"], N=fm["N"],
                n=fm["n"], query_sample=qs if use_qs else None, fit_args=a.fit_args, cli=a.cli, fit=a.fit,
                git=subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
                fit_s=round(fit_s, 1), encode_s=round(enc_s, 1), index_bytes=enc, xs_bytes_removed=xs_bytes if not a.keep_xs else 0,
                note=f"times: this machine, build on cores {a.cores} with {nt} threads")
    json.dump(info, open(os.path.join(out, "build.json"), "w"), indent=1)
    log("built", out, json.dumps({k: info[k] for k in ("K", "G", "N", "n", "fit_s", "encode_s")}))
    return out


# ---------------------------------------------------------------- arms and workers
class Arm:
    def __init__(self, spec):
        self.spec = spec
        label = None
        if "=" in spec.split("+")[0].split("@")[0]:
            label, spec = spec.split("=", 1)
        self.python = sys.executable
        if "@" in spec:
            spec, self.python = spec.split("@", 1)
        # a grid of its own for this arm's psi (counts and `time --psis auto`): `#a:b:step` or `#x,y,z`; the one-price
        # stop's psi is its dial gamma, on another scale than today's psi (item 4)
        # one-price settings of its own (Index.set_one_price): `%kappa=16,m=8,f=1.0` (item 4)
        self.op = None
        if "%" in spec:
            spec, o = spec.split("%", 1)
            self.op = {k: (int(v) if k == "m" else v if k == "cal" else float(v)) for k, v in (x.split("=") for x in o.split(","))}
        self.grid = None
        if "#" in spec:
            spec, g = spec.split("#", 1)
            if ":" in g:
                lo, hi, st = (float(x) for x in g.split(":"))
                self.grid = [round(lo + i * st, 6) for i in range(int(round((hi - lo) / st)) + 1)]
            else:
                self.grid = [float(x) for x in g.split(",")]
        self.mask = 0
        if "+" in spec:
            spec, m = spec.split("+", 1)
            self.mask = int(m, 0) if m[:1].isdigit() else sum(BITS[x] for x in m.split(","))
        self.path = spec if os.path.isdir(spec) else os.path.join(IDX, spec)
        if not os.path.isdir(self.path):
            sys.exit(f"no index {self.path}")
        self.index = os.path.basename(os.path.normpath(self.path))
        self.label = label or (self.index + (f"+{self.mask}" if self.mask else "") + ("%" + ",".join(f"{k}={v}" for k, v in self.op.items()) if self.op else "") +
                               ("" if self.python == sys.executable else "@" + self.python.split("/venv/")[-1].split("/")[0]))
        b = os.path.join(self.path, "build.json")
        self.data = json.load(open(b))["data"] if os.path.exists(b) else None

    def desc(self):
        return dict(label=self.label, path=self.path, mask=self.mask, python=self.python, data=self.data,
                    **({"grid": self.grid} if self.grid else {}), **({"op": self.op} if self.op else {}))


class Worker:
    def __init__(self, python):
        os.makedirs(OUTD, exist_ok=True)
        self.err = open(os.path.join(OUTD, f"worker-{os.getpid()}-{len(WORKERS)}.log"), "a")
        self.p = subprocess.Popen([python, "-I", WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
                                  text=True, bufsize=1)
        self.hello = self("hello")

    def __call__(self, cmd, **kw):
        self.p.stdin.write(json.dumps(dict(cmd=cmd, **kw)) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            sys.exit(f"worker died on {cmd}; see {self.err.name}")
        r = json.loads(line)
        if not r.pop("ok"):
            sys.exit(f"worker error on {cmd} {kw.get('path', '')}: {r['error']} (log {self.err.name})")
        return r

    def close(self):
        try:
            self.p.stdin.write(json.dumps(dict(cmd="quit")) + "\n")
            self.p.stdin.close()
            self.p.wait(30)
        except Exception:
            self.p.kill()


WORKERS = {}


def setup(arms):
    """One worker per interpreter; every arm's index opened in its worker (rebuild=False)."""
    labels = [a.label for a in arms]
    for a in arms:
        while labels.count(a.label) > 1:  # the same arm twice (a noise run): label them apart
            i = labels.index(a.label, labels.index(a.label) + 1)
            labels[i] += "'"
            arms[i].label = labels[i]
    data = {a.data for a in arms}
    if len(data) != 1 or None in data:
        sys.exit(f"arms must be of one dataset with build.json ({data})")
    for a in arms:
        if a.python not in WORKERS:
            WORKERS[a.python] = Worker(a.python)
            log("worker", WORKERS[a.python].hello)
        a.w = WORKERS[a.python]
        a.fp = a.w.hello["fingerprint"]
        a.info = a.w("open", path=a.path)
        log(f"arm {a.label}: {a.path} mask {a.mask} fingerprint {a.fp} (open {a.info['open_s']:.1f}s)" + (f" grid {a.grid}" if a.grid else ""))
    return data.pop()


def kinds_of(data):
    return sorted(json.load(open(os.path.join(PREP, data, "meta.json")))["kinds"])


# ---------------------------------------------------------------- counts
def counts_of(a, kind, nq=1000, force=False):
    os.makedirs(COUNTS_DIR, exist_ok=True)
    import hashlib
    gtag = ("" if not a.grid else "__g" + hashlib.sha1(repr(a.grid).encode()).hexdigest()[:8]) + \
           ("" if not a.op else "__o" + hashlib.sha1(repr(sorted(a.op.items())).encode()).hexdigest()[:8])
    path = os.path.join(COUNTS_DIR, f"{a.index}__m{a.mask}__{a.fp}__{kind}{gtag}{run_tag(kind)}.json")
    if os.path.exists(path) and not force:
        c = json.load(open(path))
        if c.get("nq") == nq:
            return c
    t = time.time()
    r = a.w("counts", path=a.path, mask=a.mask, op=a.op, data=a.data, kind=kind, nq=nq, grid=a.grid or GRID, up=[] if a.grid else UP,
            down=[] if a.grid else DOWN, **run_args(kind, True))
    c = dict(index=a.path, mask=a.mask, fingerprint=a.fp, python=a.python, kind=kind, nq=r["nq"], rows=r["rows"],
             measured_costs=a.info["measured_costs"], K=a.info["clusters"], N=a.info["n"], s=round(time.time() - t, 1))
    json.dump(c, open(path, "w"), indent=1)
    for row in c["rows"]:
        log(f"{a.label} {kind} psi {row['psi']:g}: recall {row['recall']:.4f} visited {row['visited']:.1f} direct "
            f"{row['direct']:.1f} index {row['index']:.1f} groups {row['groups']:.1f} cand {row.get('candidates', float('nan')):.0f} "
            f"touched {row['touched']:.0f} full {row['full_reads']:.0f}")
    return c


def cmd_counts(a):
    pin_and_lock()
    set_run(a)
    arms = [Arm(s) for s in a.arms]
    data = setup(arms)
    kinds = a.kinds.split(",") if a.kinds else kinds_of(data)
    md = []
    for arm in arms:
        for kind in kinds:
            c = counts_of(arm, kind, a.nq, a.force)
            md.append(counts_table(arm.label, kind, c))
    print("\n\n".join(md))
    for w in WORKERS.values():
        w.close()


COLS = ["psi", "recall", "visited", "direct", "index", "groups", "spreads", "candidates", "touched", "past_det", "full_reads"]


def counts_table(label, kind, c):
    lines = [f"### {label}, {kind} ({c['nq']} queries)", "", "| " + " | ".join(COLS) + " | rows entering each level |",
             "|" + "---|" * (len(COLS) + 1)]
    for r in c["rows"]:
        lines.append("| " + " | ".join(f"{r.get(k, float('nan')):.4f}" if k == "recall" else f"{r.get(k, float('nan')):.1f}" for k in COLS)
                     + " | " + " / ".join(f"{x:.0f}" for x in r.get("enter", [])) + " |")
    lines.append("")
    for tg in TARGETS:
        d = {k: at_recall(c["rows"], k, tg) for k in COLS[2:] + ["psi"]}
        if d["psi"] is None:
            lines.append(f"- recall {tg}: outside the grid")
        else:
            lines.append(f"- recall {tg}: psi {d['psi']:.2f}, " + ", ".join(f"{k} {d[k]:.1f}" for k in COLS[2:] if d[k] is not None))
    return "\n".join(lines)


# ---------------------------------------------------------------- interpolation
def at_recall(rows, key, target, values=None):
    """`key` (or `values`, one per row) at mean recall `target`: between the psi grid points that bracket it, linear in
    recall, geometric in the quantity (gates/harness/TIMING.md); None outside the grid."""
    r = [x["recall"] for x in rows]
    v = [x.get(key, float("nan")) for x in rows] if values is None else list(values)
    import math
    for j in range(len(r) - 1):
        if r[j] <= target <= r[j + 1] and r[j + 1] > r[j]:
            f = (target - r[j]) / (r[j + 1] - r[j])
            lo, hi = max(v[j], 1e-12), max(v[j + 1], 1e-12)
            if math.isnan(lo) or math.isnan(hi):
                return None
            return math.exp(math.log(lo) + f * (math.log(hi) - math.log(lo)))
    return None


def bracket(rows, targets):
    """The grid points that bracket each target (the first rising pair, as at_recall takes)."""
    out = set()
    for tg in targets:
        for j in range(len(rows) - 1):
            if rows[j]["recall"] <= tg <= rows[j + 1]["recall"] and rows[j + 1]["recall"] > rows[j]["recall"]:
                out |= {rows[j]["psi"], rows[j + 1]["psi"]}
                break
    return out


# ---------------------------------------------------------------- calibration (gates/harness/run_lib.py's)
class Calib:
    """A fixed single-thread workload timed before and after each pass: compute (40 f32 products 256x512 by 512x512, in
    cache) and memory (two sums over 256 MB); the minimum of 7 repetitions each, ms. `probe`: a short compute reading
    after every psi of a pass."""

    def __init__(self):
        import numpy as np
        rng = np.random.default_rng(0)
        self.A = rng.standard_normal((256, 512), dtype=np.float32)
        self.B = rng.standard_normal((512, 512), dtype=np.float32)
        self.M = rng.standard_normal(64 * 1024 * 1024, dtype=np.float32)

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
        return dict(comp_ms=min(comp) * 1e3, mem_ms=min(mem) * 1e3)

    def probe(self):
        r = []
        for _ in range(3):
            t = time.perf_counter()
            for _ in range(20):
                self.A @ self.B
            r.append(time.perf_counter() - t)
        return min(r) * 1e3


def moved(c0, c1):
    return max(abs(c1["comp_ms"] / c0["comp_ms"] - 1), abs(c1["mem_ms"] / c0["mem_ms"] - 1))


def page_in(paths):
    for p in sorted(set(paths)):
        t0, nb = time.time(), 0
        for root, _, files in os.walk(os.path.join(p, "encoded")):
            for f in files:
                with open(os.path.join(root, f), "rb") as fh:
                    while True:
                        b = fh.read(1 << 24)
                        if not b:
                            break
                        nb += len(b)
        log(f"read {nb / 1e9:.2f} GB of {os.path.basename(p)} into the page cache in {time.time() - t0:.0f}s")


def run_passes(arms, slots, passes, tol, max_redo, warm):
    """slots: [(group, [(key, command kwargs)])]: per pass, each group's warm-up on every arm, then each slot of every
    arm in a rotated order. Returns (per-key list of per-pass ns arrays, pass records, discarded)."""
    import numpy as np
    cal = Calib()
    cal.run()
    ref = cal.run()
    store, kept, disc = {}, [], []
    done = tries = 0
    labels = [a.label for a in arms]
    by = {a.label: a for a in arms}
    while done < passes and tries < passes + max_redo:
        tries += 1
        order = labels[done % len(labels):] + labels[:done % len(labels)]
        c0 = cal.run()
        t0 = time.time()
        res, probes = {}, []
        for group, items in slots:
            for lb in order:
                a = by[lb]
                a.w("warm", path=a.path, mask=a.mask, op=a.op, data=a.data, **warm(group))
            for key, kw in items:
                kw = dict(kw)
                only = kw.pop("_arms", None)
                for lb in order:
                    if only is not None and lb not in only:
                        continue
                    a = by[lb]
                    res[(lb,) + key] = np.array(a.w("slot", path=a.path, mask=a.mask, op=a.op, data=a.data, **kw)["ns"], np.int64)
                probes.append(cal.probe())
        c1 = cal.run()
        mv, drift = moved(c0, c1), moved(ref, c1)
        pas = dict(order=order, calib_before=c0, calib_after=c1, moved=mv, from_ref=drift, s=time.time() - t0,
                   probe_spread=max(probes) / min(probes) - 1, load1=os.getloadavg()[0], ok=mv <= tol)
        log(f"pass {done + 1} (try {tries}): {pas['s']:.0f}s, calibration moved {mv * 100:.1f}% ({drift * 100:.1f}% from "
            f"the reference); probes within the pass spread {pas['probe_spread'] * 100:.1f}%" + ("" if pas["ok"] else ": DISCARDED"))
        if pas["ok"]:
            done += 1
            kept.append(pas)
            for k, v in res.items():
                store.setdefault(k, []).append(v)
        else:
            disc.append(pas)
    return store, kept, disc, ref


# ---------------------------------------------------------------- time
def cmd_time(a):
    pin_and_lock()
    set_run(a)
    import numpy as np
    arms = [Arm(s) for s in a.arms]
    data = setup(arms)
    kinds = a.kinds.split(",") if a.kinds else kinds_of(data)
    cnt = {(arm.label, k): counts_of(arm, k) for arm in arms for k in kinds}
    psis, own = {}, {}
    for k in kinds:
        if a.psis == "auto":
            # each arm timed at its own bracketing grid points (an arm with a grid of its own is on another scale)
            own[k] = {arm.label: bracket(cnt[(arm.label, k)]["rows"], TARGETS) for arm in arms}
            s = set()
            for arm in arms:
                s |= bracket(cnt[(arm.label, k)]["rows"], TARGETS)
        elif a.psis == "all":
            s = set.intersection(*[{r["psi"] for r in cnt[(arm.label, k)]["rows"]} for arm in arms])
        else:
            s = {float(x) for x in a.psis.split(",")}
        psis[k] = sorted(s)
        log(f"{k}: timing psi {psis[k]}")
    page_in([arm.path for arm in arms])
    slots = [(k, [((k, p), dict(kind=k, mode="approx", psi=p, nq=a.nq, **run_args(k),
                                **({"_arms": [lb for lb, s in own[k].items() if p in s]} if k in own else {})))
                  for p in psis[k]]) for k in kinds]
    store, kept, disc, ref = run_passes(arms, slots, a.passes, a.tol, a.max_redo,
                                        lambda k: dict(kind=k, mode="approx", psi=4.5, n=200, **run_args(k)))
    rec = dict(name=a.out, cmd="time", argv=sys.argv, run=dict(RUN), arms=[arm.desc() | dict(fingerprint=arm.fp) for arm in arms], data=data,
               kinds=kinds, psis={k: v for k, v in psis.items()}, nq=a.nq, passes=kept, discarded=disc, calib_ref=ref, tol=a.tol,
               complete=len(kept) >= a.passes,
               counts={f"{arm.label}|{k}": cnt[(arm.label, k)]["rows"] for arm in arms for k in kinds},
               design="slot-interleaved: per kind, warm-up of every arm, then per psi one slot (nq queries) of every arm, "
                      "the arm order rotated each pass",
               note="absolute times: this machine (shared 4-core VM), one thread pinned to core 3")
    save(a.out, rec, store)
    for w in WORKERS.values():
        w.close()
    print(summary(a.out))


def save(name, rec, store):
    import numpy as np
    os.makedirs(TIMINGS, exist_ok=True)
    json.dump(rec, open(os.path.join(TIMINGS, name + ".json"), "w"), indent=1)
    np.savez_compressed(os.path.join(TIMINGS, name + "_perq.npz"),
                        **{"|".join(str(x) for x in k): np.stack(v) for k, v in store.items()})
    log("saved", os.path.join(TIMINGS, name + ".json"))


def load(name):
    import numpy as np
    p = name if name.endswith(".json") else os.path.join(TIMINGS, name + ".json")
    rec = json.load(open(p))
    z = np.load(p.replace(".json", "_perq.npz"))
    return rec, {k: z[k] for k in z.files}


def summary(name):
    rec, z = load(name)
    return (summary_time if rec["cmd"] == "time" else summary_exact)(rec, z)


def summary_time(rec, z):
    """Per kind and target: each arm's psi and counts at the target, its robust-mean time, and the ratio to arm 0
    with the range over passes of the within-pass ratio of plain means."""
    import numpy as np
    labels = [x["label"] for x in rec["arms"]]
    base = labels[0]
    np_ = len(rec["passes"])
    lines = [f"# {rec['name']}: {rec['data']}, {np_} passes kept, {len(rec['discarded'])} discarded "
             f"(calibration tolerance {rec['tol'] * 100:.0f}%), {rec['nq']} queries a slot. Times: this machine, one thread, core 3.",
             "", f"| kind | recall | arm | psi | visited | direct | index | groups | candidates | touched | full | ms (robust) "
                 f"| time / {base} [per-pass range] | touched / base | visited / base |", "|" + "---|" * 15]
    out = []
    for kind in rec["kinds"]:
        for tg in TARGETS:
            res = {}
            for lb in labels:
                rows = rec["counts"][f"{lb}|{kind}"]
                timed = [r for r in rows if f"{lb}|{kind}|{r['psi']:g}" in z or f"{lb}|{kind}|{r['psi']}" in z]
                key = lambda r: f"{lb}|{kind}|{r['psi']}" if f"{lb}|{kind}|{r['psi']}" in z else f"{lb}|{kind}|{r['psi']:g}"
                d = {k: at_recall(rows, k, tg) for k in ("visited", "direct", "index", "groups", "candidates", "touched", "full_reads")}
                d["psi"] = at_recall(rows, None, tg, [r["psi"] + 1e-9 for r in rows])
                rob = [float(np.median(z[key(r)], axis=0).mean() / 1e6) for r in timed]
                d["rob"] = at_recall(timed, None, tg, rob) if timed else None
                d["ms"] = [at_recall(timed, None, tg, [float(z[key(r)][p].mean() / 1e6) for r in timed]) if timed else None
                           for p in range(np_)]
                res[lb] = d
            b = res[base]
            for lb in labels:
                d = res[lb]
                if d["rob"] is None or b["rob"] is None or None in d["ms"] or None in b["ms"]:
                    lines.append(f"| {kind} | {tg} | {lb} | not timed at a bracket | | | | | | | | | | | |")
                    out.append(dict(kind=kind, target=tg, arm=lb, ok=False))
                    continue
                rat = [x / y for x, y in zip(d["ms"], b["ms"])]
                r = d["rob"] / b["rob"]
                f = lambda x, n=1: "" if x is None else f"{x:.{n}f}"
                lines.append(f"| {kind} | {tg} | {lb} | {f(d['psi'], 2)} | {f(d['visited'])} | {f(d['direct'])} | {f(d['index'])} | "
                             f"{f(d['groups'])} | {f(d['candidates'], 0)} | {f(d['touched'], 0)} | {f(d['full_reads'], 0)} | "
                             f"{d['rob']:.4f} | {r:.3f} [{min(rat):.3f}, {max(rat):.3f}] | "
                             f"{f(d['touched'] / b['touched'] if d['touched'] and b['touched'] else None, 3)} | "
                             f"{f(d['visited'] / b['visited'] if d['visited'] and b['visited'] else None, 3)} |")
                out.append(dict(kind=kind, target=tg, arm=lb, ok=True, ratio=r, lo=min(rat), hi=max(rat), ms=d["rob"]))
    json.dump(out, open(os.path.join(TIMINGS, rec["name"] + "_summary.json"), "w"), indent=1)
    txt = "\n".join(lines)
    open(os.path.join(TIMINGS, rec["name"] + "_summary.md"), "w").write(txt + "\n")
    return txt


# ---------------------------------------------------------------- exact
MODES = {"knn10": dict(mode="knn", k=10), "knn100": dict(mode="knn", k=100), "thr10": dict(mode="threshold", trank=10),
         "thr100": dict(mode="threshold", trank=100)}


def cmd_exact(a):
    pin_and_lock()
    import numpy as np
    arms = [Arm(s) for s in a.arms]
    data = setup(arms)
    kinds = a.kinds.split(",") if a.kinds else kinds_of(data)
    modes = a.modes.split(",")
    ident = {}
    checks = [(m, MODES[m]) for m in modes] + [(f"approx{p:g}", dict(mode="approx", psi=p)) for p in
                                               ([float(x) for x in a.approx_psi.split(",")] if a.approx_psi else [])]
    for kind in kinds:
        for m, kw in checks:
            ans = [arm.w("answers", path=arm.path, mask=arm.mask, op=arm.op, data=data, kind=kind, nq=a.nq, **kw)["ids"] for arm in arms]
            for arm, x in zip(arms[1:], ans[1:]):
                same = sum(u == v for u, v in zip(ans[0], x))
                ident[f"{arm.label}|{kind}|{m}"] = dict(same=same, of=len(x))
                log(f"identity {arm.label} vs {arms[0].label}, {kind} {m}: {same}/{len(x)} queries identical"
                    + ("" if same == len(x) else "  <-- DIFFERENT"))
    page_in([arm.path for arm in arms])
    slots = [(kind, [((kind, m), dict(kind=kind, nq=a.nq, **MODES[m])) for m in modes]) for kind in kinds]
    store, kept, disc, ref = run_passes(arms, slots, a.passes, a.tol, a.max_redo,
                                        lambda k: dict(kind=k, mode="knn", n=50))
    rec = dict(name=a.out, cmd="exact", argv=sys.argv, arms=[arm.desc() | dict(fingerprint=arm.fp) for arm in arms], data=data,
               kinds=kinds, modes=modes, nq=a.nq, identity=ident, passes=kept, discarded=disc, calib_ref=ref, tol=a.tol,
               note="absolute times: this machine, one thread pinned to core 3")
    save(a.out, rec, store)
    for w in WORKERS.values():
        w.close()
    print(summary(a.out))


def summary_exact(rec, z):
    import numpy as np
    labels = [x["label"] for x in rec["arms"]]
    base = labels[0]
    lines = [f"# {rec['name']}: exact modes, {rec['data']}, {len(rec['passes'])} passes kept, {rec['nq']} queries a slot",
             "", "Identity with " + base + ": " + (", ".join(f"{k} {v['same']}/{v['of']}" for k, v in rec["identity"].items()) or "(one arm)"),
             "", f"| kind | mode | arm | ms (robust) | time / {base} [per-pass range] |", "|---|---|---|---|---|"]
    for kind in rec["kinds"]:
        for m in rec["modes"]:
            b = z[f"{base}|{kind}|{m}"]
            for lb in labels:
                x = z[f"{lb}|{kind}|{m}"]
                rob, rb = np.median(x, axis=0).mean(), np.median(b, axis=0).mean()
                rat = x.mean(axis=1) / b.mean(axis=1)
                lines.append(f"| {kind} | {m} | {lb} | {rob / 1e6:.4f} | {rob / rb:.3f} [{rat.min():.3f}, {rat.max():.3f}] |")
    txt = "\n".join(lines)
    open(os.path.join(TIMINGS, rec["name"] + "_summary.md"), "w").write(txt + "\n")
    return txt


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--data", required=True, choices=["glove", "yahoo", "laion", "laion3m", "laion5m"],
                   help="a directory under prep/ (laion3m / laion5m: impl/item2-groups/prep_laion_parts.py)")
    b.add_argument("--pc", default="by-n", help="fit.py --per-cluster (by-n or rows)")
    b.add_argument("--groups", default="by-n", help="fit.py --groups (by-n, by-k8 or G)")
    b.add_argument("--seed", type=int, default=0, help="build seed S (fit.py --seed 1000+S, as the gates)")
    b.add_argument("--name", default=None, help="index name under " + IDX)
    b.add_argument("--cli", default=CLI, help="the liminal CLI that encodes (your own build's target/release/liminal)")
    b.add_argument("--fit", default=FIT, help="fit.py to run (your own checkout's)")
    b.add_argument("--cores", default="0-2")
    b.add_argument("--threads", type=int, default=3)
    b.add_argument("--no-query-sample", action="store_true")
    b.add_argument("--keep-xs", action="store_true")
    b.add_argument("--force", action="store_true")
    b.add_argument("fit_args", nargs="*", help="further fit.py arguments, after --")
    for nm in ("counts", "time", "exact"):
        s = sub.add_parser(nm)
        s.add_argument("arms", nargs="+")
        s.add_argument("--kinds", default=None)
        if nm == "counts":
            s.add_argument("--nq", type=int, default=1000)
            s.add_argument("--force", action="store_true")
        else:
            s.add_argument("--out", required=True)
            s.add_argument("--passes", type=int, default=5)
            s.add_argument("--tol", type=float, default=0.05)
            s.add_argument("--max-redo", type=int, default=4)
        if nm in ("counts", "time"):
            s.add_argument("--k", type=int, default=K, help="the queries' k (default 10)")
            s.add_argument("--vis", default=None, help="a visible set: .npy of entity ids ({kind}: the query kind)")
            s.add_argument("--truth", default=None, help="true ids under --k / --vis: .npy, one row a query ({kind}: the query kind)")
        if nm == "time":
            s.add_argument("--nq", type=int, default=1000)
            s.add_argument("--psis", default="auto", help="auto (the grid points bracketing 0.9/0.95/0.99 for any arm), all, or a list")
        if nm == "exact":
            s.add_argument("--nq", type=int, default=200)
            s.add_argument("--modes", default="knn10,thr10,thr100")
            s.add_argument("--approx-psi", default="", help="also compare knn_approx ids at these psi")
    s = sub.add_parser("summary")
    s.add_argument("name")
    a = ap.parse_args()
    if a.cmd == "build":
        build(a)
    elif a.cmd == "counts":
        cmd_counts(a)
    elif a.cmd == "time":
        cmd_time(a)
    elif a.cmd == "exact":
        cmd_exact(a)
    else:
        print(summary(a.name))


if __name__ == "__main__":
    main()
