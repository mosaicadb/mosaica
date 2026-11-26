# Item 6, step A: what share of an approximate k-NN query goes to scoring the centres and ordering the clusters.
# The library's own counters (`profile_approx`: Stats::cyc, then Stats::cyc2 at 32 + Q_*, PROF on) beside the
# unprofiled time of the same query (`knn_approx`, timed from Python), at given psi values.
# Run under the timing lock on core 3, one thread, with the item-6 build's python (run_prof.sh does this):
#   flock TIME.lock flock -x BUILD.lock taskset -c 3 env RAYON_NUM_THREADS=1 ... \
#     /home/user/liminal-data/venv/item6/bin/python -I prof6.py INDEX DATA KIND PSIS [NQ] [PASSES] [MASK] > out.json
# Per pass and psi, each query is run unprofiled (timed) then profiled; per query the unprofiled time is the median over
# passes, the cycles the mean.
import json
import sys
import time

import numpy as np
import pyliminal

P = dict(ANCHOR=0, CUT=1, BASIS=2, ROT=3, CLSETUP=4, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, FULL=9, INIT=10, PLAN=11,
         SPREAD=12, RUNCL=13, CLUSTER=14, QUERY=15, MERGE=16, COMPACT=17, LVSETUP=18, GPOST=19, C_TABLES=20, C_UNITS=21,
         C_TSURV=22, C_TSMALL=23, ROTLATE=24, ORDER=25, C_SPREADS=26, C_DIRECT=27, C_INDEX=28, C_GROUPS=29, CHOICE=30,
         C_VISITED=31, Q_INTSTEP=32, Q_GLUT=33, Q_NGLUT=34, Q_LVCONST=35, Q_STREAM=36, Q_NSTREAM=37, Q_NCENTRES=38, Q_SIGMA=39)
CNT = ("visited", "direct", "index", "groups", "spreads", "rekeys", "touched", "full_reads", "past_det", "batched")


def main():
    path, data, kind = sys.argv[1], sys.argv[2], sys.argv[3]
    psis = [float(x) for x in sys.argv[4].split(",")]
    nq = int(sys.argv[5]) if len(sys.argv) > 5 else 1000
    passes = int(sys.argv[6]) if len(sys.argv) > 6 else 3
    mask = int(sys.argv[7], 0) if len(sys.argv) > 7 else 0
    pyliminal.set_opts(mask)
    ix = pyliminal.Index(path, core=None, rebuild=False)
    q = np.load(f"/home/user/liminal-data/prep/{data}/q_{kind}.npy").astype(np.float32)[:nq]
    truth = np.load(f"/home/user/liminal-data/prep/{data}/truth_q_{kind}.npz")["ids"][:nq, :10]
    qp = np.zeros((len(q), ix.dim), np.float32)
    qp[:, :q.shape[1]] = q
    for i in range(min(200, nq)):  # warm
        ix.knn_approx(qp[i], 10, 4.5)
    res = {}
    for psi in psis:
        res[psi] = dict(t=np.zeros((passes, nq)), cyc=np.zeros((nq, 40)), hz=[], cnt={c: 0.0 for c in CNT}, rec=0.0)
    for p in range(passes):
        for psi in psis:
            r = res[psi]
            for i in range(nq):
                t0 = time.perf_counter()
                ids = ix.knn_approx(qp[i], 10, psi)
                r["t"][p, i] = time.perf_counter() - t0
                c, h = ix.profile_approx(qp[i], 10, psi)
                r["cyc"][i] += np.array(c[:40], np.float64)
                r["hz"].append(h)
                if p == 0:
                    r["rec"] += len(set(ids.tolist()) & set(truth[i].tolist())) / 10.0
                    d = ix.explain_approx(qp[i], 10, psi)
                    for k in CNT:
                        r["cnt"][k] += float(d.get(k, 0.0))
    out = dict(index=path, data=data, kind=kind, nq=nq, passes=passes, mask=mask, K=ix.clusters, n=ix.dim,
               fingerprint=pyliminal.lib_fingerprint(), rows=[])
    for psi in psis:
        r = res[psi]
        hz = float(np.median(r["hz"]))
        c = r["cyc"].mean(0) / passes  # per query
        tq = np.median(r["t"], axis=0)  # per query, median over passes
        row = dict(psi=psi, recall=r["rec"] / nq, hz=hz, unprof_us_mean=float(tq.mean() * 1e6),
                   unprof_us_median=float(np.median(tq) * 1e6),
                   us={k: float(c[v]) / hz * 1e6 for k, v in P.items() if not (k.startswith("C_") or k.startswith("Q_N"))},
                   counts={k: float(c[v]) for k, v in P.items() if k.startswith("C_") or k.startswith("Q_N")},
                   explain={k: v / nq for k, v in r["cnt"].items()})
        out["rows"].append(row)
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
