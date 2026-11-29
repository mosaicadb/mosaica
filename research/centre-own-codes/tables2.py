# Recall-matched times of the widening-4 runs (results2/time.approx.csv[.gz]): per visible set and arm, each psi's
# mean recall@10 and the median and p90 over the queries of each query's median time (query and centre stage); then
# the time at recall 0.9, 0.95 and 0.97 by linear interpolation along psi between the two grid points that bracket it.
# usage: python3 tables2.py [results dir] > results2/tables.txt
import csv, collections, gzip, os, statistics as S, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results2")
p = os.path.join(R, "time.approx.csv")
rows = list(csv.DictReader(gzip.open(p + ".gz", "rt") if os.path.exists(p + ".gz") else open(p)))
def p90(v):
    v = sorted(v); return v[min(len(v) - 1, int(0.9 * len(v)))]
g = collections.defaultdict(list)
for r in rows: g[(r["vis"], r["arm"], float(r["psi"]))].append(r)
curves = collections.defaultdict(list)
print("## Per psi (us: median / p90 over the queries)\n")
print("| vis | psi | arm | recall | query | stage | read | scored |")
print("|---|---|---|---|---|---|---|---|")
for (vis, arm, psi), rs in sorted(g.items(), key=lambda x: (x[0][0], x[0][2], x[0][1] != "today")):
    f = lambda k: [float(r[k]) for r in rs]
    rec = sum(f("recall")) / len(rs)
    q, st = f("total_us"), f("stage_us")
    curves[(vis, arm)].append((psi, rec, S.median(q), p90(q), S.median(st), p90(st)))
    print(f"| {vis} | {psi} | {arm} | {rec:.3f} | {S.median(q):.1f} / {p90(q):.1f} | {S.median(st):.1f} / {p90(st):.1f} | {sum(f('read'))/len(rs):.1f} | {sum(f('scored'))/len(rs):.0f} |")
print("\n## At matched recall (linear in psi between the bracketing grid points)\n")
print("| vis | recall | arm | psi | query median | query p90 | stage median | stage p90 |")
print("|---|---|---|---|---|---|---|---|")
for vis in sorted({k[0] for k in curves}):
    for target in (0.9, 0.95, 0.97):
        for arm in ("today", "code"):
            c = sorted(curves[(vis, arm)])
            out = None
            for a, b in zip(c, c[1:]):
                if a[1] <= target <= b[1] and b[1] > a[1]:
                    t = (target - a[1]) / (b[1] - a[1])
                    out = [a[i] + t * (b[i] - a[i]) for i in range(6)]
                    break
            if out is None:
                print(f"| {vis} | {target} | {arm} | - | not bracketed | | | |")
            else:
                print(f"| {vis} | {target} | {arm} | {out[0]:.2f} | {out[2]:.0f} | {out[3]:.0f} | {out[4]:.1f} | {out[5]:.1f} |")
