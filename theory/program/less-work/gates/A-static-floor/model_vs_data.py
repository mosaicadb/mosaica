# Chance placement in the fitted pair model (model_sim.py output) against the data: the μ order's gap to the
# clairvoyant, the footprint, the most answers in one cluster and the split-half coverage. Data: seed means at the same
# K. Prints a markdown table.
#   python3 model_vs_data.py glove:item:WORK/model_glove.txt yahoo:item:...
import csv, re, sys
from collections import defaultdict
import numpy as np
from common import WORK, HERE

NN = {"glove": 1183514, "yahoo": 677305, "laion": 999448}
print("| dataset, queries | rows/cluster | gap μ/clairvoyant at 0.9 / 0.95 / 0.99: model (D 32–128) | data | data over model (0.95) | footprint: model, data | most in one cluster: model, data | split coverage: model, data |")
print("|---|---|---|---|---|---|---|---|")
cov = defaultdict(list)
for r in csv.DictReader(open(f"{HERE}/out/coverage.csv")):
    cov[(r["dataset"], r["kind"], int(r["pc"]))].append(float(r["coverage"]))
for arg in sys.argv[1:]:
    ds, kind, fn = arg.split(":", 2)
    mod = defaultdict(list)
    for line in open(fn):
        K = int(re.search(r" K (\d+)", line).group(1))
        fp = float(re.search(r"footprint ([\d.]+)", line).group(1))
        mx = float(re.search(r"most-in-one ([\d.]+)", line).group(1))
        sc = re.search(r"split-coverage ([\d.]+)", line)
        gaps = [float(g) for g in re.findall(r"gap ([\d.]+)", line)]
        mod[K].append((gaps, fp, mx, float(sc.group(1)) if sc else np.nan))
    R = defaultdict(list)
    for r in csv.DictReader(open(f"{WORK}/{ds}/reader.csv")):
        if r["kind"] == kind and r["stop"] == "fixed" and r["order"] in ("mu", "clairvoyant") and int(r["seed"]) < 3:
            R[(int(r["pc"]), r["order"], float(r["recall"]))].append(float(r["rows_read"]))
    F = defaultdict(list)
    for r in csv.DictReader(open(f"{WORK}/{ds}/footprint.csv")):
        if r["kind"] == kind and int(r["seed"]) < 3:
            F[int(r["pc"])].append((float(r["mean"]), float(r["max_in_one"])))
    for pc in (1000, 2000, 4000, 8000):
        K = round(NN[ds] / pc)
        m = mod.get(K)
        if not m:
            continue
        g = np.array([x[0] for x in m])
        dg = [np.mean(R[(pc, "mu", rr)]) / np.mean(R[(pc, "clairvoyant", rr)]) for rr in (0.9, 0.95, 0.99)]
        f = np.array(F[pc]).mean(0)
        print(f"| {ds} {kind} | {pc} | " + " / ".join(f"{g[:, i].min():.1f}–{g[:, i].max():.1f}" for i in range(3)) +
              " | " + " / ".join(f"{x:.1f}" for x in dg) + f" | {dg[1] / g[:, 1].max():.2f}–{dg[1] / g[:, 1].min():.2f} | "
              f"{min(x[1] for x in m):.1f}–{max(x[1] for x in m):.1f}, {f[0]:.1f} | "
              f"{min(x[2] for x in m):.1f}–{max(x[2] for x in m):.1f}, {f[1]:.1f} | "
              f"{np.nanmin([x[3] for x in m]):.2f}–{np.nanmax([x[3] for x in m]):.2f}, {np.mean(cov[(ds, kind, pc)]):.2f} |")
