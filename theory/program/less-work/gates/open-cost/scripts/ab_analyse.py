# Part 2: the arms of ab.py against arm 0, at recall 0.9 and 0.95. Per pass, each arm's time (mean over queries, and
# median over queries) at a target recall, interpolated between the psi that bracket it (linear in recall, geometric
# in time, as analyse.py); the ratio to arm 0 in the same pass; over the passes, the median ratio, its range, and the
# half-width of a 95% t-interval on the mean of the log ratios (4 df for 5 passes): the smallest effect the passes
# resolve. Also identical ids (queries of 1,000 whose ten ids equal arm 0's) and recall per arm.
#   python3 ab_analyse.py out/ab_*.json
import json, math, sys, os
import numpy as np
T95 = {2: 12.71, 3: 4.30, 4: 3.18, 5: 2.78, 6: 2.57, 7: 2.45, 8: 2.36, 9: 2.31, 10: 2.26}
NAMES = {1: "O_CUT", 2: "O_STEP", 4: "O_PF", 8: "O_BUF", 15: "all four", 16: "O_RCP"}


def at(rec, tim, target):
    pts = sorted(zip(rec, tim))
    for (ra, ta), (rb, tb) in zip(pts, pts[1:]):
        if ra <= target <= rb:
            f = (target - ra) / max(rb - ra, 1e-12)
            return math.exp(math.log(ta) + f * (math.log(tb) - math.log(ta)))
    return None


def main():
    print("| index, queries | arm | recall @0.9: ratio to arm 0, median (range) [95% half-width] by mean time; by median time | @0.95: same | ids identical to arm 0 (of 1,000, per psi) | arm 0 time @0.9 / @0.95, µs (this machine) |")
    print("|---|---|---|---|---|---|")
    for fn in sys.argv[1:]:
        d = json.load(open(fn))
        name = f"{os.path.basename(d['index'])} {d['kind']}"
        arms, psis = d["arms"], d["psis"]
        rec = {a: [d["recall"][f"{a}/{p:g}"] for p in psis] for a in arms}
        base = {}
        for a in arms:
            cells = []
            for target in (0.9, 0.95):
                out = []
                for stat in ("mean", "median"):
                    rs = []
                    for P in d["passes"]:
                        ta = at(rec[a], [P[f"{a}/{p:g}"][stat] for p in psis], target)
                        t0 = at(rec[0], [P[f"0/{p:g}"][stat] for p in psis], target)
                        if ta and t0:
                            rs.append(ta / t0)
                            if a == 0 and stat == "mean":
                                base.setdefault(target, []).append(t0)
                    if not rs:
                        out.append("n/a")
                        continue
                    lr = np.log(rs)
                    hw = T95.get(len(rs), 2.0) * lr.std(ddof=1) / math.sqrt(len(rs)) if len(rs) > 1 else float("nan")
                    out.append(f"{np.median(rs):.3f} ({min(rs):.3f}–{max(rs):.3f}) [±{100 * hw:.1f}%]")
                cells.append("; ".join(out))
            same = ", ".join(str(d["same"][f"{a}/{p:g}"]) for p in psis)
            b = " / ".join(f"{np.median(base[t]):.0f}" if t in base else "n/a" for t in (0.9, 0.95)) if a == 0 else ""
            print(f"| {name} | {a} {NAMES.get(a, 'library')} | {cells[0]} | {cells[1]} | {same} (psi {', '.join(f'{p:g}' for p in psis)}) | {b} |")


main()
