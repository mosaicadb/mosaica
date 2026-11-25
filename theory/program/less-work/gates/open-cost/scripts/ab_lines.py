# Part 2: each option's saving on the line it targets, from ab.py's profiled runs: (arm 0's line - the arm's line), per
# opened cluster (per visited for the path choice), times arm 0's count of them, as a share of arm 0's query cycles;
# median over psi. The prediction of the option's whole-query effect that the wall-time passes cannot resolve.
#   python3 ab_lines.py out/ab_*.json
import json, sys, os
import numpy as np
LINES = {1: [("vpre", "o"), ("choice", "v")], 2: [("enint", "o")], 4: [("visitix", "o"), ("choice", "v")], 8: [("cands", "o")],
         15: [("visitix", "o"), ("choice", "v")]}
NAMES = {1: "O_CUT", 2: "O_STEP", 4: "O_PF", 8: "O_BUF", 15: "all four"}
print("| index, queries | " + " | ".join(f"{NAMES[a]}: line saving, % of query (per psi)" for a in (1, 2, 4, 8, 15)) + " |")
print("|---" * 6 + "|")
for fn in sys.argv[1:]:
    d = json.load(open(fn))
    name = f"{os.path.basename(d['index'])} {d['kind']}"
    cells = []
    for a in (1, 2, 4, 8, 15):
        vals = []
        for p in d["psis"]:
            def g(arm):
                v = np.array(d["prof"][f"{arm}/{p:g}"]["v"])
                cyc, cyx = v[:32], v[32:64]
                return dict(q=cyc[15], o=cyx[13], v=cyc[31], vpre=cyx[0], enint=cyx[3], cands=cyx[1], visitix=cyx[11], choice=cyc[30])
            b, x = g(0), g(a)
            s = sum((b[k] / max(b[c], 1e-9) - x[k] / max(x[c], 1e-9)) * b[c] for k, c in LINES[a])
            vals.append(100 * s / b["q"])
        cells.append(", ".join(f"{v:+.1f}" for v in vals) + f" (median {np.median(vals):+.1f})")
    print(f"| {name} | " + " | ".join(cells) + " |")
