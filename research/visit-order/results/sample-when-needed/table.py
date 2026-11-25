"""One table across the replays (replay-*.json): per rule, at 0.9 and 0.95 of the true k kept, psi and per query the
rows past the deterministic levels / stored vectors / rows sampled / estimated variable cost (us).
usage: python3 -I table.py replay-inat.json ... [--rules=R1,R2,...]"""
import json
import sys

R = [x for x in sys.argv[1:] if not x.startswith("--rules=")]
D = [json.load(open(p)) for p in R]
PICK = [x[8:].split(",") for x in sys.argv[1:] if x.startswith("--rules=")]
RULES = ["certified", "derived", "sampled 128", "sampled 64", "A data index ratio", "A data group ratio", "A data cluster ratio",
         "A data cluster shift", "A real index ratio", "A real cluster ratio", "B K=1", "B K=2", "B K=4", "B K=8", "B held",
         "C data flags", "Z derived", "Z data cluster"]
if PICK:
    RULES = PICK[0]
for target in ("0.9", "0.95"):
    print(f"kept {target}: psi  past det / stored / sampled  cost us")
    print(f"{'':<22}" + "".join(f"{d['name']:>34}" for d in D))
    for r in RULES:
        cells = []
        for d in D:
            x = d["rules"].get(r, {}).get(target)
            cells.append(f"{'not reached':>34}" if x is None else f"{x['psi']:5.2f} {x['past']:6.0f}/{x['stored']:3.0f}/{x['sampled']:5.0f} {x['cost']:6.0f}".rjust(34))
        print(f"{r:<22}" + "".join(cells))
    print()
