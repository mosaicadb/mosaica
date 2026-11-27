# Counts of item 2's arms at recall 0.9 / 0.95 / 0.99, from lw.py's counts cache (interpolated linearly in recall
# between the bracketing psi, as lw.py does): groups set up, clusters opened (index path) and read directly, rows
# entering level 0 (candidates) and level 1, rows past level 1 (past_det, the two deterministic levels), stored vectors.
# usage: python3 counts_table.py INDEX [INDEX ...] [--fp 0cac144f42a4a1e0]
import glob, json, math, sys

FP = "0cac144f42a4a1e0"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if "--fp" in sys.argv:
    FP = sys.argv[sys.argv.index("--fp") + 1]
    args.remove(FP)


def at(rows, key, t):
    """lw.py's at_recall: between the bracketing psi, linear in recall, geometric in the quantity."""
    rows = sorted(rows, key=lambda r: r["psi"])
    for a, b in zip(rows, rows[1:]):
        if a["recall"] <= t <= b["recall"] and b["recall"] > a["recall"]:
            w = (t - a["recall"]) / (b["recall"] - a["recall"])
            lo, hi = max(a[key], 1e-12), max(b[key], 1e-12)
            return math.exp(math.log(lo) + w * (math.log(hi) - math.log(lo)))
    return float("nan")


print("| index | kind | recall | psi | groups set up | opened (index) | direct | candidates | entering level 1 | past level 1 | stored vectors |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for ix in args:
    for f in sorted(glob.glob(f"/home/user/liminal-data/bench/counts/{ix}__m0__{FP}__*.json")):
        d = json.load(open(f))
        rows = d["rows"]
        for r in rows:
            r["enter1"] = r["enter"][1]
        for t in (0.9, 0.95, 0.99):
            v = {k: at(rows, k, t) for k in ("psi", "groups", "index", "direct", "candidates", "enter1", "past_det", "full_reads")}
            print(f"| {ix} | {d['kind']} | {t} | {v['psi']:.2f} | {v['groups']:.1f} | {v['index']:.1f} | {v['direct']:.1f} | "
                  f"{v['candidates']:,.0f} | {v['enter1']:,.0f} | {v['past_det']:,.0f} | {v['full_reads']:,.0f} |")
