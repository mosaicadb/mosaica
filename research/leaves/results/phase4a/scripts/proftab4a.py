# proftab.py [TARGET]: per profiled arm (profile/<ds>-<arm>.csv) and query kind, at the psi whose mean recall@10
# first reaches TARGET (0.95) in the suite's run of that arm (among the profiled psi), the means over the kind's
# queries of profile_size.py's counts and phases, grouped as profile_size_report.py groups them. With leaves, "centre
# scores" (PLAN) holds the clusters' centre scores and every expansion (its leaves' centre scores and visible counts).
import csv, glob, json, os, statistics as st, sys
from collections import defaultdict

E = (os.path.expanduser("~") + "/code/liminal-leaves-env")
TARGET = float(sys.argv[1]) if len(sys.argv) > 1 else 0.95
PHASES = [("centre scores (clusters, and leaves on expansion)", ["PLAN"]),
          ("order: spreads, heap, stop, path choice", ["SPREAD", "ORDER", "CHOICE"]),
          ("group setup", ["BASIS", "GPOST", "ROT", "ROTLATE"]),
          ("index-path unit setup (open, level setup, tables)", ["CLSETUP", "LVSETUP", "TABLES"]),
          ("index-path rows (init, decode, bounds, repack, compact)", ["INIT", "DECODE", "BOUNDS", "REPACK", "COMPACT"]),
          ("stored vectors", ["FULL"])]
COUNTS = [("clusters in the index", "clusters"), ("clusters expanded", "expanded"), ("units priced (spread)", "spreads"),
          ("units read", "visited"), ("groups set up", "groups"), ("rows touched", "touched"),
          ("rows past the deterministic levels", "past_det"), ("stored vectors read", "full_reads")]
ORDER = ["vx-def-s0", "vx-def-s1", "vx-def-s2", "vx-lf-s0", "vx-lf-s1", "vx-lf-s2", "vx-p2k-s0", "vx-p2k-s1", "vx-p2k-s2", "vx-p2356", "vx-p2l-s0"]


def suite_psi(ds, arm, qs, psis):
    p = os.path.join(E, "bench/suite/results/leaves-val", ds, f"{arm}.csv")
    g = defaultdict(list)
    for r in csv.DictReader(open(p)):
        if r["type"] == "approx" and int(r["query"]) in qs:
            g[json.loads(r["param"])["psi"]].append((float(r["recall"]), float(r["median_ms"])))
    for psi in sorted(psis):
        v = g.get(psi)
        if v and st.mean(x[0] for x in v) >= TARGET:
            return psi, st.mean(x[0] for x in v), st.median(x[1] for x in v)
    return None


def main():
    runs = []
    for f in sorted(glob.glob(os.path.join(E, "profile", "4a-lp-9.65m-*.csv"))):
        rows = list(csv.DictReader(open(f)))
        if not rows:
            continue
        ds, arm = rows[0]["dataset"], rows[0]["label"]
        psis = sorted({float(r["psi"]) for r in rows})
        for kind, qs in (("text", range(0, 100)), ("image", range(1000, 1100))):
            pick = suite_psi(ds, arm, qs, psis)
            if not pick:
                continue
            R = [r for r in rows if r["kind"] == kind and float(r["psi"]) == pick[0]]
            m = {k: st.mean(float(r[k] or 0) for r in R) for k in R[0] if k not in ("dataset", "label", "kind", "path")}
            m["unprof_med"] = st.median(float(r["unprof_us"]) for r in R)
            runs.append(dict(ds=ds, arm=arm, kind=kind, psi=pick[0], rec=pick[1], ms=pick[2], m=m))
    for kind in ("text", "image"):
        R = sorted([r for r in runs if r["kind"] == kind], key=lambda r: (r["ds"][-3:], ORDER.index(r["arm"]) if r["arm"] in ORDER else 9))
        print(f"\n### {kind} queries, recall {TARGET}\n")
        print("| | " + " | ".join(f"{r['ds'].replace('laion-p10-', '')} {r['arm'].replace('vx-', '')}" for r in R) + " |")
        print("|---" * (1 + len(R)) + "|")
        print("| psi (suite's mean recall) | " + " | ".join(f"{r['psi']:g} ({r['rec']:.3f})" for r in R) + " |")
        print("| suite's ms (median) | " + " | ".join(f"{r['ms']:.3g}" for r in R) + " |")
        print("| unprofiled us (median) | " + " | ".join(f"{r['m']['unprof_med']:.0f}" for r in R) + " |")
        for name, k in COUNTS:
            print(f"| {name} | " + " | ".join(f"{r['m'].get(k, 0):,.1f}" if r['m'].get(k, 0) < 1000 else f"{r['m'].get(k, 0):,.0f}" for r in R) + " |")
        print("| **profiled us (QUERY)** | " + " | ".join(f"**{r['m']['QUERY']:.0f}**" for r in R) + " |")
        for name, sl in PHASES:
            print(f"| {name} | " + " | ".join(f"{sum(r['m'][s] for s in sl):.0f} ({100 * sum(r['m'][s] for s in sl) / r['m']['QUERY']:.0f}%)" for r in R) + " |")
        oth = [r["m"]["QUERY"] - sum(r["m"][s] for _, sl in PHASES for s in sl) for r in R]
        print("| other | " + " | ".join(f"{o:.0f} ({100 * o / r['m']['QUERY']:.0f}%)" for o, r in zip(oth, R)) + " |")


main()
