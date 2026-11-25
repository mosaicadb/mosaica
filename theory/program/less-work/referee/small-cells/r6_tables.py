# Referee: the tables of the report from the JSON outputs of r1 (structure) in the scratch directory.
#   python3 r6_tables.py
import json, os
from rcommon import OUT
cells = [("yahoo", "item", 125), ("yahoo", "item", 31), ("laion", "image", 125), ("laion", "image", 31), ("laion", "text", 31)]
print("| corpus, queries, rows a cell | system | cells | size CV | rows in an answer's cell | clairvoyant rows | within-parent share: all parents | best parent | best 5 | answers' parents | rows 0.9 | cells read 0.9 | rows, leave-out mean |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for d, k, b in cells:
    f = f"{OUT}/r1_{d}_{k}_{b}.json"
    if not os.path.exists(f):
        continue
    R = json.load(open(f))
    K1 = max(int(x.split("top")[1]) for x in R[0] if x.startswith("within_share_exact_top"))
    for r, nm, kind_ in ((R[0], "free cells, exact mean", "key"), (R[2], "shared codebook, exact mean of its cells", "key"), (R[1], "shared codebook, composed key", "key")):
        lo = "%.0f" % r["rows_leaveout_exact_0.9"] if "exact mean" in nm else "(no memory)"
        print(f"| {d} {k} {b} | {nm} | {r['cells']:,} | {r['size_cv']:.2f} | {r['size_of_answers_cell']:.0f} | {r['rows_clairvoyant_0.9']:.0f} |"
              f" {r[f'within_share_key_top{K1}']:.3f} | {r['within_share_key_top1']:.3f} | {r['within_share_key_top5']:.3f} | {r['within_share_key_answer_parents']:.3f} |"
              f" {r['rows_key_0.9']:,.0f} | {r['cells_key_0.9']:.0f} | {lo} |")
print()
print("| corpus, queries, rows a cell | ledger, all parents: membership / lambda | best parent: membership / lambda | rows: composed cells with exact means / composed key, over free cells | free cells' share, best parent over all | composed key's share, best parent over all |")
print("|---|---|---|---|---|---|")
for d, k, b in cells:
    f = f"{OUT}/r1_{d}_{k}_{b}.json"
    if not os.path.exists(f):
        continue
    R = json.load(open(f)); fr, ck, ce = R[0], R[1], R[2]
    K1 = max(int(x.split("top")[1]) for x in fr if x.startswith("within_share_exact_top"))
    a = f"within_share_key_top{K1}"; t = "within_share_key_top1"
    print(f"| {d} {k} {b} | {ce[a] / fr[a]:.2f} / {ck[a] / fr[a]:.2f} | {ce[t] / fr[t]:.2f} / {ck[t] / fr[t]:.2f} |"
          f" {ce['rows_key_0.9'] / fr['rows_key_0.9']:.2f} / {ck['rows_key_0.9'] / fr['rows_key_0.9']:.2f} | {fr[t] / fr[a]:.2f} | {ck[t] / ck[a]:.2f} |")
print()
print("| corpus, queries, rows a cell | answers' standardised score (mean) | normal z_T | TSR: free / composed exact / composed key | share of rows with standardised key above 3 (normal 0.00135) | excess kurtosis of the key |")
print("|---|---|---|---|---|---|")
import math
from scipy.stats import norm
for d, k, b in cells:
    f = f"{OUT}/r1_{d}_{k}_{b}.json"
    if not os.path.exists(f):
        continue
    R = json.load(open(f)); fr, ck, ce = R[0], R[1], R[2]
    zs = fr["Z_answers_mean_if_normal"] / math.sqrt(fr["theta_key"])
    Nn = {"yahoo": 677305, "laion": 999448}[d]
    print(f"| {d} {k} {b} | {zs:.2f} | {norm.isf(10 / Nn):.2f} | {fr['TSR_key']:.2f} / {ce['TSR_key']:.2f} / {ck['TSR_key']:.2f} | {fr['share_rows_Z>3_key']:.4f} | {fr['excess_kurtosis_key']:.1f} |")
