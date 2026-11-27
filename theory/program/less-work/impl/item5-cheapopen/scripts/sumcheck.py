# Summarise `liminal ... cheapcheck` outputs (acceptance 3-5) as a markdown table: python3 -I sumcheck.py OUT...
import os
import re
import sys

KEYS = [("viol_det", r"viol_det (\d+)"), ("viol_rand", r"viol_rand (\d+)"), ("imp_fail", r"imp_fail (\d+)"),
        ("cert_viol", r"cert_viol (\d+)"), ("tol0 diff", r"tol 0 answers differing (\d+)"),
        ("tol>0 incl", r"outside S\(t\)\.\.S\(t-tol\) (\d+)"), ("iv miss", r"intervals missing (\d+)"),
        ("kNN diff", r"k-NN id sets differing (\d+)")]
print("| run | set | queries (verified) | intervals checked | decisions checked | " + " | ".join(k for k, _ in KEYS) + " | rows per level, on/off − 1 |")
print("|" + "---|" * (6 + len(KEYS)))
for f in sys.argv[1:]:
    run = os.path.basename(f).replace(".out", "")
    for line in open(f):
        if not line.startswith("CHEAPCHECK"):
            continue
        s = re.match(r"CHEAPCHECK (\w+): (\d+) queries \((\d+) verified\)", line)
        chk = re.search(r"verify: (\d+) intervals checked", line).group(1)
        dec = re.search(r"(\d+) decisions checked", line).group(1)
        vals = [re.search(p, line).group(1) for _, p in KEYS]
        rel = re.search(r"\(([^()]*%)\); clusters", line).group(1)
        print(f"| {run} | {s.group(1)} | {s.group(2)} ({s.group(3)}) | {int(chk):,} | {int(dec):,} | " + " | ".join(vals) + f" | {rel} |")
