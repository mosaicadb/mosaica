# Seed means of the candidates' rows, as ratios to `base`, with the range over seeds.  python3 cand_tab.py <name> <pc> [tag]
import csv, sys
import numpy as np
from p09lib import *

name, pc = sys.argv[1], sys.argv[2]
rows = []
for tag in [""] + sys.argv[3:]:
    try:
        rows += [dict(r, _tag=tag) for r in csv.DictReader(open(f"{W9}/{name}/cand_pc{pc}{tag}.csv"))]
    except FileNotFoundError:
        pass
seeds = sorted({r["seed"] for r in rows})
base = {r["seed"]: r for r in rows if r["cand"] == "base" and r["_tag"] == ""}
cands = []
for r in rows:
    if r["cand"] not in cands and not (r["cand"] == "base" and r["_tag"] != ""):
        cands.append(r["cand"])
kinds = sorted({k.split("_")[0] for k in rows[0] if k.endswith("_rows90_mu")})
f = lambda r, k: float(r[k]) if r.get(k) not in (None, "") else np.nan
print(f"{name}, {pc} rows a cluster, seeds {','.join(seeds)}: base's seed-mean rows, then each candidate's rows over base's of the same seed (mean [min, max])")
for kind in kinds:
    cols = [f"{kind}_rows{r}_{k}" for k in ("mu", "mupsi") for r in ("90", "95", "99")]
    if any(f"{kind}_rows90_routetext" in r for r in rows):
        cols += [f"{kind}_rows90_routetext", f"{kind}_rows95_routetext"]
    print(f"-- {kind}: " + " | ".join(c[len(kind) + 1:] for c in cols) + " | theta | iso | nn_own | Xi90 build | Xi-predicted ratio")
    print("   base rows: " + " | ".join(f"{np.nanmean([f(base[s], c) for s in seeds]):,.0f}" for c in cols[:6]))
    for c_ in cands:
        rs = {r["seed"]: r for r in rows if r["cand"] == c_}
        if len(rs) < len(seeds):
            continue
        cells = []
        for c in cols:
            ref = c.replace("routetext", "mu")
            v = [f(rs[s], c) / f(base[s], ref) for s in seeds]
            cells.append(f"{np.mean(v):.3f} [{np.min(v):.2f}, {np.max(v):.2f}]" if not np.isnan(v).all() else "-")
        xi = [np.exp(f(base[s], "build_Xi90") - f(rs[s], "build_Xi90")) for s in seeds]
        print(f"   {c_:12s} " + " | ".join(cells) + f" | {np.nanmean([f(rs[s], kind + '_theta') for s in seeds]):.4f} | "
              f"{np.mean([f(rs[s], 'iso') for s in seeds]):.4f} | {np.mean([f(rs[s], 'nn_own') for s in seeds]):.3f} | "
              f"{np.mean([f(rs[s], 'build_Xi90') for s in seeds]):.3f} | {np.mean(xi):.3f}")
