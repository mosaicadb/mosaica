# Item 7: a `lw.py time` run's summary against another of its arms (lw.py's own summary is against the first arm):
# here the one-price stop with item 7 (arm "stop") as the reference, so that "stop7off" reads as the stop without it.
# Also prints, per kind and target, with / without item 7 at each stop (the inverse of the off arm's ratio) and its
# per-pass range.
#   python3 pairs.py NAME  ->  /home/user/liminal-data/bench/timings/NAME_vs_stop_summary.{md,json}
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bench"))
import lw  # noqa: E402

name = sys.argv[1]
rec, z = lw.load(name)
print(lw.summary_time(rec, z))
lab = [a["label"] for a in rec["arms"]]
r2 = dict(rec, name=name + "_vs_stop", arms=[a for a in rec["arms"] if a["label"] == "stop"] + [a for a in rec["arms"] if a["label"] != "stop"])
print(lw.summary_time(r2, z))
for ref, off, nm in (("today", "today7off", name), ("stop", "stop7off", name + "_vs_stop")):
    for x in json.load(open(os.path.join(lw.TIMINGS, nm + "_summary.json"))):
        if x["arm"] == off and x["ok"]:
            print(f"{x['kind']} {x['target']}: {ref} with item 7 / without = {1 / x['ratio']:.3f} [{1 / x['hi']:.3f}, {1 / x['lo']:.3f}]")
