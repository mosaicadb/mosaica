# Predicted time [model] of this gate's idealised readers, from their mean counts per query, by the harness's cost
# model (gates/harness/timing.py, fitted to the library on this machine; LAION only so far). Each rule's predicted time
# is given over the predicted time of this gate's static whole-cluster reader (fixed cluster count) at 2,000 rows a
# cluster at the same recall, both by the model, so the model's level cancels. Stored vectors are not counted by this
# gate; the model fills them from rows at the library baseline's own ratio (the same for both arms).
#   python3 timings.py  -> out/timings.csv (and prints a table)
import os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
from timing import relative, baselines  # noqa: E402

c = pd.read_csv(f"{HERE}/out/counts.csv")
c = c[(c.dataset == "laion") & (c.pc == 2000)]
have = set(baselines())
out = []
for (kind, seed, r), g in c.groupby(["kind", "seed", "recall"]):
    bname = f"laion:{kind}:pc2000:{r}"
    if bname not in have:
        continue
    fx = g[(g.reader == "whole clusters") & (g.rule == "fixed count")]
    if fx.empty:
        continue
    fx = fx.iloc[0]
    def t(row):
        return relative({"centres": row.centres_scored, "clusters": row.clusters_read, "rows": row.rows_read}, bname)
    tb = t(fx)
    for _, row in g.iterrows():
        if np.isnan(row.rows_read) or np.isnan(row.clusters_read):
            continue
        out.append(dict(kind=kind, seed=seed, recall=r, reader=row.reader, rule=row.rule,
                        rows_over_fixed=row.rows_read / fx.rows_read, time_over_fixed=t(row) / tb,
                        fixed_over_library=tb))
o = pd.DataFrame(out)
o.to_csv(f"{HERE}/out/timings.csv", index=False)
g = o.groupby(["kind", "reader", "rule", "recall"])[["rows_over_fixed", "time_over_fixed"]].mean().reset_index()
print(g.round(2).to_string())
print(o.groupby(["kind", "recall"]).fixed_over_library.mean().round(2))
