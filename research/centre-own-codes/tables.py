# Tables of the centre-own-codes measurements from results/*.csv (python3 tables.py [results dir] > results/tables.txt).
import csv, collections, gzip, statistics as S, sys, os
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
def load(n):
    p = os.path.join(R, n)
    if os.path.exists(p + ".gz"):
        return list(csv.DictReader(gzip.open(p + ".gz", "rt")))
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []
def p90(v):
    v = sorted(v); return v[min(len(v) - 1, int(0.9 * len(v)))]
def mean(v): return sum(v) / len(v)

print("## Counts (no timing)\n")
rows = load("counts.approx.csv")
g = collections.defaultdict(list)
for r in rows: g[(r["vis"], r["variant"], float(r["psi"]), r["arm"])].append(r)
print("| vis | variant | psi | recall today | recall code | read today | read code | first same | order same | scored |")
print("|---|---|---|---|---|---|---|---|---|---|")
for (vis, v, psi, arm), rs in sorted(g.items()):
    if arm != "code": continue
    t = g[(vis, v, psi, "today")]
    print(f"| {vis} | {v} | {psi} | {mean([float(r['recall']) for r in t]):.3f} | {mean([float(r['recall']) for r in rs]):.3f} | {mean([int(r['read']) for r in t]):.1f} | {mean([int(r['read']) for r in rs]):.1f} | {mean([r['first_same']=='true' for r in rs]):.2f} | {mean([r['read_same']=='true' for r in rs]):.2f} | {mean([int(r['scored']) for r in rs]):.0f} |")
c = load("counts.calib.csv")
g = collections.defaultdict(list)
for r in c: g[r["variant"]].append(r)
print("\n| variant | rms z | P(|z|>2) | P(|z|>3) | P(|z|>4) | max |z| | mean tau | sd q.m |")
print("|---|---|---|---|---|---|---|---|")
for v, rs in g.items():
    f = lambda k: mean([float(r[k]) for r in rs])
    print(f"| {v} | {f('rms_z'):.3f} | {f('p_z2'):.4f} | {f('p_z3'):.5f} | {f('p_z4'):.5f} | {max(float(r['max_z']) for r in rs):.2f} | {f('mean_tau'):.2e} | {f('sd_qm'):.3f} |")

print("\n## Timing, approximate k-NN (us; median / p90 over the queries of each query's median of the runs)\n")
rows = load("time.approx.csv")
g = collections.defaultdict(list)
for r in rows: g[(r["vis"], r["variant"], float(r["psi"]), r["arm"])].append(r)
print("| vis | variant | psi | arm | recall | query | stage (plan+spread+order) | plan | code scan | survivors' scores | stream | read | scored |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for (vis, v, psi, arm), rs in sorted(g.items(), key=lambda x: (x[0][0], float(x[0][2]), x[0][1], x[0][3] != "today")):
    f = lambda k: [float(r[k]) for r in rs]
    print(f"| {vis} | {v} | {psi} | {arm} | {mean(f('recall')):.3f} | {S.median(f('total_us')):.1f} / {p90(f('total_us')):.1f} | {S.median(f('stage_us')):.1f} / {p90(f('stage_us')):.1f} | {S.median(f('plan_us')):.1f} | {S.median(f('ccode_us')):.1f} | {S.median(f('cexact_us')):.1f} | {S.median(f('stream_us')):.1f} | {mean(f('read')):.1f} | {mean(f('scored')):.0f} |")
for n in ["time.exact.csv", "exact-none.exact.csv"]:
    rows = load(n)
    if not rows: continue
    print(f"\n## Exact k-NN, k = 10 ({n})\n")
    print("| vis | arm | queries | total median / p90 (us) | recall | answers same | f64 cuts | settled |")
    print("|---|---|---|---|---|---|---|---|")
    for arm in ["today", "code"]:
        rs = [r for r in rows if r["arm"] == arm]
        t = [float(r["total_us"]) for r in rs]
        print(f"| {rs[0]['vis']} | {arm} | {len(rs)} | {S.median(t):.0f} / {p90(t):.0f} | {mean([float(r['recall']) for r in rs]):.3f} | {all(r['same']=='true' for r in rs)} | {mean([int(r['cut_qm']) for r in rs]):.0f} | {mean([int(r['cut_settled']) for r in rs]):.1f} |")
