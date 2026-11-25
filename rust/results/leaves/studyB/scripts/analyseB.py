# analyseB.py: study B's tables. Per size N and rows per cluster S (and with anchors, "a"), per seed: time to recall
# 0.9 / 0.95 / 0.99 (as analyse4a.py), then per configuration the geometric mean over seeds, the seeds' sd of the log,
# and the ratio to the best configuration at that N with its approximate standard error; exact and threshold medians.
# Phase 4a's runs with the same fits stand in where they exist (4.82M: 2,000 and 4,000 at seeds 0 and 1; 9.65M: 2,000
# with anchors and 8,000 at seeds 0 to 2, 2,356 at seed 0).
import math, os, statistics as st, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse4a import rows, curve, at, SUB  # noqa: E402

REUSE = {("lp-4.82m", "2000", 0): "vx-p2k-s0", ("lp-4.82m", "2000", 1): "vx-p2k-s1",
         ("lp-4.82m", "4000", 0): "vx-def-s0", ("lp-4.82m", "4000", 1): "vx-def-s1",
         ("lp-9.65m", "2000a", 0): "vx-p2k-s0", ("lp-9.65m", "2000a", 1): "vx-p2k-s1", ("lp-9.65m", "2000a", 2): "vx-p2k-s2",
         ("lp-9.65m", "8000", 0): "vx-def-s0", ("lp-9.65m", "8000", 1): "vx-def-s1", ("lp-9.65m", "8000", 2): "vx-def-s2",
         ("lp-9.65m", "2356", 0): "vx-p2356"}
CONFIGS = ["700", "1000", "1000a", "1500", "1500a", "2000", "2000a", "2356", "2356a", "3000", "4000", "8000"]
TARGETS = [0.9, 0.95, 0.99]


def runs(ds, c):
    out = []
    for s in range(5):
        a = REUSE.get((ds, c, s), f"vx-b{c}-s{s}")
        if any(r["type"] == "approx" for r in rows(ds, a)):
            out.append(a)
    return out


def main():
    for ds in sys.argv[1:]:
        print(f"\n### {ds}\n")
        res = {}
        for c in CONFIGS:
            arms = runs(ds, c)
            if not arms:
                continue
            for kind in ("text", "image"):
                for t in TARGETS:
                    v = [at(curve(ds, a, kind), t) for a in arms]
                    if all(v):
                        res[(c, kind, t)] = [math.log(x) for x in v]
        cs = [c for c in CONFIGS if any((c, k, t) in res for k in ("text", "image") for t in TARGETS)]
        print("Time to recall, ms: geometric mean over seeds (seeds; sd of the log in %), and the ratio to the best\n"
              "configuration at this N (with the standard error of that ratio in %).\n")
        print("| S | seeds | " + " | ".join(f"{k} {t}" for k in ("text", "image") for t in TARGETS) + " |")
        print("|---" * (2 + 6) + "|")
        best = {}
        for k in ("text", "image"):
            for t in TARGETS:
                m = [(np.mean(res[(c, k, t)]), c) for c in cs if (c, k, t) in res]
                if m:
                    best[(k, t)] = min(m)
        for c in cs:
            cells = []
            ns = 0
            for k in ("text", "image"):
                for t in TARGETS:
                    if (c, k, t) not in res:
                        cells.append("-")
                        continue
                    v = res[(c, k, t)]
                    ns = len(v)
                    bm, bc = best[(k, t)]
                    sd = np.std(v, ddof=1) if len(v) > 1 else float("nan")
                    bv = res[(bc, k, t)]
                    se = math.sqrt((np.var(v, ddof=1) / len(v) if len(v) > 1 else 0) + (np.var(bv, ddof=1) / len(bv) if len(bv) > 1 else 0))
                    cells.append(f"{math.exp(np.mean(v)):.3g} ({100 * sd:.0f}%) {math.exp(np.mean(v) - bm):.2f}±{100 * se:.0f}%")
            print(f"| {c} | {ns} | " + " | ".join(cells) + " |")
        print("\nExact k-NN (k 10) and threshold queries, median ms over the 200-query subset (mean over seeds)\n")
        qs = [("exact", '{"k":10}'), ("threshold", '{"share":0.0001}'), ("threshold", '{"share":0.01}')]
        print("| S | " + " | ".join(f"{q} {p} {k}" for q, p in qs for k in SUB) + " |")
        print("|---" * (1 + 6) + "|")
        for c in cs:
            cells = []
            for qt, par in qs:
                for kind in SUB:
                    v = []
                    for a in runs(ds, c):
                        m = [float(r["median_ms"]) for r in rows(ds, a) if r["type"] == qt and r["param"] == par and int(r["query"]) in SUB[kind]]
                        if m:
                            v.append(st.median(m))
                    cells.append(f"{np.mean(v):.3g}" if v else "-")
            print(f"| {c} | " + " | ".join(cells) + " |")


main()
