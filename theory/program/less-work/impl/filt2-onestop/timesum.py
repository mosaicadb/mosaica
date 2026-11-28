# The lw.py timings of time_chain.sh (bench/timings/filt2_*): per run and target, the stop's time over today's stop
# (robust mean, interpolated to the target recall on both arms; per-pass range), and its rows touched, clusters
# visited and sigmas over today's there, and whether the stop's counts show a fallback.
#   python3 timesum.py  ->  out/timing.md
import glob, importlib.util, json, os
from common2 import HERE

spec = importlib.util.spec_from_file_location("lw", os.path.join(HERE, "..", "bench", "lw.py"))
lw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lw)
lines = ["| run | target | today psi | stop dial | time / today [per-pass range] | touched / today | visited / today | spreads / today | stop fallbacks at the bracket |",
         "|---|---|---|---|---|---|---|---|---|"]
for p in sorted(glob.glob("/home/user/liminal-data/bench/timings/filt2_*_summary.json")):
    name = os.path.basename(p)[:-len("_summary.json")]
    S = json.load(open(p))
    rec = json.load(open(p.replace("_summary.json", ".json")))
    for t in lw.TARGETS:
        s = [x for x in S if x["target"] == t and x["arm"] == "stop"]
        if not s or not s[0].get("ok"):
            lines.append(f"| {name} | {t} | not timed at a bracket | | | | | | |")
            continue
        s = s[0]
        kind = s["kind"]
        cs, ct = rec["counts"][f"stop|{kind}"], rec["counts"][f"today|{kind}"]
        g = lambda rows, key: lw.at_recall(rows, key, t)
        psi = lambda rows: lw.at_recall(rows, None, t, [r["psi"] + 1e-9 for r in rows])
        ratio = lambda key: (g(cs, key) / g(ct, key)) if g(cs, key) and g(ct, key) else float("nan")
        fb = {}
        for r in cs:
            for k, v in r.get("fallbacks", {}).items():
                fb[k] = max(fb.get(k, 0), v)
        lines.append(f"| {name} | {t} | {psi(ct):.2f} | {psi(cs):.2f} | {s['ratio']:.3f} [{s['lo']:.3f}, {s['hi']:.3f}] | {ratio('touched'):.2f} | "
                     f"{ratio('visited'):.2f} | {ratio('spreads'):.2f} | {fb or ''} |")
txt = "\n".join(lines)
open(os.path.join(HERE, "out", "timing.md"), "w").write(txt + "\n")
print(txt)
