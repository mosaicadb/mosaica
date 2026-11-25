# Measurement 2 [model]: the leave-out rows of measurement 1 (flat cells; keys without memory of the query's answers,
# `leaveout.py`) converted to time under a PROVISIONAL cost model (no gates/harness/READY). Unit: one row read.
#   time = rows + c * K (flat routing scores every centre) [+ c * K for the mu + psi sigma order: one spread a cell,
#          optimistic] + e * cells read
#   c: 'stream' n/100 (int8 centres streamed at ~5 GB/s against 0.022 us a row) or 'parity' n/18.5 (bytes);
#   e: 0 or 20 rows a cell read (the library model's 0.44 us 'dir_us'; a model constant, not a measured cost).
# 'Routing free' = rows + e * cells. Prize at size b = flat optimum / routing-free(b).
#   python3 model_m2.py -> out/m2_time.csv, out/tables_m2.md
import numpy as np, pandas as pd
from common import HERE, meta

lo = pd.read_csv(f"{HERE}/out/lo_all.csv")
lo = lo[(lo["keys"] == "leaveout") & (lo.arrangement == "flat")]
rows = []
for (d, k), g in lo.groupby(["dataset", "kind"], sort=False):
    n = meta(d)["n"]
    for cname, c in (("stream", n / 100), ("parity", n / 18.5)):
        for e in (0, 20):
            for _, x in g.iterrows():
                for order, rw, spread in (("mu", x.rows_mu, 0), ("mupsi", x.rows_mupsi, 1)):
                    cells = x.cells_mupsi if order == "mupsi" else np.nan
                    ec = 0 if np.isnan(cells) else e * cells
                    rows.append(dict(dataset=d, kind=k, model=cname, c=c, e=e, recall=x.recall, size=x["size"],
                                     seed=x.seed, order=order, K=x.K, rows=rw, time=rw + c * x.K * (1 + spread) + ec,
                                     routing_free=rw + ec))
T = pd.DataFrame(rows)
T.to_csv(f"{HERE}/out/m2_time.csv", index=False)
M = T.groupby(["dataset", "kind", "model", "c", "e", "recall", "size", "order"]).mean(numeric_only=True).reset_index()
L = ["## T2. Time under the provisional model [model], flat cells, leave-out keys (seed means; unit = one row read)\n",
     "| dataset, queries | model (c, e) | recall | flat optimum: size, time (order) | routing-free μ+ψσ at 2,000 / 500 / 125 / 31 | prize at 125 / 62 / 31 |",
     "|---|---|---|---|---|---|"]
for (d, k, mo, c, e, r), g in M.groupby(["dataset", "kind", "model", "c", "e", "recall"], sort=False):
    b = g.loc[g.time.idxmin()]
    fr = g[g.order == "mupsi"].set_index("size").routing_free
    L.append(f"| {d} {k} | {mo} ({c:.1f}, {e}) | {r} | {b['size']:.0f}, {b.time:,.0f} ({b.order}) | "
             + " / ".join(f"{fr.get(s, np.nan):,.0f}" for s in (2000, 500, 125, 31)) + " | "
             + " / ".join(f"{b.time / fr.get(s, np.nan):.1f}" for s in (125, 62, 31)) + " |")
open(f"{HERE}/out/tables_m2.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
