"""Item 6: replays with lists built from the row's P nearest clusters only (out/<ds>_local<P>) against exact lists
(out/<ds>_pc2000), pc 2000, recall 0.95 (and 0.99), mean of 3 seeds; gains are static best / arm. Idealised reader."""
import csv, glob, os
import numpy as np

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def gains(run, kind, arm, tgt):
    rs = list(csv.DictReader(open(os.path.join(D, run, "replay.csv"))))
    rs = [r for r in rs if r["kind"] == kind and abs(float(r["recall"]) - tgt) < 1e-9 and r["per_cluster"] == "2000"]
    base = {r["seed"]: float(r["rows"]) for r in rs if r["reader"] == "static_best"}
    return [base[r["seed"]] / float(r["rows"]) for r in rs if r["reader"] == arm]


def cov(run, kind, J):
    rs = [r for r in csv.DictReader(open(os.path.join(D, run, "coverage.csv"))) if r["kind"] == kind
          and r["J"] == str(J) and r["per_cluster"] == "2000"]
    return np.mean([float(r["ratio"]) for r in rs])


out = ["| dataset | lists | coverage ratio J = 8 / 32 | oracle J = 8 | oracle J = 32 | causal J = 8 | causal J = 32 | causal J = 8 at 0.99 |",
       "|---|---|---|---|---|---|---|---|"]
for ds, kind in (("glove", "item"), ("yahoo", "item"), ("laion", "image")):
    for run, lab in [(f"{ds}_pc2000", "exact")] + [(f"{ds}_local{p}", f"local P = {p}") for p in (2, 4, 8)]:
        if not os.path.exists(os.path.join(D, run, "replay.csv")):
            continue
        cells = [f"{cov(run, kind, 8):.2f} / {cov(run, kind, 32):.2f}"]
        for arm in ("oracle_J8", "oracle_J32", "list_J8", "list_J32"):
            g = gains(run, kind, arm, 0.95)
            cells.append(f"{np.mean(g):.2f} ({min(g):.2f}–{max(g):.2f})")
        g = gains(run, kind, "list_J8", 0.99)
        cells.append(f"{np.mean(g):.2f}")
        out.append(f"| {ds} {kind} | {lab} | " + " | ".join(cells) + " |")
open(os.path.join(D, "local_lists.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
