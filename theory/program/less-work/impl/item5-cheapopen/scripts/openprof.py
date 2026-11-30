# Item 5 acceptance 7: the opening's lines measured in place, switch off against on (opts::CHEAP_OPEN), with the
# library's own counters (`profile_approx`: Stats::cyc then Stats::cyc2, PROF on) on approximate k-NN at a fixed psi.
# Run under the timing lock on core 3, one thread, with the item-5 build's python:
#   flock /home/user/liminal-data/TIME.lock taskset -c 3 env RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 \
#     /home/user/liminal-data/venv/item5/bin/python -I openprof.py INDEX DATA KIND PSI [NQ] [PASSES] > out.json
# Masks alternate query by query, in an order rotated each pass; per arm the cycles are summed over the passes.
import json
import os
import sys
import time

import numpy as np
import pyliminal

# Stats::cyc indices (crates/liminal/src/v2/q.rs) and Stats::cyc2 at 32 + Q_*
P = dict(ANCHOR=0, CUT=1, BASIS=2, ROT=3, CLSETUP=4, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, FULL=9, INIT=10, PLAN=11,
         SPREAD=12, RUNCL=13, CLUSTER=14, QUERY=15, MERGE=16, COMPACT=17, LVSETUP=18, GPOST=19, C_TABLES=20, C_UNITS=21,
         C_TSURV=22, C_TSMALL=23, ROTLATE=24, ORDER=25, C_SPREADS=26, C_DIRECT=27, C_INDEX=28, C_GROUPS=29, CHOICE=30,
         C_VISITED=31, Q_INTSTEP=32, Q_GLUT=33, Q_NGLUT=34, Q_LVCONST=35)


def main():
    path, data, kind, psi = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
    nq = int(sys.argv[5]) if len(sys.argv) > 5 else 300
    passes = int(sys.argv[6]) if len(sys.argv) > 6 else 3
    # the switch on as the index opens, so it makes the cheap opening's constants; the mask then picks the reader per query
    pyliminal.set_opts(4)
    ix = pyliminal.Index(path, core=None, rebuild=False)
    pyliminal.set_opts(0)
    q = np.load(f"/home/user/liminal-data/prep/{data}/q_{kind}.npy").astype(np.float32)[:nq]
    qp = np.zeros((len(q), ix.dim), np.float32)
    qp[:, :q.shape[1]] = q
    masks = [0, 4]
    cyc = {m: np.zeros(40, np.float64) for m in masks}
    cnt = {m: dict(clusters_open=0.0, groups=0.0, candidates=0.0, enter=None) for m in masks}
    hz = []
    # warm
    for m in masks:
        pyliminal.set_opts(m)
        for i in range(min(50, nq)):
            ix.knn_approx(qp[i], 10, psi)
    for p in range(passes):
        for i in range(nq):
            order = masks if (i + p) % 2 == 0 else masks[::-1]
            for m in order:
                pyliminal.set_opts(m)
                c, h = ix.profile_approx(qp[i], 10, psi)
                cyc[m] += np.array(c, np.float64)
                hz.append(h)
                if p == 0:
                    d = ix.explain_approx(qp[i], 10, psi)
                    cnt[m]["clusters_open"] += d["clusters_open"]
                    cnt[m]["groups"] += d["groups"]
                    e = np.array(d["enter"], float)
                    cnt[m]["enter"] = e if cnt[m]["enter"] is None else cnt[m]["enter"] + e
    pyliminal.set_opts(0)
    out = dict(index=path, data=data, kind=kind, psi=psi, nq=nq, passes=passes, hz=float(np.median(hz)), arms={})
    for m in masks:
        c = cyc[m] / (passes * nq)  # per query
        n = cnt[m]
        op = n["clusters_open"] / nq
        arm = dict(per_query={k: float(c[v]) for k, v in P.items()}, clusters_open=op, groups=n["groups"] / nq,
                   enter=(n["enter"] / nq).tolist())
        per_open = {k: float(c[v]) / max(op, 1e-9) for k, v in P.items() if not k.startswith("C_") and k != "Q_NGLUT"}
        arm["per_open"] = per_open
        out["arms"][str(m)] = arm
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
