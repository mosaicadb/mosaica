# The default level width for the one-price stop when no example queries are given: from the timing records of the
# seed runs (1M: glove, yahoo, LAION image and text, 3 seeds) and of LAION 4.82M, the points (the stop's gamma, today's
# psi) at the same mean recall 0.9 / 0.95 / 0.99 (lw.py counts, interpolated as lw.py does), and candidate rules: a
# line refitted over all points, a fixed psi, and the 1M line of 26 Nov (2 gamma - 1.3). Per set and target: today's
# psi, the stop's gamma and each rule's width, and the width error against today's psi.
#   python3 width_default.py  ->  markdown on stdout
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bench"))
from lw import at_recall  # noqa: E402

T = "/home/user/liminal-data/bench/timings"
names = [f"item4seed_item4-{d}-pcby-n-s{s}" for d in ("glove", "yahoo", "laion") for s in (0, 1, 2)] + ["item4_item4-laion5m_g37_s0"]
pts = []
for nm in names:
    rec = json.load(open(f"{T}/{nm}.json"))
    for kind in rec["kinds"]:
        for tg in (0.9, 0.95, 0.99):
            rt = rec["counts"][f"today|{kind}"]
            psi = at_recall(rt, None, tg, [r["psi"] + 1e-9 for r in rt])
            for arm in ("op16", "op8"):
                rs = rec["counts"][f"{arm}|{kind}"]
                g = at_recall(rs, None, tg, [r["psi"] + 1e-9 for r in rs])
                if psi and g:
                    pts.append((rec["data"], kind, nm[-2:] if "seed" in nm else "4.82M", tg, arm, g, psi))
G = np.array([p[5] for p in pts]); P = np.array([p[6] for p in pts])
a, b = np.polyfit(G, P, 1)
fixed = float(np.median(P))
rules = {"refit": lambda g: a * g + b, "fixed": lambda g: fixed + 0 * g, "1M line": lambda g: 2 * g - 1.3}
print(f"points {len(pts)}; refit psi = {a:.3f} gamma {b:+.3f}; fixed psi = {fixed:.2f}")
for nm, f in rules.items():
    e = f(G) - P
    print(f"  {nm}: width - today's psi: mean {e.mean():+.2f}, rms {np.sqrt((e ** 2).mean()):.2f}, min {e.min():+.2f}, max {e.max():+.2f}")
print("\n| set | target | today's psi | stop's gamma (op16) | refit | fixed | 1M line |")
print("|---|---|---|---|---|---|---|")
by = {}
for p in pts:
    if p[4] == "op16":
        by.setdefault((p[0], p[1], p[3]), []).append((p[5], p[6]))
for (d, k, tg), v in sorted(by.items()):
    g, psi = np.mean([x[0] for x in v]), np.mean([x[1] for x in v])
    print(f"| {d} {k} | {tg} | {psi:.2f} | {g:.2f} | {rules['refit'](g):.2f} | {fixed:.2f} | {2 * g - 1.3:.2f} |")
