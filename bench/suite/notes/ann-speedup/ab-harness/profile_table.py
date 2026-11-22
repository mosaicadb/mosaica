# One line per (filter, psi) from profile_all.py's --npz: mean QUERY (profiled) and unprofiled us, the counts, and the
# shares of QUERY by lever: order (PLAN+SPREAD+ORDER+CHOICE), group setup (BASIS+GPOST+ROT+ROTLATE), index-path cluster
# setup (CLSETUP+INIT+LVSETUP+TABLES), level reads (DECODE+BOUNDS+REPACK+COMPACT; REPACK alone), stored vectors (FULL),
# what no slot claims (QUERY - all exclusive slots), and run_cluster's own unlabelled time.
# usage: python3 profile_table.py PROFILE.npz
import sys

import numpy as np

z = np.load(sys.argv[1])
raw, unprof = z["raw"], z["unprof"]
ix = dict(zip(z["slot_names"].tolist(), z["slot_index"].tolist()))
S = lambda R, *names: sum(R[:, ix[n]] for n in names)
EXCL = ["PLAN", "SPREAD", "ORDER", "CHOICE", "BASIS", "GPOST", "ROT", "ROTLATE", "CLSETUP", "INIT", "LVSETUP", "TABLES",
        "REPACK", "DECODE", "BOUNDS", "COMPACT", "FULL", "ANCHOR", "CUT", "MERGE"]
print(f"{'filter':<10} {'psi':>4} {'QUERY':>7} {'unprof':>7} {'visit':>6} {'direct':>6} {'index':>6} {'grps':>5} | "
      f"{'order':>6} {'group':>6} {'clset':>6} {'levels':>6} {'repack':>6} {'FULL':>6} {'unattr':>6} {'inRUN':>6}  "
      f"us/group us/idx-cl")
for fi, f in enumerate(z["filters"]):
    for pi, v in enumerate(z["psi"]):
        R = raw[fi, pi]
        q = R[:, ix["QUERY"]].mean()
        sh = lambda x: 100 * x.mean() / q
        grp = S(R, "BASIS", "GPOST", "ROT", "ROTLATE")
        cl = S(R, "CLSETUP", "INIT", "LVSETUP", "TABLES")
        lv = S(R, "DECODE", "BOUNDS", "REPACK", "COMPACT")
        ex = S(R, *EXCL)
        inrun = R[:, ix["RUNCL"]] - S(R, "INIT", "LVSETUP", "TABLES", "REPACK", "DECODE", "BOUNDS", "COMPACT", "ROTLATE")
        ng, ni = R[:, ix["C_GROUPS"]].sum(), R[:, ix["C_INDEX"]].sum()
        print(f"{f:<10} {v:4g} {q:7.0f} {unprof[fi, pi].mean():7.0f} {R[:, ix['C_VISITED']].mean():6.1f} "
              f"{R[:, ix['C_DIRECT']].mean():6.1f} {R[:, ix['C_INDEX']].mean():6.1f} {R[:, ix['C_GROUPS']].mean():5.2f} | "
              f"{sh(S(R, 'PLAN', 'SPREAD', 'ORDER', 'CHOICE')):5.1f}% {sh(grp):5.1f}% {sh(cl):5.1f}% {sh(lv):5.1f}% "
              f"{sh(R[:, ix['REPACK']]):5.1f}% {sh(R[:, ix['FULL']]):5.1f}% {sh(R[:, ix['QUERY']] - ex):5.1f}% {sh(inrun):5.1f}%  "
              f"{grp.sum() / max(ng, 1):8.1f} {cl.sum() / max(ni, 1):8.1f}")
