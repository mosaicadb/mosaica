# The table of experiment B (profile_size.py's CSVs in results/scale-size/profile): per index and query kind, at the psi
# whose mean recall@10 first reaches the target in the suite's own run of that index (scale-size, or scale-size-pc2000
# for the fixed cluster size), the mean counts per query and the mean microseconds of each group of profiler slots.
# Writes REPORT.md beside the CSVs.
# usage: python3 -I bench/profile_size_report.py [--target 0.95]
import argparse
import collections
import csv
import json
import os
import pathlib
import statistics as st

HERE = pathlib.Path(os.path.dirname(os.path.abspath(__file__)))
PROF = HERE / "results" / "scale-size" / "profile"
SUITE_OF = {"default": "scale-size", "pc2000": "scale-size-pc2000"}
# the profiler's slots grouped into phases (crates/liminal/src/v2/q.rs at liminal ce07b42; ORDER and FULL overlap by the direct
# batches ORDER flushes, so the phases can sum past QUERY)
PHASES = [("centre scores (all clusters)", ["PLAN"]),
          ("order: spreads, heap, stop, path choice", ["SPREAD", "ORDER", "CHOICE"]),
          ("group setup", ["BASIS", "GPOST", "ROT", "ROTLATE"]),
          ("index-path cluster setup (open, level setup, tables)", ["CLSETUP", "LVSETUP", "TABLES"]),
          # INIT is run_cluster's per-row state: its time follows the rows touched, not the clusters
          ("index-path rows (init, decode, bounds, repack, compact)", ["INIT", "DECODE", "BOUNDS", "REPACK", "COMPACT"]),
          ("stored vectors (f16 rows, direct and index path)", ["FULL"])]
RUNCL_IN = ["INIT", "LVSETUP", "TABLES", "REPACK", "DECODE", "BOUNDS", "COMPACT", "ROTLATE"]
COUNTS = [("clusters in the index", "clusters"), ("clusters priced (spread)", "spreads"),
          ("clusters read", "visited"), ("of which directly", "direct"), ("of which on the index path", "index"),
          ("groups set up", "groups"), ("rows touched", "touched"), ("rows past the deterministic levels", "past_det"),
          ("stored vectors read", "full_reads")]


def psi_at(suite, ds, kind, target):
    """(psi, mean recall, median ms) of the suite's fastest psi reaching target for the kind's queries."""
    g = collections.defaultdict(lambda: ([], []))
    for r in csv.DictReader(open(HERE / "results" / suite / ds / "liminal.csv")):
        q = int(r["query"])
        if r["type"] == "approx" and (q < 100) == (kind == "text"):
            k = json.loads(r["param"])["psi"]
            g[k][0].append(float(r["recall"]))
            g[k][1].append(float(r["median_ms"]))
    ok = sorted((st.median(ms), p, st.mean(rc)) for p, (rc, ms) in g.items() if st.mean(rc) >= target)
    return (ok[0][1], ok[0][2], ok[0][0]) if ok else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=float, default=0.95)
    a = ap.parse_args()
    runs = []
    for p in sorted(PROF.glob("*.csv")):
        rows = list(csv.DictReader(open(p)))
        ds, label, N = rows[0]["dataset"], rows[0]["label"], int(rows[0]["N"])
        for kind in ("text", "image"):
            pick = psi_at(SUITE_OF[label], ds, kind, a.target)
            if pick is None:
                continue
            R = [r for r in rows if r["kind"] == kind and float(r["psi"]) == float(pick[0])]
            if not R:
                continue
            m = {k: st.mean(float(r[k]) for r in R) for k in R[0] if k not in ("dataset", "label", "kind", "path")}
            m["unprof_med"] = st.median(float(r["unprof_us"]) for r in R)
            runs.append(dict(ds=ds, label=label, N=N, kind=kind, psi=pick[0], recall=pick[1], suite_ms=pick[2], m=m))
    runs.sort(key=lambda r: (r["kind"] != "text", r["N"], r["label"]))
    name = lambda r: f"{r['N'] / 1e6:.3g}M {'2,000/cl' if r['label'] == 'pc2000' else 'default'}"  # noqa: E731
    out = [f"# Where an approximate k-NN query's time goes, by corpus size (recall {a.target})", "",
           "LIMINAL (liminal ce07b42, the suite's pyliminal), one thread on core 11, unfiltered. Per index and query "
           f"kind, at the psi whose mean recall@10 first reaches {a.target} in the suite's run of that index "
           "(`scale-size`, or `scale-size-pc2000` for 2,000 items per cluster); means over the kind's 100 queries. "
           "Counts from `explain_approx`; times from `profile_approx` (the library's own time-stamp-counter slots, "
           "second of two passes), whose phases are grouped below; `unprofiled` is `knn_approx` timed from Python "
           "(median of 5 per query, then the median and mean over queries). `other` is the whole query less the "
           "phases: query preparation, the first k items' scoring on the index path, candidate lists, allocation, "
           "the final sort, and work inside run_cluster no slot names. Produced by `profile_size.py` and "
           "`profile_size_report.py`.", ""]
    for kind in ("text", "image"):
        R = [r for r in runs if r["kind"] == kind]
        if not R:
            continue
        out += [f"## {kind.capitalize()} queries", "", "| | " + " | ".join(name(r) for r in R) + " |",
                "|---|" + "---|" * len(R)]
        out.append("| psi (suite's mean recall) | " + " | ".join(f"{r['psi']:g} ({r['recall']:.3f})" for r in R) + " |")
        out.append("| suite's ms per query (median) | " + " | ".join(f"{r['suite_ms']:.3g}" for r in R) + " |")
        out.append("| unprofiled us, median / mean | " + " | ".join(
            f"{r['m']['unprof_med']:.0f} / {r['m']['unprof_us']:.0f}" for r in R) + " |")
        for lab, k in COUNTS:
            out.append(f"| {lab} | " + " | ".join(f"{r['m'][k]:,.1f}" if r['m'][k] < 100 else f"{r['m'][k]:,.0f}"
                                                 for r in R) + " |")
        out.append("| **profiled us per query (QUERY)** | " + " | ".join(f"**{r['m']['QUERY']:.0f}**" for r in R) + " |")
        for lab, slots in PHASES:
            out.append(f"| {lab} | " + " | ".join(
                f"{sum(r['m'][s] for s in slots):.0f} ({100 * sum(r['m'][s] for s in slots) / r['m']['QUERY']:.0f}%)"
                for r in R) + " |")
        oth = [r["m"]["QUERY"] - sum(r["m"][s] for _, sl in PHASES for s in sl) for r in R]
        out.append("| other | " + " | ".join(f"{o:.0f} ({100 * o / r['m']['QUERY']:.0f}%)" for o, r in zip(oth, R)) + " |")
        out.append("| run_cluster unlabelled (in other) | " + " | ".join(
            f"{r['m']['RUNCL'] - sum(r['m'][s] for s in RUNCL_IN):.0f}" for r in R) + " |")
        out.append("| per group set up, us | " + " | ".join(
            f"{sum(r['m'][s] for s in PHASES[2][1]) / max(r['m']['groups'], 1e-9):.1f}" for r in R) + " |")
        out.append("| per index-path cluster, setup us | " + " | ".join(
            f"{sum(r['m'][s] for s in PHASES[3][1]) / max(r['m']['index'], 1e-9):.1f}" for r in R) + " |")
        out.append("| per row touched, index-path rows + stored ns | " + " | ".join(
            f"{1e3 * sum(r['m'][s] for s in PHASES[4][1] + PHASES[5][1]) / max(r['m']['touched'], 1e-9):.1f}"
            for r in R) + " |")
        out.append("")
    (PROF / "REPORT.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


main()
