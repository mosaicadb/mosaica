# Calibration of the bill [model] against the real library's time-by-cluster-size curve measured by the leaves study
# (theory/program/less-work/inputs/cluster-size-timings-2026-11-25.md; "leaves study, 25 November 2026", [measured] by
# that session, not checked here). Arm F under TODAY's price list with every centre scored (no stored level, as the
# library), each size at its cheapest psi; ratio to the cheapest size, per seed, then the seed mean. Also the bill's
# three terms (rows, openings, centres) at each size, to say which term moves the optimum.
#   python3 calib.py -> out/calib.md, out/calib.csv
import numpy as np
import pandas as pd
import bill


import glob
F = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{bill.OUT}/F_*.csv"))], ignore_index=True)
F["level"] = F["level"].astype(str)
LEAVES = {  # time relative to the best size, recall 0.95 and 0.99 (leaves study)
    ("laion", "text", 0.95): {700: 1.16, 1000: 1.00, 1500: 1.02, 2000: 1.05, 3000: 1.23, 4000: 1.41},
    ("laion", "image", 0.95): {700: 1.04, 1000: 1.00, 1500: 1.06, 2000: 1.14, 3000: 1.36, 4000: 1.59},
    ("glove", "item", 0.95): {500: 1.16, 700: 1.03, 1000: 1.00, 1500: 1.00, 2000: 1.06, 3000: 1.16},
    ("laion", "text", 0.99): {700: 1.45, 1000: 1.28, 1500: 1.11, 2000: 1.06, 3000: 1.16, 4000: 1.21},
    ("laion", "image", 0.99): {700: 1.00, 1000: 1.03, 1500: 1.14, 2000: 1.30, 3000: 1.59, 4000: 1.90},
    ("glove", "item", 0.99): {500: 1.15, 700: 1.03, 1000: 1.00, 1500: 1.03, 2000: 1.13, 3000: 1.26},
}
out = []
lines = ["# Calibration: the bill's flat sizes (today's prices, every centre scored) against the leaves study's library times\n",
         "Ratios to the best size in each column. Bill [model], seed mean (range over seeds) of per-seed ratios to that seed's cheapest size "
         "among 250/500/1,000/2,000. Library: leaves study, 25 November 2026 [measured by that session], best size among 700 to 8,000 (LAION) "
         "or 500 to 3,000 (glove); its noise ±2–5% (±10% at 0.99). Terms: share of the bill at that size (rows / openings / centres), seed 0.\n",
         "| query set | recall | size | bill / best (seed mean, range) | bill terms: rows / openings / centres (u, seed 0) | library / best |",
         "|---|---|---|---|---|---|"]
for (ds, kind, r), lv in LEAVES.items():
    c = bill.consts(ds, kind, "today")
    f = F[(F.dataset == ds) & (F.kind == kind) & (F.level == "none") & (F.recall == r)]
    f = f.assign(bill=bill.price_F(f, c))
    best = f.loc[f.groupby(["seed", "size"]).bill.idxmin()]
    per = {}
    for sd, g in best.groupby("seed"):
        m = g.bill.min()
        for _, x in g.iterrows():
            per.setdefault(int(x["size"]), []).append(x.bill / m)
    for s in (250, 500, 1000, 2000):
        if s not in per:
            continue
        x0 = best[(best.seed == 0) & (best["size"] == s)].iloc[0]
        terms = (c["row"] * x0.rows, c["open"] * x0.cells, c["centre"] * x0.centres)
        v = np.array(per[s])
        lines.append(f"| {ds} {kind} | {r} | {s} | {v.mean():.2f} ({v.min():.2f}–{v.max():.2f}){'' if len(v) == 3 else f' [{len(v)} seeds]'} | "
                     f"{terms[0]:,.0f} / {terms[1]:,.0f} / {terms[2]:,.0f} | {lv.get(s, '–')} |")
        out.append(dict(dataset=ds, kind=kind, recall=r, size=s, bill_rel=v.mean(), rows_u=terms[0], open_u=terms[1], centre_u=terms[2],
                        library_rel=lv.get(s, np.nan)))
pd.DataFrame(out).to_csv(f"{bill.OUT}/calib.csv", index=False)
open(f"{bill.OUT}/calib.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
