# Summarise openprof.py outputs (acceptance 7) as a markdown table: python3 -I sumprof.py DIR
import json
import os
import sys

d0 = sys.argv[1]
print("| index, queries | opened / query | groups / query | cluster's tables: off → on | integer step: off → on | "
      "tables + step: fall | group tables (on), per opening | level-1 remake (on) | candidates' init: off → on | "
      "opening + run_cluster + group tables: off → on | profiled query, on / off |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for f, name in [("laion1000-text.json", "LAION 1,000, text"), ("laion1000-image.json", "LAION 1,000, image"),
                ("laion2000-text.json", "LAION 2,000, text"), ("laion2000-image.json", "LAION 2,000, image"),
                ("glove2000-item.json", "glove 2,000, item")]:
    d = json.load(open(os.path.join(d0, f)))
    a, b = d["arms"]["0"], d["arms"]["4"]
    pa, pb = a["per_open"], b["per_open"]
    op = b["clusters_open"]
    t0, t1 = pa["TABLES"] - pa["Q_GLUT"], pb["TABLES"] - pb["Q_GLUT"]
    s0, s1 = pa["Q_INTSTEP"], pb["Q_INTSTEP"]
    g = b["per_query"]["Q_GLUT"] / op
    tot0 = pa["CLSETUP"] + pa["RUNCL"]
    tot1 = pb["CLSETUP"] + pb["RUNCL"]  # RUNCL holds the group tables' builds (in P_TABLES)
    print(f"| {name} | {a['clusters_open']:.1f} | {a['groups']:.2f} | {t0:,.0f} → {t1:,.0f} | {s0:,.0f} → {s1:,.0f} | "
          f"{100 * (1 - (t1 + s1) / (t0 + s0)):.0f}% | {g:,.0f} | {pb['Q_LVCONST']:,.0f} | {pa['INIT']:,.0f} → {pb['INIT']:,.0f} | "
          f"{tot0:,.0f} → {tot1:,.0f} ({100 * (tot1 / tot0 - 1):+.1f}%) | {b['per_query']['QUERY'] / a['per_query']['QUERY']:.3f} |")
