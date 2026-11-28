# The calibration-cost table: per query set and calibration options (calprof.py + costchk.py), the calibration's
# time (in all, its own k's part, the other k's part), reader passes, stored size, and on the test queries at the
# held-out k (2, 5, 20, 50, 200, 500) and the ends (1, 1,000): the worst miss of a target (target - recall, the bar
# allows 0.01), and the rows touched against the current calibration across k ("base") and against today's stop at
# the base curve's width.
#   python3 costsum.py  ->  out/cost.md (and stdout)
import json, os
import numpy as np
from common2 import W2, IDX, INDEX, HERE, TARGETS


def today_refit(T, k, r):
    """Today's stop at its psi re-fitted on the test queries for target r at k (today2.py's sweep of the library's
    reader: recall of its answers, rows touched; linear in psi between the grid points): rows touched, or None."""
    P = T["psis"]
    rec = T[f"test_none_{k}_found_ans"].mean(1) / k
    tou = T[f"test_none_{k}_touched"].mean(1)
    i = int(np.argmax(rec >= r - 1e-12))
    if rec[i] < r - 1e-12:
        return None
    if i == 0:
        return float(tou[0])
    w = (r - rec[i - 1]) / (rec[i] - rec[i - 1])
    return float((1 - w) * tou[i - 1] + w * tou[i])

SETS = [("glove", "item"), ("laion", "image"), ("laion", "text")]
HELD = [2, 5, 20, 50, 200, 500]
ENDS = [1, 1000]
lines = ["| set | options | time s | own k s | other k s | passes | bytes | worst miss held-out (k, target) | rows / base held-out max | rows / today held-out max | rows / today re-fitted held-out max | ends (1, 1000): worst miss, rows / base, rows / today re-fitted | k = 10: worst miss, rows / base, rows / today re-fitted |",
         "|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---|---|"]
for name, kind in SETS:
    chk = f"{W2}/{name}/costchk_{kind}.json"
    if not os.path.exists(chk):
        continue
    C = json.load(open(chk))
    T = np.load(f"{W2}/{name}/today2_{kind}.npz")
    tags = sorted({k.split("|")[0] for k in C} - {"today"}, key=lambda t: (t != "base", t))
    for tag in tags:
        f = f"{W2}/{name}/calprof_{kind}{'' if tag == 'base' else '_' + tag}.json"
        if not os.path.exists(f):
            continue
        P = json.load(open(f))["curve"]
        tm = P["timing"]
        own_k = 10
        own = sum(v for ph, v in tm if ph.startswith(f"k {own_k} ") and "passes" not in ph and "idealised 0" not in ph)
        passes = sum(v for ph, v in tm if ph.endswith("passes"))
        other = P["seconds"] - own
        size = os.path.getsize(f"{IDX}/{INDEX[name]}/oneprice-calibration-cost-{kind}-{tag}.json")

        def worst(ks):
            miss, mk, rb, rt, rf = -1.0, None, 0.0, 0.0, 0.0
            for k in ks:
                for r in TARGETS:
                    a = C.get(f"{tag}|{k}|{r}")
                    if a is None:
                        continue
                    if r - a["recall"] > miss:
                        miss, mk = r - a["recall"], (k, r)
                    rb = max(rb, a["touched"] / C[f"base|{k}|{r}"]["touched"])
                    rt = max(rt, a["touched"] / C[f"today|{k}|{r}"]["touched"])
                    tr = today_refit(T, k, r) if f"test_none_{k}_found_ans" in T else None
                    if tr:
                        rf = max(rf, a["touched"] / tr)
            return miss, mk, rb, rt, rf

        m, mk, rb, rt, rf = worst(HELD)
        me, mke, rbe, _, rfe = worst(ENDS)
        m10, mk10, rb10, _, rf10 = worst([10])
        own10 = "" if mk10 is None else f"{m10:+.4f} ({mk10[1]}), {rb10:.3f}, {rf10:.3f}"
        lines.append(f"| {name} {kind} | {tag} | {P['seconds']:.0f} | {own:.0f} | {other:.0f} | {passes:.0f} | {size} | "
                     f"{m:+.4f} ({mk[0]}, {mk[1]}) | {rb:.3f} | {rt:.3f} | {rf:.3f} | {me:+.4f} ({mke[0]}, {mke[1]}), {rbe:.3f}, {rfe:.3f} | {own10} |")
open(f"{HERE}/out/cost.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
