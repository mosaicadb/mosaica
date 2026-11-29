# Tables for REPORT.md from the runs' covering.json and counted.json (common.py's layout). Prints markdown.
# usage: python3 -I report.py > tables.md
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

TN = ["k = 10", "k = 100", "share 1e-4", "share 1e-2"]


def fits():
    out = []
    for fd in sorted(glob.glob(os.path.join(C.DATA, "*", "fit_*"))):
        if not os.path.exists(os.path.join(fd, "meta.json")):
            continue  # a fit still running
        m = json.load(open(os.path.join(fd, "meta.json")))
        cov = json.load(open(os.path.join(fd, "covering.json"))) if os.path.exists(os.path.join(fd, "covering.json")) else None
        cnt = json.load(open(os.path.join(fd, "counted.json"))) if os.path.exists(os.path.join(fd, "counted.json")) else None
        out.append((m, cov, cnt))
    return sorted(out, key=lambda x: (x[0]["ds"], x[0]["N"]))


def order_key(name):
    m = re.match(r"([a-z]+)-(\d+)$", name)
    cons = ["kmeans", "snapped", "fps", "random", "centres"]
    if m and m.group(1) in cons:
        return (0, int(m.group(2)), cons.index(m.group(1)))
    return (1, 0, name)


def covering_tables(F):
    print("## Phase 0: the angle to the nearest anchor (degrees; median, 90th, 99th percentile)\n")
    for m, cov, _ in F:
        if not cov or m["ds"] == "laion" and m["size"] != "laion-p10-1m":
            continue
        kinds = [k for k in cov["sets"][next(iter(cov["sets"]))] if k != "A"]
        print(f"**{m['size']}** (N {m['N']:,}, K {m['K']:,})\n")
        print("| anchors | A | " + " | ".join(kinds) + " |")
        print("|---|---|" + "---|" * len(kinds))
        for n in sorted(cov["sets"], key=order_key):
            v = cov["sets"][n]
            print(f"| {n} | {v['A']} | " + " | ".join(
                f"{v[k]['theta'][1]:.1f}, {v[k]['theta'][2]:.1f}, {v[k]['theta'][3]:.1f}" for k in kinds) + " |")
        print()
        fit = {k: v for k, v in cov["d_fit"].items()}
        print("Covering dimension (1 − cos θ_median ∝ A^(−2/d)): " +
              "; ".join(f"{k} {v['d']}" for k, v in fit.items()) + "\n")
        print("Coarse ranking (share of queries whose anchor changes; most degrees lost), centres as anchors: " +
              "; ".join(f"{k}: f16 {cov['sets'][f'centres-{m[chr(75)]}'][k]['changed_f16']:.3f}, "
                        f"int8 {cov['sets'][f'centres-{m[chr(75)]}'][k]['changed_int8']:.3f} "
                        f"({cov['sets'][f'centres-{m[chr(75)]}'][k]['lost_int8_deg_max']:.2f}°)" for k in kinds) + "\n")


def counted_tables(F):
    print("## Phase 1: rows the first pass leaves undecided, and the share the table removes\n")
    print("Value = 1 − undecided(arm) / undecided(centre bound alone), mean over queries, per threshold.\n")
    for m, _, cnt in F:
        if not cnt or m["ds"] == "laion" and m["size"] != "laion-p10-1m":
            continue
        print(f"**{m['size']}** (N {m['N']:,}, K {m['K']:,}; {cnt['nq_per_kind']} queries a kind; "
              f"bound violations {sum(cnt['violations'].values())})\n")
        kinds = list(cnt["arms"]["none"])
        for k in kinds:
            print(f"*{k} queries*\n")
            print("| arm | θ median | undecided, k = 10 | value: " + " | ".join(TN) + " | clusters left open, k = 10 |")
            print("|---|---|---|" + "---|" * len(TN) + "---|")
            for arm in sorted(cnt["arms"], key=lambda a: (("@" in a) + 2 * ("#" in a), order_key(a.split("@")[0].split("#")[0]), a)):
                v = cnt["arms"][arm][k]
                th = "" if v["theta_median"] is None else f"{v['theta_median']:.1f}"
                print(f"| {arm} | {th} | {v['undecided'][0]:.3f} | " + " | ".join(f"{x:+.3f}" for x in v["value_vs_none"])
                      + f" | {v['opened'][0]:.3f} |")
            print()


def scaling_table(F):
    print("## Phase 2: value at k = 10 against N (LAION image queries)\n")
    rows = [(m, cnt) for m, _, cnt in F if m["ds"] == "laion" and cnt and "image" in cnt["arms"]["none"]]
    arms = sorted({a for _, c in rows for a in c["arms"] if re.match(r"(kmeans|snapped)-\d+$", a)}, key=order_key)
    print("| N | K | undecided, centre bound | " + " | ".join(arms) + " | all centres |")
    print("|---|---|---|" + "---|" * (len(arms) + 1))
    for m, c in rows:
        cells = []
        for a in arms:
            cells.append(f"{c['arms'][a]['image']['value_vs_none'][0]:+.3f}" if a in c["arms"] else "")
        ca = f"centres-{m['K']}"
        print(f"| {m['N']:,} | {m['K']:,} | {c['arms']['none']['image']['undecided'][0]:.3f} | " + " | ".join(cells)
              + f" | {c['arms'][ca]['image']['value_vs_none'][0]:+.3f} |")
    print()


def ladder_table():
    print("## Phase 2b: the per-row ladder (LAION image queries; ladder.py)\n")
    print("| N | fit seed | K | arm | first-pass rows undecided, k = 10 / 100 | ladder coordinates per row, k = 10 / 100 | "
          "saved vs no table, k = 10 / 100 |")
    print("|---|---|---|---|---|---|---|")
    cen = []
    for fd in sorted(glob.glob(os.path.join(C.DATA, "laion", "fit_*", "ladder.json")), key=lambda p: json.load(open(p))["N"]):
        d = json.load(open(fd))
        seed = d["meta"]["seed"]
        k = d["kinds"]["image"]
        for arm, v in k["arms"].items():
            f = lambda x, r: " / ".join(f"{y:.{r}f}" for y in x)  # noqa: E731
            print(f"| {d['N']:,} | {seed} | {d['K']:,} | {arm} | {f(v['undecided'], 3)} | {f(v['coords_per_row'], 2)} | "
                  f"{f([100 * y for y in v['coords_vs_none']], 1)}% |")
        for arm, v in k.get("centres_in_blocks", {}).items():
            cen.append((d["N"], seed, arm, v))
        print(f"| | | | violations | first pass {sum(d['violations']['first'].values())}, ladder {d['violations']['ladder']} "
              f"of {d['violations']['ladder_checks']:,}, centres {d['violations']['centres']} | | |")
    print("\n### Centres read in blocks: the share of K n centre coordinates the first pass needs to decide as exact centres "
          "do (k = 10 / 100)\n")
    print("| N | fit seed | arm | share of the exact centre reads | clusters needing the exact centre |")
    print("|---|---|---|---|---|")
    for N, seed, arm, v in cen:
        print(f"| {N:,} | {seed} | {arm} | {' / '.join(f'{x:.3f}' for x in v['share_of_exact'])} | "
              f"{' / '.join(f'{x:.3f}' for x in v['clusters_needing_exact'])} |")
    print()


if __name__ == "__main__":
    F = fits()
    covering_tables(F)
    counted_tables(F)
    scaling_table(F)
    ladder_table()
