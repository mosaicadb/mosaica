# Tables of the third slot (results3/paths.paths.csv): per path (threshold, one-price stop, today's stop), visible set,
# arm and setting, the mean quality (answer recall of the 1% threshold, recall@10 of k-NN) and the median and p90 over
# the queries of each query's median time; then each arm's time at matched quality, interpolated linearly along its
# grid between the two points that bracket the target. usage: python3 tables3.py [results dir] > results3/tables.txt
import collections, csv, gzip, os, statistics as S, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results3")
p = os.path.join(R, "paths.paths.csv")
rows = list(csv.DictReader(gzip.open(p + ".gz", "rt") if os.path.exists(p + ".gz") else open(p)))
def p90(v):
    v = sorted(v); return v[min(len(v) - 1, int(0.9 * len(v)))]
g = collections.defaultdict(list)
for r in rows:
    g[(r["path"], r["vis"], r["arm"], float(r["setting"].split("@")[0]))].append(r)
curves = collections.defaultdict(list)
print("## Per setting (us: median / p90 over the queries)\n")
print("| path | vis | setting | arm | quality | time | scored | read | routes |")
print("|---|---|---|---|---|---|---|---|---|")
for (path, vis, arm, x), rs in sorted(g.items(), key=lambda k: (k[0][0], k[0][1], k[0][3], k[0][2] != "today")):
    q = sum(float(r["quality"]) for r in rs) / len(rs)
    t = [float(r["total_us"]) for r in rs]
    routes = dict(collections.Counter(r["route"] for r in rs))
    curves[(path, vis, arm)].append((x, q, S.median(t), p90(t)))
    print(f"| {path} | {vis} | {x} | {arm} | {q:.4f} | {S.median(t):.1f} / {p90(t):.1f} | {sum(int(r['scored']) for r in rs)/len(rs):.0f} | {sum(int(r['read']) for r in rs)/len(rs):.1f} | {routes} |")
print("\n## At matched quality\n")
print("| path | vis | target | arm | setting | time median | time p90 |")
print("|---|---|---|---|---|---|---|")
targets = {"threshold": (0.9, 0.95, 0.97, 0.99), "oneprice": (0.9, 0.95, 0.97), "today": (0.9, 0.95, 0.97)}
for (path, vis, arm), c in sorted(curves.items(), key=lambda k: (k[0][0], k[0][1], k[0][2] != "today")):
    c.sort()
    for tq in targets[path]:
        out = None
        for a, b in zip(c, c[1:]):
            if a[1] <= tq <= b[1] and b[1] > a[1]:
                f = (tq - a[1]) / (b[1] - a[1])
                out = [a[i] + f * (b[i] - a[i]) for i in range(4)]
                break
        print(f"| {path} | {vis} | {tq} | {arm} | " + ("- | not bracketed | |" if out is None else f"{out[0]:.2f} | {out[2]:.0f} | {out[3]:.0f} |"))
