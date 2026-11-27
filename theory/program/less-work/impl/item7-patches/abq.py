# Item 7: the exact modes timed with the arms alternated query by query (A B, then B A, per repeat), which cancels the
# drift that slot-level interleaving leaves on this machine. Ratio of the arm to the library: mean over queries of the
# per-query median time, and the ratio by repeat. Under the timing protocol (re-executes itself).
#   python3 abq.py INDEX DATA KIND MASK [--modes knn10,thr10,thr100] [--nq 1000] [--reps 3]
import argparse, os, sys, time
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("index")
ap.add_argument("data")
ap.add_argument("kind")
ap.add_argument("mask", type=lambda s: int(s, 0))
ap.add_argument("--modes", default="knn10,thr10,thr100")
ap.add_argument("--nq", type=int, default=1000)
ap.add_argument("--reps", type=int, default=3)
a = ap.parse_args()
if os.environ.get("ITEM7_PINNED") != "1":
    env = dict(os.environ, ITEM7_PINNED="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", RAYON_NUM_THREADS="1")
    os.execvpe("flock", ["flock", "/home/user/liminal-data/TIME.lock", "flock", "-x", "/home/user/liminal-data/BUILD.lock",
                         "taskset", "-c", "3", sys.executable] + sys.argv, env)
import pyliminal  # noqa: E402

ix = pyliminal.Index(f"/home/user/liminal-data/idx/{a.index}", core=None, rebuild=False)
q = np.load(f"/home/user/liminal-data/prep/{a.data}/q_{a.kind}.npy").astype(np.float32)[:a.nq]
Q = np.zeros((len(q), ix.dim), np.float32)
Q[:, :q.shape[1]] = q
sc = np.load(f"/home/user/liminal-data/prep/{a.data}/truth_q_{a.kind}.npz")["scores"][:a.nq]
pc = time.perf_counter_ns
for mode in a.modes.split(","):
    call = (lambda i: ix.knn(Q[i], 10)) if mode == "knn10" else (lambda i, r=int(mode[3:]): ix.threshold(Q[i], float(sc[i, r - 1])))
    for i in range(min(100, len(Q))):
        call(i)
    t = np.zeros((a.reps, 2, len(Q)))
    for r in range(a.reps):
        for i in range(len(Q)):
            for k in ((0, 1) if (i + r) % 2 == 0 else (1, 0)):
                pyliminal.set_opts(0 if k == 0 else a.mask)
                s = pc()
                call(i)
                t[r, k, i] = pc() - s
    pyliminal.set_opts(0)
    med = np.median(t, axis=0)
    by = [t[r, 1].mean() / t[r, 0].mean() for r in range(a.reps)]
    print(f"{a.index} {a.kind} {mode} mask {a.mask:#x}: arm / library {med[1].mean() / med[0].mean():.4f} "
          f"(by repeat {', '.join(f'{x:.4f}' for x in by)}); library {med[0].mean() / 1e6:.3f} ms", flush=True)
