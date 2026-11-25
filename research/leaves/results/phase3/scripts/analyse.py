# analyse.py SUITE [DATASET ...]: the leaves study's tables from my suite copy's results.
# Approximate k-NN: per psi, the mean recall and the median over queries of each query's median ms; the time at recall
# t log-linear between the psi points either side (as plot_scale.interp_at), and the fastest grid point reaching t.
# Exact k-NN and threshold: the median over queries of the per-query median ms. laion-p10 queries 0-99 are text,
# 100-199 image; the compare datasets' queries are one kind.
import csv, json, math, os, statistics as st, sys
from collections import defaultdict

ROOT = (os.path.expanduser("~") + "/code/liminal-leaves-env/bench/suite/results")
ARMS = __import__("os").environ["ARMS"].split(",") if "ARMS" in __import__("os").environ else ["vx-pc2000", "vx-pc8000", "vx-pc8000-leaves", "vx-pc16000", "vx-pc16000-leaves", "vx-pc8000-leafcut", "vx-pc16000-leafcut", "vx-pc4000", "vx-pc4000-leaves", "vx-pc2356", "vx-lf8000", "vx-pc8000-leaves-bounds"]
TARGETS = [0.9, 0.95, 0.99]


def rows(suite, ds, arm):
    p = os.path.join(ROOT, suite, ds, f"{arm}.csv")
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def kinds(ds):
    if ds.startswith("laion-p10"):
        return [("text", range(0, 100)), ("image", range(100, 200))]
    return [("all", range(0, 10 ** 6))]


def approx_cells(rs, filt, qs):
    g = defaultdict(lambda: ([], []))
    for r in rs:
        if r["type"] == "approx" and r["filter"] == filt and int(r["query"]) in qs:
            k = json.loads(r["param"])["psi"]
            g[k][0].append(float(r["median_ms"]))
            g[k][1].append(float(r["recall"]))
    return sorted((psi, st.mean(rc), st.median(ms)) for psi, (ms, rc) in g.items())


def interp(pts, t):
    for (_, r0, m0), (_, r1, m1) in zip(pts, pts[1:]):
        if r0 < t <= r1:
            return math.exp(math.log(m0) + (t - r0) / (r1 - r0) * (math.log(m1) - math.log(m0)))
    if pts and pts[0][1] >= t:
        return pts[0][2]
    return None


def fastest(pts, t):
    ok = [ms for _, rc, ms in pts if rc >= t]
    return min(ok) if ok else None


def exact_cells(rs, qt, filt, qs):
    g = defaultdict(list)
    for r in rs:
        if r["type"] == qt and r["filter"] == filt and int(r["query"]) in qs:
            g[r["param"]].append(float(r["median_ms"]))
    return {k: st.median(v) for k, v in g.items()}


def fmt(x, base=None):
    if x is None:
        return "-"
    s = f"{x:.3g}"
    if base:
        s += f" ({x / base:.2f})"
    return s


def main():
    suite = sys.argv[1]
    dss = sys.argv[2:] or sorted(os.listdir(os.path.join(ROOT, suite)))
    for ds in dss:
        data = {a: rows(suite, ds, a) for a in ARMS}
        arms = [a for a in ARMS if data[a]]
        if not arms:
            continue
        filts = sorted({r["filter"] for a in arms for r in data[a]}, key=lambda f: ["none", "random-25", "region-25", "random-1", "region-1"].index(f) if f in ["none", "random-25", "region-25", "random-1", "region-1"] else 9)
        print(f"\n## {ds}\n")
        print("Approximate k-NN, k = 10: ms at mean recall 0.9 / 0.95 / 0.99, interpolated (fastest grid point in brackets); ratio to vx-pc2000.\n")
        print("| filter | queries | " + " | ".join(arms) + " |")
        print("|---" * (2 + len(arms)) + "|")
        for f in filts:
            for kname, qs in kinds(ds):
                cv = {a: approx_cells(data[a], f, qs) for a in arms}
                if not any(cv.values()):
                    continue
                cells = []
                for a in arms:
                    parts = []
                    for t in TARGETS:
                        x, b = interp(cv[a], t), interp(cv.get("vx-pc2000", []), t)
                        parts.append(fmt(x) + (f" ({x / b:.2f})" if x and b and a != "vx-pc2000" else ""))
                    cells.append(" / ".join(parts))
                print(f"| {f} | {kname} | " + " | ".join(cells) + " |")
        print("\nRecall at each psi (mean), text/image or all:\n")
        for f in filts:
            for kname, qs in kinds(ds):
                for a in arms:
                    pts = approx_cells(data[a], f, qs)
                    if pts:
                        print(f"- {f} {kname} {a}: " + ", ".join(f"{p:g}:{rc:.3f}/{ms:.3g}" for p, rc, ms in pts))
        print("\nExact k-NN (k 10) and threshold, median ms; ratio to vx-pc2000.\n")
        print("| type | param | filter | queries | " + " | ".join(arms) + " |")
        print("|---" * (4 + len(arms)) + "|")
        for qt in ("exact", "threshold"):
            for f in filts:
                for kname, qs in kinds(ds):
                    cc = {a: exact_cells(data[a], qt, f, qs) for a in arms}
                    for par in sorted({p for a in arms for p in cc[a]}):
                        b = cc.get("vx-pc2000", {}).get(par)
                        print(f"| {qt} | {par} | {f} | {kname} | " + " | ".join(fmt(cc[a].get(par), b if a != "vx-pc2000" else None) for a in arms) + " |")
        p = os.path.join(ROOT, suite, ds, "builds.csv")
        if os.path.exists(p):
            print("\nBuilds:\n")
            print("| arm | status | build_s | index_gib | peak_rss_gib | detail |")
            print("|---|---|---|---|---|---|")
            for r in csv.DictReader(open(p)):
                print(f"| {r['system']} | {r['status']} | {r['build_s']} | {r['index_gib']} | {r['peak_rss_gib']} | {r['detail']} |")


main()
