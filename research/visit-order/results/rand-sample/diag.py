# diag.py INDEX PREP PSIS [LEVEL_PSI | oC]: per psi, the means over the queries (100 x 3) of the stored vectors read,
# the rows past the deterministic levels and the rows sampled (when the build reports them), and of each phase's
# microseconds (Stats::cyc; SAMPLE = Stats::sample_cyc, outside every phase, when the build reports it), with the
# median of the whole query. LEVEL_PSI a constant; oC: max(0, psi - C).
import sys
import numpy as np
import vexact_py
idx, prep, psis = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
arg = sys.argv[4] if len(sys.argv) > 4 else None
x = vexact_py.Index(idx, core=11)
Q = np.load(f"{prep}/queries.npy").astype(np.float32)
q0 = np.zeros(x.dim, np.float32)
P = dict(PLAN=11, SPREAD=12, ORDER=25, CHOICE=30, ROT=3, ROTLATE=24, CLSETUP=4, INIT=10, LVSETUP=18, TABLES=5, REPACK=6, DECODE=7, BOUNDS=8, COMPACT=17, FULL=9, RUNCL=13, SAMPLE=32, QUERY=15)
for psi in psis:
    lp = {} if arg is None else dict(level_psi=max(0.0, psi - float(arg[1:])) if arg.startswith("o") else float(arg))
    fr, pd, sm, cyc = [], [], [], []
    for rep in range(3):
        for q in Q:
            qq = q0.copy(); qq[: len(q)] = q
            e = x.explain_approx(qq, 10, psi, **lp)
            fr.append(e["full_reads"]); pd.append(e.get("past_det", np.nan)); sm.append(e.get("sampled", np.nan))
            c, cps = x.profile_approx(qq, 10, psi, **lp)
            c = list(c) + [0] * (33 - len(c))
            cyc.append(np.array(c, float) / cps * 1e6)
    c = np.array(cyc)
    print(f"psi {psi} {lp}: stored {np.mean(fr):.0f} past_det {np.mean(pd):.0f} sampled {np.mean(sm):.0f} | means (us): "
          + " ".join(f"{k} {c[:, v].mean():.0f}" for k, v in P.items()) + f" | QUERY median {np.median(c[:, 15]):.0f}", flush=True)
