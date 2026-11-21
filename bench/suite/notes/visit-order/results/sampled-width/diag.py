# diag.py INDEX PREP PSIS: per psi, means over the queries of full_reads, touched, and the phases' microseconds
import sys
import numpy as np
import vexact_py
idx, prep, psis = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
x = vexact_py.Index(idx, core=11)
Q = np.load(f"{prep}/queries.npy").astype(np.float32)
q0 = np.zeros(x.dim, np.float32)
P = dict(CLSETUP=4, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, FULL=9, INIT=10, PLAN=11, SPREAD=12, RUNCL=13, QUERY=15, COMPACT=17, LVSETUP=18, ORDER=25, CHOICE=30)
for psi in psis:
    fr, tc, cyc = [], [], []
    for rep in range(3):
        for q in Q:
            qq = q0.copy(); qq[: len(q)] = q
            e = x.explain_approx(qq, 10, psi)
            fr.append(e["full_reads"]); tc.append(e["touched"])
            c, cps = x.profile_approx(qq, 10, psi)
            cyc.append(np.array(c, float) / cps * 1e6)
    m = np.median(np.array(cyc), axis=0)
    print(f"psi {psi}: full_reads {np.mean(fr):.0f} touched {np.mean(tc):.0f} | " + " ".join(f"{k} {m[v]:.0f}" for k, v in P.items()) + " (us, medians)")
