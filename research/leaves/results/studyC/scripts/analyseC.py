# analyseC.py: study C's tables on GloVe (bench/suite/results/leaves-glove), as analyseB.py: per size and rows per
# cluster S, time to recall 0.9 / 0.95 / 0.99 per seed (1,000 queries; mean recall and the median over queries of each
# query's median ms per psi, log-linear between psi points), the geometric mean over seeds with the seeds' sd of the
# log, the ratio to the best S at that size with its standard error, and the ratio of the rule's S (1,500) to today's
# default (2,000); then exact and threshold medians over all 1,000 queries (mean over seeds), with the same two ratios.
import math, os, statistics as st, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyse4a as A  # noqa: E402

A.RES = (os.path.expanduser("~") + "/code/liminal-leaves-env/bench/suite/results/leaves-glove")
A.KINDS = {"glove": range(0, 1000)}
CONFIGS = ["200", "300", "500", "700", "1000", "1500", "2000", "3000"]
RULE, DEFAULT = "1500", "2000"
TARGETS = [0.9, 0.95, 0.99]


def runs(ds, c):
    return [a for a in (f"vx-c{c}-s{s}" for s in range(5)) if any(r["type"] == "approx" for r in A.rows(ds, a))]


def main():
    for ds in sys.argv[1:]:
        print(f"\n### {ds}\n")
        res = {}
        for c in CONFIGS:
            arms = runs(ds, c)
            for t in TARGETS:
                v = [A.at(A.curve(ds, a, "glove"), t) for a in arms]
                if arms and all(v):
                    res[(c, t)] = [math.log(x) for x in v]
        cs = [c for c in CONFIGS if any((c, t) in res for t in TARGETS)]
        best = {t: min((np.mean(res[(c, t)]), c) for c in cs if (c, t) in res) for t in TARGETS if any((c, t) in res for c in cs)}
        print("Approximate k-NN, time to recall 0.9 / 0.95 / 0.99: ms, geometric mean over seeds (sd of the log in %), "
              "and the ratio to the best S here (± its standard error)\n")
        print("| S | seeds | " + " | ".join(f"recall {t}" for t in TARGETS) + " |")
        print("|---" * 5 + "|")
        for c in cs:
            cells, ns = [], 0
            for t in TARGETS:
                if (c, t) not in res:
                    cells.append("-")
                    continue
                v = res[(c, t)]
                ns = len(v)
                bm, bc = best[t]
                bv = res[(bc, t)]
                sd = np.std(v, ddof=1) if len(v) > 1 else float("nan")
                se = math.sqrt((np.var(v, ddof=1) / len(v) if len(v) > 1 else 0) + (np.var(bv, ddof=1) / len(bv) if len(bv) > 1 else 0))
                cells.append(f"{math.exp(np.mean(v)):.3g} ({100 * sd:.0f}%) {math.exp(np.mean(v) - bm):.2f}±{100 * se:.0f}%")
            print(f"| {c} | {ns} | " + " | ".join(cells) + " |")
        rd = [f"{math.exp(np.mean(res[(RULE, t)]) - np.mean(res[(DEFAULT, t)])):.2f}" if (RULE, t) in res and (DEFAULT, t) in res else "-" for t in TARGETS]
        print(f"\nRule ({RULE}) / today's default ({DEFAULT}), approximate: {' / '.join(rd)}\n")
        qs = [("exact", '{"k":10}'), ("threshold", '{"share":0.0001}'), ("threshold", '{"share":0.01}')]
        print("Exact k-NN (k 10) and threshold queries: median ms over the 1,000 queries (mean over seeds), and the ratio "
              "to the fastest S here\n")
        print("| S | " + " | ".join(f"{q} {p}" for q, p in qs) + " |")
        print("|---" * 4 + "|")
        med = {}
        for c in cs:
            for qt, par in qs:
                v = []
                for a in runs(ds, c):
                    m = [float(r["median_ms"]) for r in A.rows(ds, a) if r["type"] == qt and r["param"] == par]
                    if m:
                        v.append(st.median(m))
                if v:
                    med[(c, qt, par)] = np.mean(v)
        for c in cs:
            cells = []
            for qt, par in qs:
                if (c, qt, par) not in med:
                    cells.append("-")
                    continue
                b = min(med[(x, qt, par)] for x in cs if (x, qt, par) in med)
                cells.append(f"{med[(c, qt, par)]:.3g} ({med[(c, qt, par)] / b:.2f})")
            print(f"| {c} | " + " | ".join(cells) + " |")
        rd = [f"{med[(RULE, q, p)] / med[(DEFAULT, q, p)]:.2f}" if (RULE, q, p) in med and (DEFAULT, q, p) in med else "-" for q, p in qs]
        print(f"\nRule ({RULE}) / today's default ({DEFAULT}), exact / threshold 0.0001 / threshold 0.01: {' / '.join(rd)}")


main()
