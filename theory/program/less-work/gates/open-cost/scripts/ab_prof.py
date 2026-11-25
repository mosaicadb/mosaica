# Part 2: the arms' profiled phase cycles (ab.py's one profiled run per arm and psi, 300 queries), against arm 0 at the
# same psi: the line each option targets, per opened cluster (or per visited cluster for the path choice), and the
# whole query. Cycle counts of one phase are far less noisy than whole-query wall times on this shared machine.
#   python3 ab_prof.py out/ab_*.json
import json, sys, os
import numpy as np
PX = dict(vpre=0, cands=1, q2w=2, enint=3, gtab=4, width=5, recyc=6, rtab=7, fullix=8, c_cands=9, c_fullix=10,
          visitix=11, prep=12, c_opened=13, getgq=14, runcl_all=15)
NAMES = {1: "O_CUT", 2: "O_STEP", 4: "O_PF", 8: "O_BUF", 15: "all four"}
print("| index, queries | psi | arm | query cycles / arm 0 | path choice (per visited) / arm 0 | visit prelude incl. sorted range (per opened) / arm 0 | integer step (per opened) / arm 0 | candidate list (per opened) / arm 0 | visit on index path, all (per opened) / arm 0 |")
print("|---|---|---|---|---|---|---|---|---|")
for fn in sys.argv[1:]:
    d = json.load(open(fn))
    name = f"{os.path.basename(d['index'])} {d['kind']}"
    for p in d["psis"]:
        def get(a):
            P = d["prof"][f"{a}/{p:g}"]
            v = np.array(P["v"])
            cyc, cyx = v[:32], v[32:64]
            op = max(cyx[PX["c_opened"]], 1e-9)
            vis = max(cyc[31], 1e-9)
            return dict(q=cyc[15], choice=cyc[30] / vis, vpre=cyx[0] / op, enint=cyx[3] / op, cands=cyx[1] / op, visitix=cyx[11] / op)
        b = get(0)
        for a in d["arms"][1:]:
            x = get(a)
            print(f"| {name} | {p:g} | {a} {NAMES[a]} | " + " | ".join(f"{x[k] / max(b[k], 1e-9):.3f}" for k in ("q", "choice", "vpre", "enint", "cands", "visitix")) + " |")
