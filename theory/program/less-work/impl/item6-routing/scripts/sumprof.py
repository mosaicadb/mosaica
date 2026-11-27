# Step A summary: from prof6.py outputs, per (index, kind) and target recall, the centre scores' and the stream's share
# of an approximate k-NN query, and the most a routing level could save with the gate's measured reduction in centres
# scored (gates/flat-vs-nested/out/level_effect.csv, seed means of the setting the gate's bill chose).
#   sumprof.py OUT.md PROF_JSON [PROF_JSON ...]
import csv
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LEVEL = os.path.join(HERE, "..", "..", "..", "gates", "flat-vs-nested", "out", "level_effect.csv")
TARGETS = (0.9, 0.95, 0.99)


def at(rows, tg, f):
    """f(row) at mean recall tg: linear in recall between the bracketing rows, geometric in the value (lw.py)."""
    rows = sorted(rows, key=lambda r: r["psi"])
    for a, b in zip(rows, rows[1:]):
        if a["recall"] <= tg <= b["recall"] and b["recall"] > a["recall"]:
            w = (tg - a["recall"]) / (b["recall"] - a["recall"])
            x, y = f(a), f(b)
            if x > 0 and y > 0:
                return math.exp((1 - w) * math.log(x) + w * math.log(y))
            return (1 - w) * x + w * y
    return None


def level_table():
    acc = defaultdict(list)
    for r in csv.DictReader(open(LEVEL)):
        key = (r["dataset"], r["kind"], float(r["recall"]), int(r["size"]))
        acc[key].append((float(r["centres_none"]) / float(r["centres_level"]), float(r["rows_level"]) / float(r["rows_none"])))
    return {k: (sum(x[0] for x in v) / len(v), sum(x[1] for x in v) / len(v)) for k, v in acc.items()}


def main():
    out, files = sys.argv[1], sys.argv[2:]
    lv = level_table()
    L = ["| index | K | kind | recall | psi | query us (unprofiled mean / profiled) | centre scores us | stream heap us "
         "| spreads us | rest of order us | centres scored | keys heaped | spreads | visited | rekeys "
         "| (centres + heap) / profiled | (centres + heap) / unprofiled |",
         "|" + "---|" * 17]
    G = ["| index | kind | recall | share s (centres + heap, unprofiled) | gate: centres fewer r (size) | rows more | "
         "most saved s (1 - 1/r) | less the rows' cost | ",
         "|" + "---|" * 8]
    for fn in files:
        d = json.load(open(fn))
        rows = d["rows"]
        name = os.path.basename(d["index"])
        # the gate's column: by K (LAION 4.82M's K 2,196 takes the 500-row column, K 1,999 at 1M)
        size = 2000 if "pc2000" in name else 500 if ("pc500" in name or "laion5m" in name) else 250 if "pc250" in name else 1000
        name += f" m{d.get('mask', 0)}"
        for tg in TARGETS:
            g = lambda f: at(rows, tg, f)  # noqa: E731
            psi = at(rows, tg, lambda r: r["psi"])
            if psi is None:
                L.append(f"| {name} | {d['K']} | {d['kind']} | {tg} | outside the grid |" + " |" * 12)
                continue
            un = g(lambda r: r["unprof_us_mean"])
            qu = g(lambda r: r["us"]["QUERY"])
            pl = g(lambda r: r["us"]["PLAN"])
            stm = g(lambda r: r["us"]["Q_STREAM"])
            sp = g(lambda r: r["us"]["SPREAD"])
            orr = g(lambda r: max(r["us"]["ORDER"] - r["us"]["Q_STREAM"], 1e-9))
            nc = g(lambda r: r["counts"]["Q_NCENTRES"])
            nh = g(lambda r: r["counts"]["Q_NSTREAM"])
            ns = g(lambda r: r["explain"]["spreads"])
            vi = g(lambda r: r["explain"]["visited"])
            rk = g(lambda r: r["explain"]["rekeys"] + 1e-9)
            s_p, s_u = (pl + stm) / qu, (pl + stm) / un
            L.append(f"| {name} | {d['K']} | {d['kind']} | {tg} | {psi:.2f} | {un:.0f} / {qu:.0f} | {pl:.1f} | {stm:.1f} | "
                     f"{sp:.1f} | {orr:.1f} | {nc:.0f} | {nh:.0f} | {ns:.1f} | {vi:.1f} | {rk:.2f} | {100 * s_p:.1f}% | {100 * s_u:.1f}% |")
            ds = "laion" if d["data"].startswith("laion") else d["data"]
            e = lv.get((ds, d["kind"], tg, size))
            if e:
                r, rm = e
                most = s_u * (1 - 1 / r)
                # the rows' cost: the rest of the query (1 - share) grows with the rows read, at most in proportion
                net = most - (rm - 1) * (1 - s_u)
                G.append(f"| {name} | {d['kind']} | {tg} | {100 * s_u:.1f}% | {r:.2f} ({size}) | {100 * (rm - 1):+.1f}% | "
                         f"{100 * most:.1f}% | {100 * net:+.1f}% |")
    open(out, "w").write("\n".join(L) + "\n\n" + "\n".join(G) + "\n")
    print("\n".join(L) + "\n\n" + "\n".join(G))


if __name__ == "__main__":
    main()
