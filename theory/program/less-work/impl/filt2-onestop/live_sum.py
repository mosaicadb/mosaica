# RESULTS.md's "Live stop" tables from out/live_*.json (live_eval.py) and out/dloop_*.json (dloop.py) -> out/live.md.
# Cells: delivered recall (rows over today's at the set's psi / modelled time over today's) at 0.9 / 0.95 / 0.99; bold
# where it meets the bar on rows and modelled time.
import json
from common2 import HERE

RUNS = [("glove", "item"), ("laion", "image"), ("laion", "text")]
T = ("0.9", "0.95", "0.99")
SETS = ["none", "random-25", "region-25", "region-1", "cap-1", "top-25", "bottom-25", "tilt-0.25", "tilt-1"]
out = ["| query set | set | A, local shift, k = 10 dial | A, global shift, k = 40 dial | C, local shift | A, local, dial fitted on the set (bound) | today at unfiltered psi |",
       "|---|---|---|---|---|---|---|"]
for name, kind in RUNS:
    R = json.load(open(f"{HERE}/out/live_{name}_{kind}.json"))
    for f in SETS:
        if f not in R["sets"]:
            continue
        cols = []
        for a in ("A|loc|10", "A|glob|40", "C|loc", "A|loc|bound", "unf"):
            cl = []
            for t in T:
                e = R["sets"][f][t]
                s = e["today_set"]
                if a == "unf":
                    u = e["today_unf"]
                    cl.append(f"{u['recall']:.3f} ({u['rows'] / s['rows']:.2f})" if s and u else "–")
                    continue
                x = e[a]
                if not s:
                    cl.append(f"{x['recall']:.3f}")
                    continue
                rr, tt = x["rows"] / s["rows"], x["us"] / s["us"]
                ok = x["recall"] >= float(t) - 0.01 - 1e-12 and rr <= 1 and tt <= 1
                cl.append(f"{'**' if ok else ''}{x['recall']:.3f} ({rr:.2f} / {tt:.2f}){'**' if ok else ''}")
            cols.append(" / ".join(cl))
        out.append(f"| {name} {kind} | {f} | " + " | ".join(cols) + " |")
out += ["", "| query set | set | D (gain loop, 1 in 20 + 4 clusters): late recall (rows over today's) | D2, 200 sampled: recall [worst of 5] (rows over today's) | D2, 50 sampled | a D2 sample reads (times today's rows) |",
        "|---|---|---|---|---|---|"]
for name, kind in RUNS:
    R = json.load(open(f"{HERE}/out/dloop_{name}_{kind}.json"))
    for f, row in R["sets"].items():
        cols = []
        for key in ("loop", "d2_200", "d2_50", "ref"):
            cl = []
            for t in T:
                e = row[t]
                b = e["rows_today"]
                if key == "loop":
                    cl.append(f"{e['recall_late']:.3f} ({e['rows_late'] / b:.2f})")
                elif key == "ref":
                    cl.append(f"{e['d2_200']['ref_rows'] / b:.1f}")
                else:
                    d = e[key]
                    ok = d["recall"] >= float(t) - 0.01 - 1e-12 and d["rows"] <= b
                    cl.append(f"{'**' if ok else ''}{d['recall']:.3f} [{d['worst']:.3f}] ({d['rows'] / b:.2f}){'**' if ok else ''}")
            cols.append(" / ".join(cl))
        out.append(f"| {name} {kind} | {f} | " + " | ".join(cols) + " |")
open(f"{HERE}/out/live.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
