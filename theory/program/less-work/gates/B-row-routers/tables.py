"""Collect out/*/replay.csv, coverage.csv, timing.csv into markdown tables (out/tables.md) and the counts CSV for the
cost model (out/counts.csv). Idealised reader throughout."""
import csv, glob, os
import numpy as np

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def read(fn):
    rows = []
    for f in sorted(glob.glob(os.path.join(D, "*", fn))):
        ds = os.path.basename(os.path.dirname(f)).split("_")[0]
        tag = os.path.basename(os.path.dirname(f))
        for r in csv.DictReader(open(f)):
            r["dataset"] = ds; r["run"] = tag
            if "recall" in r:
                r["recall"] = f"{float(r['recall']):g}"
            rows.append(r)
    return rows


def f(x):
    return float(x) if x not in ("", "nan") else np.nan


def main():
    rep = [r for r in read("replay.csv") if "local" not in r["run"] and "scale" not in r["run"]]
    cov = [r for r in read("coverage.csv") if "local" not in r["run"] and "scale" not in r["run"]]
    out = []
    # coverage
    out.append("## Coverage (section 1.7 item 1), pc 2000; ratio mean over 3 seeds (min-max)\n")
    out.append("| dataset | kind | J | clusters named | list coverage | static coverage | ratio | bar 1.3 |")
    out.append("|---|---|---|---|---|---|---|---|")
    for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in cov)):
        for J in ("8", "16", "32"):
            rs = [r for r in cov if r["dataset"] == ds and r["kind"] == kind and r["J"] == J and r["per_cluster"] == "2000"]
            if not rs:
                continue
            rat = [f(r["ratio"]) for r in rs]
            out.append(f"| {ds} | {kind} | {J} | {np.mean([f(r['clusters_named']) for r in rs]):.1f} | "
                       f"{np.mean([f(r['list_cov']) for r in rs]):.3f} | {np.mean([f(r['static_cov']) for r in rs]):.3f} | "
                       f"{np.mean(rat):.2f} ({min(rat):.2f}-{max(rat):.2f}) | "
                       f"{'pass' if min(rat) >= 1.3 else 'fail'} |")
    out.append("\nCoverage ratio by cluster size (J = 8 / 32, mean of seeds):\n")
    out.append("| dataset | kind | pc 1000 | pc 2000 | pc 4000 | pc 8000 |")
    out.append("|---|---|---|---|---|---|")
    for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in cov)):
        cells = []
        for pc in ("1000", "2000", "4000", "8000"):
            v = []
            for J in ("8", "32"):
                rs = [f(r["ratio"]) for r in cov if r["dataset"] == ds and r["kind"] == kind and r["J"] == J
                      and r["per_cluster"] == pc]
                v.append(f"{np.mean(rs):.2f}" if rs else "-")
            cells.append(" / ".join(v))
        out.append(f"| {ds} | {kind} | " + " | ".join(cells) + " |")
    # replay main table
    arms = ["static_mu", "static_best", "oracle_J8", "oracle_J16", "oracle_J32", "list_J8", "list_J16", "list_J32", "clair"]
    for tgt in ("0.9", "0.95", "0.99"):
        out.append(f"\n## Replay at recall {tgt}, pc 2000: rows read (mean of 3 seeds); in brackets static best / arm,"
                   " min-max over seeds\n")
        out.append("| dataset | kind | " + " | ".join(arms) + " |")
        out.append("|---|---|" + "---|" * len(arms))
        for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in rep)):
            sel = [r for r in rep if r["dataset"] == ds and r["kind"] == kind and r["recall"] == tgt
                   and r["per_cluster"] == "2000"]
            seeds = sorted(set(r["seed"] for r in sel))
            base = {s: f([r for r in sel if r["seed"] == s and r["reader"] == "static_best"][0]["rows"]) for s in seeds}
            cells = []
            for a in arms:
                rs = [r for r in sel if r["reader"] == a]
                if not rs:
                    cells.append("-"); continue
                g = [base[r["seed"]] / f(r["rows"]) for r in rs]
                cells.append(f"{np.mean([f(r['rows']) for r in rs]):,.0f} ({min(g):.2f}-{max(g):.2f})")
            out.append(f"| {ds} | {kind} | " + " | ".join(cells) + " |")
    # clusters and lookups at 0.95
    out.append("\n## Clusters read and list lookups at recall 0.95, pc 2000 (mean of seeds)\n")
    out.append("| dataset | kind | " + " | ".join(arms) + " |")
    out.append("|---|---|" + "---|" * len(arms))
    for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in rep)):
        sel = [r for r in rep if r["dataset"] == ds and r["kind"] == kind and r["recall"] == "0.95"
               and r["per_cluster"] == "2000"]
        cells = []
        for a in arms:
            rs = [r for r in sel if r["reader"] == a]
            cl = np.mean([f(r["clusters"]) for r in rs]); lk = np.mean([f(r["lookups"]) for r in rs])
            cells.append(f"{cl:.1f}" + (f" / {lk:.1f}" if a.startswith(("list", "oracle")) else ""))
        out.append(f"| {ds} | {kind} | " + " | ".join(cells) + " |")
    # variants
    var = sorted(set(r["reader"] for r in rep if r["reader"].startswith("list_J") and r["per_cluster"] == "2000"))
    out.append("\n## Every causal variant, pc 2000: static best / variant in rows at recall 0.9 / 0.95 / 0.99 "
               "(mean of seeds; min over seeds at 0.95 in brackets)\n")
    out.append("| variant | " + " | ".join(f"{ds} {kind}" for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in rep))) + " |")
    out.append("|---|" + "---|" * len(set((r["dataset"], r["kind"]) for r in rep)))
    for v in var + ["oracle_J8", "oracle_J32"]:
        cells = []
        for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in rep)):
            gg = []
            mn = None
            for tgt in ("0.9", "0.95", "0.99"):
                sel = [r for r in rep if r["dataset"] == ds and r["kind"] == kind and r["recall"] == tgt
                       and r["per_cluster"] == "2000"]
                seeds = sorted(set(r["seed"] for r in sel))
                base = {s: f([r for r in sel if r["seed"] == s and r["reader"] == "static_best"][0]["rows"]) for s in seeds}
                g = [base[r["seed"]] / f(r["rows"]) for r in sel if r["reader"] == v]
                gg.append(f"{np.mean(g):.2f}" if g else "-")
                if tgt == "0.95" and g:
                    mn = min(g)
            cells.append(" / ".join(gg) + (f" ({mn:.2f})" if mn is not None else ""))
        out.append(f"| {v} | " + " | ".join(cells) + " |")
    # by cluster size
    out.append("\n## By cluster size at recall 0.95 (Direction 3): footprint, kappa_co, static-best rows, gains "
               "(static best / arm, mean of seeds)\n")
    out.append("| dataset | kind | pc | footprint (clusters) | kappa_co | static best rows | static best clusters | "
               "oracle_J32 | list_J8 | list_J32 | clair |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for ds, kind in sorted(set((r["dataset"], r["kind"]) for r in rep)):
        for pc in ("1000", "2000", "4000", "8000"):
            sel = [r for r in rep if r["dataset"] == ds and r["kind"] == kind and r["recall"] == "0.95"
                   and r["per_cluster"] == pc]
            if not sel:
                continue
            seeds = sorted(set(r["seed"] for r in sel))
            base = {s: f([r for r in sel if r["seed"] == s and r["reader"] == "static_best"][0]["rows"]) for s in seeds}
            bcl = np.mean([f(r["clusters"]) for r in sel if r["reader"] == "static_best"])
            cells = []
            for a in ("oracle_J32", "list_J8", "list_J32", "clair"):
                g = [base[r["seed"]] / f(r["rows"]) for r in sel if r["reader"] == a]
                cells.append(f"{np.mean(g):.2f}" if g else "-")
            out.append(f"| {ds} | {kind} | {pc} | {np.mean([f(r['footprint']) for r in sel]):.2f} | "
                       f"{np.mean([f(r['kappa_co']) for r in sel]):.3f} | {np.mean(list(base.values())):,.0f} | {bcl:.1f} | "
                       + " | ".join(cells) + " |")
    # timing (reference reader)
    tm = read("timing.csv")
    if tm:
        out.append("\n## Reference-reader time over static best (python + numpy, one thread; NOT the library), "
                   "median over 3 passes (min-max), seed 0, 200 queries\n")
        out.append("| dataset | kind | pc | recall | reader | clusters | time ratio |")
        out.append("|---|---|---|---|---|---|---|")
        for r in tm:
            if "local" in r["run"] or "scale" in r["run"]:
                continue
            out.append(f"| {r['dataset']} | {r['kind']} | {r['per_cluster']} | {r['recall']} | {r['reader']} | "
                       f"{r['clusters']} | {f(r['ratio_median']):.2f} ({f(r['ratio_min']):.2f}-{f(r['ratio_max']):.2f}) |")
    open(os.path.join(D, "tables.md"), "w").write("\n".join(out) + "\n")
    # counts for the cost model
    with open(os.path.join(D, "counts.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["dataset", "kind", "per_cluster", "reader", "recall", "centres_scored", "clusters_read",
                    "rows_read", "list_lookups", "seeds"])
        keys = sorted(set((r["dataset"], r["kind"], r["per_cluster"], r["reader"], r["recall"]) for r in rep))
        for key in keys:
            rs = [r for r in rep if (r["dataset"], r["kind"], r["per_cluster"], r["reader"], r["recall"]) == key]
            w.writerow(list(key) + [rs[0]["centres"], f"{np.mean([f(r['clusters']) for r in rs]):.2f}",
                                    f"{np.mean([f(r['rows']) for r in rs]):.0f}",
                                    f"{np.mean([f(r['lookups']) for r in rs]):.2f}", len(rs)])
    print("\n".join(out))


if __name__ == "__main__":
    main()
