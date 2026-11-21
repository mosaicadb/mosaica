"""What the self-correcting order assumes, from study_region_order's dump (DIAG_OUT): per visible set, the shift
d_c = (visible mean score - mu_c) / sigma_c and scale r_c = (visible spread along q) / sigma_c of the first 48 clusters
by mu + 3 sigma of each query (clusters of more than 16 visible rows), against the one delta and rho the query learns.
Usage: shift_stats.py OUT_DIR"""
import gzip, os, sys
import numpy as np


def lines(path):
    return gzip.open(path + ".gz", "rt") if os.path.exists(path + ".gz") else open(path)

out = sys.argv[1]
cols = lines(f"{out}/clusters.tsv").readline().split()
rows = [l.rstrip("\n").split("\t") for l in lines(f"{out}/clusters.tsv")][1:]
est = [l.rstrip("\n").split("\t") for l in open(f"{out}/queries.tsv")][1:]
sets = list(dict.fromkeys(r[0] for r in rows))
pct = lambda v, p: np.percentile(v, p)
for s in sets:
    a = np.array([[float(x) for x in r[1:]] for r in rows if r[0] == s])
    c = {n: a[:, i] for i, n in enumerate(cols[1:])}
    q = c["q"].astype(int)
    d = (c["muv"] - c["mu"]) / c["sigma"]
    r = c["sdv"] / c["sigma"]
    share = c["nv"] / c["size"]
    print(f"\n== {s}: {len(d)} query-cluster pairs, {len(set(q))} queries")
    for name, v in (("shift d_c", d), ("scale r_c", r)):
        qm = np.array([v[q == i].mean() for i in sorted(set(q))])
        qv = np.array([v[q == i].var() for i in sorted(set(q))])
        tot = v.var()
        print(f"  {name}: mean {v.mean():+.3f} sd {v.std():.3f} (p10 {pct(v, 10):+.2f} p90 {pct(v, 90):+.2f}); variance across queries {qm.var() / tot if tot else 0:.0%}, across clusters within a query {qv.mean() / tot if tot else 0:.0%}")
    fr = {int(e[1]): (float(e[3]), float(e[4]), int(e[5])) for e in est if e[0] == s and e[2].startswith("SC frozen [")}
    ru = {int(e[1]): (float(e[3]), float(e[4])) for e in est if e[0] == s and e[2] == "SC running"}
    fd = np.array([fr[i][0] for i in sorted(fr)]); frho = np.array([fr[i][1] for i in sorted(fr)])
    print(f"  learnt by the frozen estimate (from {np.mean([fr[i][2] for i in fr]):.2f} clusters a query): delta p10/50/90 {pct(fd, 10):+.2f}/{pct(fd, 50):+.2f}/{pct(fd, 90):+.2f} sd {fd.std():.2f}; rho {pct(frho, 10):.2f}/{pct(frho, 50):.2f}/{pct(frho, 90):.2f} sd {frho.std():.2f}")
    for psi in (4.5, 7.0):
        e = fd + psi * frho
        print(f"    its stop multiplier delta + {psi} rho: p10/50/90 {pct(e, 10):.2f}/{pct(e, 50):.2f}/{pct(e, 90):.2f} sd {e.std():.2f}")
    rd = np.array([ru[i][0] for i in sorted(ru)]); rrho = np.array([ru[i][1] for i in sorted(ru)])
    print(f"  learnt from every cluster read (at the largest psi): delta sd {rd.std():.2f} median {np.median(rd):+.2f}; rho median {np.median(rrho):.2f} sd {rrho.std():.2f}")
    dq = np.array([fr[i][0] for i in q]); rq = np.array([fr[i][1] for i in q])
    qmean = np.array([d[q == i].mean() for i in q])
    rms = lambda v: float(np.sqrt(np.mean(v * v)))
    print(f"  error of a cluster's shift: against 0 {rms(d):.3f}; against the query's frozen delta {rms(d - dq):.3f}; against the query's own mean shift (the best one number can do) {rms(d - qmean):.3f}")
    rqmean = np.array([r[q == i].mean() for i in q])
    print(f"  error of a cluster's scale: against 1 {rms(r - 1):.3f}; against the frozen rho {rms(r - rq):.3f}; against the query's own mean {rms(r - rqmean):.3f}; against the radius ratio {rms(r - c['rr']):.3f}")
    print("  by visible share nv/n_c:   pairs   mean d    sd d  mean|d|   mean r    sd r   mean radius ratio")
    for lo, hi, lab in ((0, 0.1, "under 0.1"), (0.1, 0.5, "0.1 to 0.5"), (0.5, 0.9, "0.5 to 0.9"), (0.9, 0.9999, "0.9 to 1"), (0.9999, 2, "whole")):
        m = (share >= lo) & (share < hi)
        if m.sum():
            print(f"    {lab:<24} {m.sum():>6}  {d[m].mean():+.3f}  {d[m].std():.3f}  {np.abs(d[m]).mean():.3f}   {r[m].mean():.3f}  {r[m].std():.3f}   {c['rr'][m].mean():.3f}")
    cut = (share < 0.9999)
    print(f"  clusters cut (some but not all rows visible): {cut.mean():.0%} of pairs; holding {c['hits'][cut].sum() / max(c['hits'].sum(), 1):.0%} of the true top ten found in these clusters")
