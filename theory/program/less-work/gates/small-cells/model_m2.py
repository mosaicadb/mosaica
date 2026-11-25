# Measurement 2 [model]: rows-read table of measurement 1 converted to time under a PROVISIONAL cost model (the harness
# has no READY file and no RESULTS.md yet). Unit: one row read (the idealised reader reads every row of a read cell).
#   time = rows + c * (centres scored) [+ c * (spreads formed), for the mu + psi sigma order: one per scored cell]
#          + e * (cells read)
#   c, the cost of one centre score in rows: 'parity' n/18.5 (a centre at 8 bits a dimension against an 18.5 B
#     first-level row: proposal 04 Direction 2); 'stream' n/100 (int8 centres streamed at about 5 GB/s against the
#     library's 0.022 us a row, harness glove constants).
#   e, a fixed cost per cell read: 0, or 20 rows (the library's dir_us = 0.44 us a cluster read directly, / 0.022 us).
# Flat routing scores every centre. 'Routing free' charges rows and e * cells only. Nested lazy: measurement 1's
# best-first opening, its centres at each psi_parent, best psi_parent per model.
#   python3 model_m2.py  -> out/m2_time.csv, out/tables_m2.md
import numpy as np, pandas as pd
from common import HERE, meta

m1 = pd.read_csv(f"{HERE}/out/m1_all.csv")
rows = []
for (d, k), g in m1.groupby(["dataset", "kind"], sort=False):
    n = meta(d)["n"]
    for cname, c in (("stream", n / 100), ("parity", n / 18.5)):
        for e in (0, 20):
            for r in (0.9, 0.95, 0.99):
                h = g[g.recall == r]
                for (arr, size, seed), x in h.groupby(["arrangement", "size", "seed"]):
                    if arr == "nest_bestP":
                        continue
                    for order in ("mu", "mupsi"):
                        y = x[x.order == order]
                        if y.empty:
                            continue
                        spread = 1 if order == "mupsi" else 0
                        if arr == "nest_lazy":
                            t = (y.rows_read + c * y.centres_scored * (1 + spread) + e * y.cells_read).min()
                            yb = y.loc[(y.rows_read + c * y.centres_scored * (1 + spread) + e * y.cells_read).idxmin()]
                        else:
                            yb = y.iloc[0]
                            t = yb.rows_read + c * yb.centres_scored * (1 + spread) + e * yb.cells_read
                        rows.append(dict(dataset=d, kind=k, model=cname, c=c, e=e, recall=r, arrangement=arr, size=size,
                                         seed=seed, order=order, time=t, routing_free=yb.rows_read + e * yb.cells_read,
                                         rows=yb.rows_read, centres=yb.centres_scored))
T = pd.DataFrame(rows)
T.to_csv(f"{HERE}/out/m2_time.csv", index=False)
L = ["## T2. Time under the provisional model [model]: seed means, in units of one row read\n",
     "Flat routing: best size and its time (order μ+ψσ with a spread per scored cell, or μ alone, whichever is less);"
     " routing-free: rows + e·cells of μ+ψσ at each size; prize = flat optimum / routing-free at that size;"
     " nested lazy = best-first parent opening (spreads charged too).\n",
     "| dataset, queries | model (c, e) | recall | flat optimum: size, time, order | routing-free at 2,000 / 500 / 125 / 31 | prize at 125 / 62 / 31 | nested lazy best: size, time |",
     "|---|---|---|---|---|---|---|"]
M = T.groupby(["dataset", "kind", "model", "c", "e", "recall", "arrangement", "size", "order"]).mean(numeric_only=True).reset_index()
for (d, k, mo, c, e, r), g in M.groupby(["dataset", "kind", "model", "c", "e", "recall"], sort=False):
    f = g[g.arrangement == "flat"]
    if f.empty:
        continue
    b = f.loc[f.time.idxmin()]
    fr = f[f.order == "mupsi"].set_index("size").routing_free
    nl = g[g.arrangement == "nest_lazy"]
    nlb = nl.loc[nl.time.idxmin()] if not nl.empty else None
    gfr = lambda s: f"{fr.get(s, np.nan):,.0f}"
    L.append(f"| {d} {k} | {mo} ({c:.1f}, {e}) | {r} | {b['size']:.0f}, {b.time:,.0f}, {b.order} | "
             f"{gfr(2000)} / {gfr(500)} / {gfr(125)} / {gfr(31)} | "
             + " / ".join(f"{b.time / fr.get(s, np.nan):.1f}" for s in (125, 62, 31)) + " | "
             + (f"{nlb['size']:.0f}, {nlb.time:,.0f} |" if nlb is not None else "– |"))
open(f"{HERE}/out/tables_m2.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
