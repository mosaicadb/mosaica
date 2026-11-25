# slopes.py: time to recall 0.9 / 0.95 / 0.99 against N for each arm family of the leaves study (my runs in
# bench/suite/results/leaves-size), next to scale-size and scale-size-pc2000 (vexact-comp, read only), and each
# family's slope in N, log(t(9.65M) / t(N0)) / log(9.65M / N0), from N0 = 0.96M (and 0.48M for scale-size).
import csv, gzip, json, math, os, statistics as st
from collections import defaultdict

MINE = (os.path.expanduser("~") + "/code/liminal-leaves-env/bench/suite/results/leaves-size")
COMP = (os.path.expanduser("~") + "/code/vexact-comp/bench/suite/results")
PREP = (os.path.expanduser("~") + "/code/liminal-leaves-env/data/prep")
DSS = ["laion-p10-500k", "laion-p10-1m", "laion-p10-2m", "laion-p10-5m", "laion-p10-10m"]
KINDS = [("text", range(0, 100)), ("image", range(100, 200))]
TARGETS = [0.9, 0.95, 0.99]


def N(ds):
    return json.load(open(os.path.join(PREP, ds, "meta.json")))["N"]


def rows(path):
    for p in (path, path + ".gz"):
        if os.path.exists(p):
            return list(csv.DictReader(gzip.open(p, "rt") if p.endswith(".gz") else open(p)))
    return []


def approx(rs, qs):
    g = defaultdict(lambda: ([], []))
    for r in rs:
        if r["type"] == "approx" and r["filter"] == "none" and int(r["query"]) in qs:
            k = json.loads(r["param"])["psi"]
            g[k][0].append(float(r["median_ms"]))
            g[k][1].append(float(r["recall"]))
    return sorted((p, st.mean(rc), st.median(ms)) for p, (ms, rc) in g.items())


def interp(pts, t):
    for (_, r0, m0), (_, r1, m1) in zip(pts, pts[1:]):
        if r0 < t <= r1:
            return math.exp(math.log(m0) + (t - r0) / (r1 - r0) * (math.log(m1) - math.log(m0)))
    return None


def exact(rs, qt, par, qs):
    v = [float(r["median_ms"]) for r in rs if r["type"] == qt and r["filter"] == "none" and r["param"] == par and int(r["query"]) in qs]
    return st.median(v) if v else None


# each family: dataset -> (results file, label)
def mine(arm):
    return lambda ds: os.path.join(MINE, ds, f"{arm}.csv")


FAM = {
    "rule (2,000 / 2,000 / 4,000 / 8,000 per cluster)": {"laion-p10-500k": mine("vx-pc2000"), "laion-p10-1m": mine("vx-pc2000"), "laion-p10-2m": mine("vx-pc2000"),
                                                         "laion-p10-5m": mine("vx-pc4000"), "laion-p10-10m": mine("vx-pc8000")},
    "rule + 2,000-row leaves": {"laion-p10-500k": mine("vx-pc2000"), "laion-p10-1m": mine("vx-pc2000"), "laion-p10-2m": mine("vx-pc2000"),
                                "laion-p10-5m": mine("vx-pc4000-leaves"), "laion-p10-10m": mine("vx-pc8000-leaves")},
    "16,000-row parents + leaves": {d: mine("vx-pc16000-leaves") for d in DSS},
    "plain 2,000 (anchors at 9.65M)": {d: mine("vx-pc2000") for d in DSS},
    "plain 2,356 at 9.65M": {"laion-p10-500k": mine("vx-pc2000"), "laion-p10-1m": mine("vx-pc2000"), "laion-p10-2m": mine("vx-pc2000"), "laion-p10-5m": mine("vx-pc2000"),
                             "laion-p10-10m": mine("vx-pc2356")},
    "scale-size (default, ce07b42)": {d: (lambda d: lambda ds: os.path.join(COMP, "scale-size", ds, "vexact.csv"))(d) for d in DSS},
    "scale-size-pc2000": {d: (lambda ds: os.path.join(COMP, "scale-size-pc2000" if ds in ("laion-p10-5m", "laion-p10-10m") else "scale-size", ds, "vexact.csv")) for d in DSS},
}


def main():
    ns = {d: N(d) for d in DSS}
    print("| family | queries | recall | " + " | ".join(f"{ns[d] / 1e6:.2f}M" for d in DSS) + " | slope from 0.96M | slope from 0.48M |")
    print("|---" * (5 + len(DSS)) + "|")
    for fam, m in FAM.items():
        for kname, qs in KINDS:
            for t in TARGETS:
                ts = {}
                for d in DSS:
                    if d in m:
                        pts = approx(rows(m[d](d)), qs)
                        ts[d] = interp(pts, t) if pts else None
                cells = [f"{ts[d]:.3g}" if ts.get(d) else "-" for d in DSS]
                sl = lambda a: f"{math.log(ts['laion-p10-10m'] / ts[a]) / math.log(ns['laion-p10-10m'] / ns[a]):.2f}" if ts.get(a) and ts.get("laion-p10-10m") else "-"  # noqa: E731
                print(f"| {fam} | {kname} | {t} | " + " | ".join(cells) + f" | {sl('laion-p10-1m')} | {sl('laion-p10-500k')} |")
    print()
    print("Exact k-NN (k 10) and threshold, median ms:")
    print()
    print("| family | query | " + " | ".join(f"{ns[d] / 1e6:.2f}M" for d in DSS) + " | slope from 0.96M |")
    print("|---" * (3 + len(DSS)) + "|")
    for fam, m in FAM.items():
        for qt, par in (("exact", '{"k":10}'), ("threshold", '{"share":0.0001}'), ("threshold", '{"share":0.01}')):
            for kname, qs in KINDS:
                ts = {d: exact(rows(m[d](d)), qt, par, qs) if d in m else None for d in DSS}
                cells = [f"{ts[d]:.3g}" if ts.get(d) else "-" for d in DSS]
                sl = f"{math.log(ts['laion-p10-10m'] / ts['laion-p10-1m']) / math.log(ns['laion-p10-10m'] / ns['laion-p10-1m']):.2f}" if ts.get("laion-p10-1m") and ts.get("laion-p10-10m") else "-"
                print(f"| {fam} | {qt} {par} {kname} | " + " | ".join(cells) + f" | {sl} |")


main()
