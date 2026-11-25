"""Where the derived width's error comes from: study_width_decomp's mean squares (crates/liminal/src/v2/e2e.rs) as ratios of
actual error spread over predicted, sqrt(actual / predicted), p10 / median / p90 over (query, cluster holding a true
neighbour), per level. Actual: the rows' coding error along the query, D.u (and, for the derived width, also the
error of the levels' interval midpoints, as rho_check.py measured it).
usage: python3 -I decomp.py NAME:FILE ...
"""
import sys

import numpy as np

COLS = ["qi", "c", "g", "l", "nc", "a_iv", "a_du", "derived", "group_diag", "cluster_diag", "+mean", "eig1", "eig2", "eig4", "eig8", "eig16", "order16"]
LABEL = {"derived": "(i) derived rho h", "group_diag": "(i') group diagonal", "cluster_diag": "(ii) cluster diagonal",
         "+mean": "(iii) + mean error", "eig1": "(iv) r = 1", "eig2": "(iv) r = 2", "eig4": "(iv) r = 4", "eig8": "(iv) r = 8",
         "eig16": "(iv) r = 16", "order16": "(v) 16 order directions"}
q = lambda a: f"{np.quantile(a, 0.1):.2f} / {np.median(a):.2f} / {np.quantile(a, 0.9):.2f}"
for arg in sys.argv[1:]:
    name, path = arg.split(":", 1)
    d = np.loadtxt(path, comments="#")
    t = {c: d[:, i] for i, c in enumerate(COLS)}
    print(f"## {name}: {len(np.unique(d[:, 0]))} queries, {len(np.unique(d[:, 1]))} clusters, "
          f"{int((t['l'] == 0).sum())} (query, cluster) pairs")
    for l in np.unique(t["l"]).astype(int):
        s = t["l"] == l
        print(f"  level {l}: actual over predicted, p10 / median / p90")
        print(f"    {'(i) derived, midpoint error':<30} {q(np.sqrt(t['a_iv'][s] / t['derived'][s]))}")
        print(f"    {'midpoint error over D.u':<30} {q(np.sqrt(t['a_iv'][s] / t['a_du'][s]))}")
        for c in COLS[7:]:
            print(f"    {LABEL[c]:<30} {q(np.sqrt(t['a_du'][s] / t[c][s]))}")
