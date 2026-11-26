# The psi grid points that bracket mean recall 0.9 / 0.95 / 0.99 in an index's lw.py counts cache (the first rising
# pair, as lw.py's at_recall takes). Usage: brackets.py COUNTS_JSON -> "psi1,psi2,..."
import json
import sys

rows = json.load(open(sys.argv[1]))["rows"]
rows = sorted(rows, key=lambda r: r["psi"])
out = set()
for tg in (0.9, 0.95, 0.99):
    for j in range(len(rows) - 1):
        if rows[j]["recall"] <= tg <= rows[j + 1]["recall"] and rows[j + 1]["recall"] > rows[j]["recall"]:
            out |= {rows[j]["psi"], rows[j + 1]["psi"]}
            break
print(",".join(f"{p:g}" for p in sorted(out)))
