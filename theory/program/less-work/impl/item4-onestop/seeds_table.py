# Follow-ups 3 and 4: tables of the stop against today's reader from lw.py's timing records
# (/home/user/liminal-data/bench/timings/<name>.json and _summary.json): per data set, kind and target, each stop arm's
# time ratio per build seed, their mean and range, and the counts (rows touched, clusters visited, sigmas) over today's
# at the same recall, interpolated as lw.py does.
#   python3 seeds_table.py NAME [NAME ...]  ->  markdown on stdout
import json, sys
import numpy as np

sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), "..", "bench"))
from lw import at_recall  # noqa: E402

T = "/home/user/liminal-data/bench/timings"
rows = {}
for name in sys.argv[1:]:
    rec = json.load(open(f"{T}/{name}.json"))
    summ = json.load(open(f"{T}/{name}_summary.json"))
    for s in summ:
        if not s.get("ok"):
            continue
        c = rec["counts"]
        def cnt(arm, key):
            return at_recall(c[f"{arm}|{s['kind']}"], key, s["target"])
        key = (rec["data"], s["kind"], s["target"], s["arm"])
        r = dict(ratio=s["ratio"], lo=s["lo"], hi=s["hi"], passes=len(rec["passes"]))
        for k in ("touched", "visited", "spreads"):
            a, b = cnt(s["arm"], k), cnt("today", k)
            r[k] = a / b if a and b else float("nan")
            r[k + "_abs"] = a
        rows.setdefault(key, []).append(r)
print("| data | kind | recall | arm | time / today, per seed | mean | rows / today | clusters / today | sigmas (today -> arm) |")
print("|---|---|---|---|---|---|---|---|---|")
for (data, kind, tg, arm), v in sorted(rows.items()):
    if arm == "today":
        continue
    base = rows[(data, kind, tg, "today")]
    rat = [x["ratio"] for x in v]
    print(f"| {data} | {kind} | {tg} | {arm} | {' / '.join(f'{x:.2f}' for x in rat)} | {np.mean(rat):.2f} | "
          f"{np.mean([x['touched'] for x in v]):.2f} | {np.mean([x['visited'] for x in v]):.2f} | "
          f"{np.mean([x['spreads_abs'] for x in base]):.0f} -> {np.mean([x['spreads_abs'] for x in v]):.0f} |")
