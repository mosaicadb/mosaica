# Split-half coverage: the share of one half of the true top 20 (by rank parity) that sits in a cluster holding at
# least one answer of the other half, both directions averaged; with the footprint of each half. Compared with the
# same statistic in the pair model (model_sim.py), where the answers are independent given q.
#   python3 coverage.py <name> [<name> ...]  -> out/coverage.csv (appends per dataset)
import csv, os, sys
import numpy as np
from common import PREP, HERE, PCS, part_path, meta
import glob, re

rows = []
for name in sys.argv[1:]:
    kinds = list(meta(name)["kinds"])
    for f in sorted(glob.glob(f"{PREP}/{name}/part_pc*_s*.npz")):
        pc, seed = map(int, re.findall(r"pc(\d+)_s(\d+)", f)[0])
        a = np.load(f)["assign"]
        for kind in kinds:
            T = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["ids"]
            L = a[T[:, :20]]
            cov = np.mean([(np.isin(l[1::2], l[0::2]).mean() + np.isin(l[0::2], l[1::2]).mean()) / 2 for l in L])
            rows.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, coverage=round(float(cov), 4)))
fn = f"{HERE}/out/coverage.csv"
old = list(csv.DictReader(open(fn))) if os.path.exists(fn) else []
old = [r for r in old if r["dataset"] not in sys.argv[1:]]
with open(fn, "w", newline="") as fh:
    w = csv.DictWriter(fh, ["dataset", "kind", "pc", "seed", "coverage"]); w.writeheader(); w.writerows(old + rows)
for r in rows:
    if r["seed"] == 0:
        print(r)
