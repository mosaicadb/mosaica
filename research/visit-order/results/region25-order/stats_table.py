"""One markdown row per dataset and visible set of what shift_stats.py prints in full: the clusters' shift and scale,
where their variance lies, and what the frozen estimate learns. Usage: stats_table.py OUT_ROOT SET... -- NAME..."""
import gzip, os, sys
import numpy as np


def lines(path):
    return gzip.open(path + ".gz", "rt") if os.path.exists(path + ".gz") else open(path)

a = sys.argv[1:]
root, sets, names = a[0], a[1:a.index("--")], a[a.index("--") + 1:]
print("| Set | Dataset | Shift d_c: mean, sd | Its variance between clusters of one query | Scale r_c: mean, sd | Its variance between clusters of one query | Frozen delta: p10/p50/p90 | Frozen rho: p10/p50/p90 | Stop multiplier delta + 7 rho: p10/p90 | Error of d_c against 0 / the frozen delta / the query's mean |")
print("|---|---|---|---|---|---|---|---|---|---|")
for s in sets:
    for ds in names:
        cols = lines(f"{root}/{ds}/clusters.tsv").readline().split()
        rows = np.array([[float(x) for x in l.split("\t")[1:]] for l in lines(f"{root}/{ds}/clusters.tsv") if l.startswith(s + "\t")])
        c = {n: rows[:, i] for i, n in enumerate(cols[1:])}
        q = c["q"].astype(int)
        d, r = (c["muv"] - c["mu"]) / c["sigma"], c["sdv"] / c["sigma"]
        within = lambda v: np.mean([v[q == i].var() for i in set(q)]) / v.var() if v.var() > 0 else 0
        est = [l.rstrip("\n").split("\t") for l in open(f"{root}/{ds}/queries.tsv") if l.startswith(s + "\t") and "\tSC frozen [" in l]
        fr = {int(e[1]): (float(e[3]), float(e[4])) for e in est}
        fd, frho = np.array([fr[i][0] for i in sorted(fr)]), np.array([fr[i][1] for i in sorted(fr)])
        p = lambda v: "/".join(f"{np.percentile(v, x):+.2f}" if v is fd else f"{np.percentile(v, x):.2f}" for x in (10, 50, 90))
        m = fd + 7 * frho
        rms = lambda v: float(np.sqrt(np.mean(v * v)))
        dq = np.array([fr[i][0] for i in q]); qm = np.array([d[q == i].mean() for i in q])
        print(f"| {s} | {ds} | {d.mean():+.2f}, {d.std():.2f} | {within(d):.0%} | {r.mean():.2f}, {r.std():.2f} | {within(r):.0%} | {p(fd)} | {p(frho)} | {np.percentile(m, 10):.1f}/{np.percentile(m, 90):.1f} | {rms(d):.2f} / {rms(d - dq):.2f} / {rms(d - qm):.2f} |")
