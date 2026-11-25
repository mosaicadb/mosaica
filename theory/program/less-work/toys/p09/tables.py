# Markdown tables for section 5.1 of the proposal, from the ev_*.npz of run_arr.py.   python3 tables.py
import os, glob
import numpy as np
from p09lib import *
from summ import summarise

CASES = [("yahoo", 0, 125, "test_item", "trainrows", "development"), ("yahoo", 0, 31, "test_item", "trainrows", "held out"),
         ("laion", 0, 31, "test_image", "trainrows", "held out"), ("laion", 0, 31, "test_text", "traintext", "held out"),
         ("laion", 0, 125, "test_image", "trainrows", "held out"), ("laion", 0, 125, "test_text", "traintext", "held out")]
for mode in ("exact", "lo"):
    print(f"\n### keys: {mode}\n")
    print("| corpus, queries, rows a cell | arrangement | ϑ | answers' retention | Ξ_0.9 (build) | N·M_0.9 (build) | test rows, recall 0.9 | 0.95 |")
    print("|---|---|---|---|---|---|---|---|")
    for name, seed, size, tq, bq, st in CASES:
        for a in ("flat", "nest", "add"):
            f = glob.glob(f"{W9}/{name}/ev_{a}*_pc{size}_s{seed}_{tq}_{mode}.npz")
            if not f:
                continue
            t = summarise(f[0]); b = summarise(f[0].replace(tq, bq))
            print(f"| {name} {tq[5:]}, {size} ({st}) | {'shared codebook' if a == 'add' else a} | {t['theta']:.3f} | {t['ret']:.3f} | "
                  f"{b['rate_q10']:.2f} | {b['NM90']:,.0f} | {t['rows90']:,.0f} | {t['rows95']:,.0f} |")
