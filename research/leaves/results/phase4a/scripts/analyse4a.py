# analyse4a.py: phase 4a's tables from bench/suite/results/leaves-val: time to recall 0.9 / 0.95 / 0.99 per arm, size,
# seed and query kind (1,000 queries each; mean recall and the median over queries of each query's median ms per psi,
# log-linear between psi points; "-" where psi 8 does not reach the target, never extrapolated); the ratios of the
# leaves to plain 2,000-row clusters and to the default, seed by seed, with their mean and range; exact and threshold
# medians on the 200-query subset; slopes in N from 0.96M to 9.65M with their spread over builds.
import csv, json, math, os, statistics as st, sys
from collections import defaultdict
import numpy as np

RES = (os.path.expanduser("~") + "/code/liminal-leaves-env/bench/suite/results/leaves-val")
N = {"lp-0.48m": 482332, "lp-0.96m": 964673, "lp-1.93m": 1929345, "lp-2.5m": 2508140, "lp-4.82m": 4823354,
     "lp-7.5m": 7524427, "lp-9.65m": 9646707}
DSS = list(N)
KINDS = {"text": range(0, 1000), "image": range(1000, 2000)}
SUB = {"text": range(0, 100), "image": range(1000, 1100)}
TARGETS = [0.9, 0.95, 0.99]
_cache = {}


def rows(ds, arm):
    p = os.path.join(RES, ds, f"{arm}.csv")
    if p not in _cache:
        _cache[p] = list(csv.DictReader(open(p))) if os.path.exists(p) else []
    return _cache[p]


def curve(ds, arm, kind):
    g = defaultdict(lambda: ([], []))
    for r in rows(ds, arm):
        if r["type"] == "approx" and int(r["query"]) in KINDS[kind]:
            p = json.loads(r["param"])["psi"]
            g[p][0].append(float(r["median_ms"]))
            g[p][1].append(float(r["recall"]))
    return sorted((p, st.mean(rc), st.median(ms)) for p, (ms, rc) in g.items())


def at(pts, t):
    for (_, r0, m0), (_, r1, m1) in zip(pts, pts[1:]):
        if r0 < t <= r1:
            return math.exp(math.log(m0) + (t - r0) / (r1 - r0) * (math.log(m1) - math.log(m0)))
    if pts and pts[0][1] >= t:
        return pts[0][2]
    return None


def rule(n):
    return 2000 * 2 ** max(0, math.ceil(math.log2(n / 1e6) / 2 - 0.5))


def arm(ds, fam, s):
    """The run that stands for family fam, seed s, at ds (below the rule's 2,000, every family is the default's s0)."""
    if fam == "p2356":
        return "vx-p2356" if ds == "lp-9.65m" else None
    if fam == "p2l":
        return "vx-p2l-s0" if ds == "lp-9.65m" and s == 0 else None
    if rule(N[ds]) <= 2000:
        return "vx-def-s0" if s == 0 else None
    return f"vx-{fam}-s{s}"


def t2r(ds, fam, s, kind, t):
    a = arm(ds, fam, s)
    return at(curve(ds, a, kind), t) if a and rows(ds, a) else None


def fmt(x):
    return "-" if x is None else f"{x:.3g}"


def main():
    fams = ["def", "lf", "p2k", "p2356", "p2l"]
    out = ["## Time to recall 0.9 / 0.95 / 0.99, ms (mean over builds; [min, max] where more than one build)", ""]
    out += ["| size | kind | " + " | ".join(fams) + " |", "|---" * (2 + len(fams)) + "|"]
    for ds in DSS:
        for kind in KINDS:
            cells = []
            for fam in fams:
                parts = []
                for t in TARGETS:
                    v = [t2r(ds, fam, s, kind, t) for s in range(3)]
                    v = [x for x in v if x]
                    nb = len([s for s in range(3) if arm(ds, fam, s) and rows(ds, arm(ds, fam, s))])
                    if not nb:
                        parts.append("")
                    elif len(v) < nb:
                        parts.append("-")
                    else:
                        parts.append(fmt(np.mean(v)) + (f" [{min(v):.3g}, {max(v):.3g}]" if len(v) > 1 else ""))
                cells.append(" / ".join(parts) if any(parts) else "")
            out.append(f"| {ds} | {kind} | " + " | ".join(cells) + " |")
    out += ["", "## Ratios, seed by seed: mean [min, max] over builds, at recall 0.9 / 0.95 / 0.99", ""]
    pairs = [("lf", "p2k"), ("lf", "def"), ("p2k", "def"), ("lf", "p2356"), ("p2l", "p2k"), ("lf", "p2l")]
    out += ["| size | kind | " + " | ".join(f"{a} / {b}" for a, b in pairs) + " |", "|---" * (2 + len(pairs)) + "|"]
    for ds in DSS:
        if rule(N[ds]) <= 2000:
            continue
        for kind in KINDS:
            cells = []
            for a, b in pairs:
                parts = []
                for t in TARGETS:
                    rs = []
                    for s in range(3):
                        sa, sb = (0 if a in ("p2356", "p2l") else s), (0 if b in ("p2356", "p2l") else s)
                        x, y = t2r(ds, a, sa, kind, t), t2r(ds, b, sb, kind, t)
                        if x and y and arm(ds, a, sa) and arm(ds, b, sb):
                            rs.append(x / y)
                    if a in ("p2356", "p2l") or b in ("p2356", "p2l"):
                        rs = rs[:1] if (a in ("p2356", "p2l") and b in ("p2356", "p2l")) else rs
                    parts.append("-" if not rs else f"{np.mean(rs):.2f}" + (f" [{min(rs):.2f}, {max(rs):.2f}]" if len(rs) > 1 else ""))
                cells.append(" / ".join(parts))
            out.append(f"| {ds} | {kind} | " + " | ".join(cells) + " |")
    out += ["", "## Exact k-NN (k 10) and threshold queries, median ms over the 200-query subset (mean over builds)", ""]
    qs = [("exact", '{"k":10}'), ("threshold", '{"share":0.0001}'), ("threshold", '{"share":0.01}')]
    out += ["| size | query | kind | " + " | ".join(fams) + " |", "|---" * (3 + len(fams)) + "|"]
    for ds in DSS:
        for qt, par in qs:
            for kind in SUB:
                cells = []
                for fam in fams:
                    v = []
                    for s in range(3):
                        a = arm(ds, fam, s)
                        if a and rows(ds, a):
                            m = [float(r["median_ms"]) for r in rows(ds, a) if r["type"] == qt and r["param"] == par and int(r["query"]) in SUB[kind]]
                            if m:
                                v.append(st.median(m))
                    cells.append(fmt(np.mean(v)) if v else "")
                out.append(f"| {ds} | {qt} {par} | {kind} | " + " | ".join(cells) + " |")
    out += ["", "## Slopes in N, 0.96M to 9.65M: the endpoint slope per 9.65M build (mean [min, max]), and the least-squares",
            "slope over every size and build with its 95% interval", ""]
    out += ["| family | kind | recall | endpoint slope | fitted slope (95% interval), points |", "|---|---|---|---|---|"]
    for fam in ("def", "lf", "p2k"):
        for kind in KINDS:
            for t in TARGETS:
                t0 = t2r("lp-0.96m", fam, 0, kind, t)
                ends = [math.log(x / t0) / math.log(N["lp-9.65m"] / N["lp-0.96m"]) for s in range(3)
                        if t0 and (x := t2r("lp-9.65m", fam, s, kind, t))]
                X, Y = [], []
                for ds in DSS[1:]:
                    for s in range(3):
                        x = t2r(ds, fam, s, kind, t)
                        if x:
                            X.append(math.log(N[ds]))
                            Y.append(math.log(x))
                fit = "-"
                if len(X) > 2:
                    X, Y = np.array(X), np.array(Y)
                    A = np.vstack([np.ones_like(X), X]).T
                    b, res, *_ = np.linalg.lstsq(A, Y, rcond=None)
                    s2 = float(((A @ b - Y) ** 2).sum()) / (len(X) - 2)
                    se = math.sqrt(s2 / float(((X - X.mean()) ** 2).sum()))
                    from scipy.stats import t as tdist
                    h = tdist.ppf(0.975, len(X) - 2) * se
                    fit = f"{b[1]:.2f} ({b[1] - h:.2f} to {b[1] + h:.2f}), {len(X)}"
                e = "-" if not ends else f"{np.mean(ends):.2f}" + (f" [{min(ends):.2f}, {max(ends):.2f}]" if len(ends) > 1 else "")
                out.append(f"| {fam} | {kind} | {t} | {e} | {fit} |")
    print("\n".join(out))


main()
