# The library anchor: what the bill [model] predicts for plain flat clusters of 500 and 1,000 rows against 2,000
# (today's price list, every centre scored: the library has no stored level), beside the real library's time ratios
# measured by the harness (gates/harness/run_lib.py, protocol TIMING.md) on LAION seed 0.
#   python3 anchor.py [timing summary json written by this script's caller]  -> out/anchor.md
import json, os, sys
import numpy as np
import pandas as pd
import bill

OUT = bill.OUT
F, N = bill.load()
TJ = "/home/user/liminal-data/work/harness/timings/fvn_anchor_s0.json"
lines = ["# Library anchor: LAION, flat clusters of 500 and 1,000 rows against 2,000\n",
         "Bill [model]: today's price list, every centre scored (no stored level), each size at its cheapest ψ; seed 0 (the seed of the "
         "library builds) and the three-seed mean. Library [measured]: robust time ratio to the 2,000-row build of the same seed, "
         "one session, slot-interleaved (harness protocol), with the range of the per-pass ratios.\n",
         "| queries | recall | size | bill ratio, seed 0 | bill ratio, 3-seed mean | rows ratio (idealised reader), seed 0 | library time ratio [per-pass range] | library rows-touched ratio | library clusters ratio |",
         "|---|---|---|---|---|---|---|---|---|"]
lib = {}
if os.path.exists(TJ.replace(".json", "_summary.json")):
    for r in json.load(open(TJ.replace(".json", "_summary.json"))):
        if r.get("ok"):
            lib[(r["kind"], r["target"], r["arm"])] = r
rows_out = []
for kind in ("image", "text"):
    c = bill.consts("laion", kind, "today")
    f = F[(F.dataset == "laion") & (F.kind == kind) & (F.level == "none")]
    f = f.assign(bill=bill.price_F(f, c))
    for r in (0.9, 0.95, 0.99):
        best = f[f.recall == r].groupby(["seed", "size"]).agg(bill=("bill", "min"), rows=("rows", "min")).reset_index()
        for s in (500, 1000):
            rat = [best[(best.seed == sd) & (best["size"] == s)].bill.iloc[0] / best[(best.seed == sd) & (best["size"] == 2000)].bill.iloc[0] for sd in (0, 1, 2)]
            rr = best[(best.seed == 0) & (best["size"] == s)].rows.iloc[0] / best[(best.seed == 0) & (best["size"] == 2000)].rows.iloc[0]
            L = lib.get((kind, r, f"laion_pc{s}_s0" + ("_fvn" if s == 500 else "")))
            lt = f"{L['ratio']:.2f} [{L['ratio_min']:.2f}–{L['ratio_max']:.2f}]" if L else "–"
            lr = f"{L['rows_ratio']:.2f}" if L else "–"; lc = f"{L['clusters_ratio']:.2f}" if L else "–"
            lines.append(f"| {kind} | {r} | {s} | {rat[0]:.2f} | {np.mean(rat):.2f} ({min(rat):.2f}–{max(rat):.2f}) | {rr:.2f} | {lt} | {lr} | {lc} |")
            rows_out.append(dict(kind=kind, recall=r, size=s, bill_s0=rat[0], bill_mean=np.mean(rat), rows_s0=rr,
                                 lib=L["ratio"] if L else np.nan, lib_rows=L["rows_ratio"] if L else np.nan))
pd.DataFrame(rows_out).to_csv(f"{OUT}/anchor.csv", index=False)
open(f"{OUT}/anchor.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
