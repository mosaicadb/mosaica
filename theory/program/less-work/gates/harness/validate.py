# Task 4: LAION at 1,000 / 2,000 / 4,000 rows a cluster, time, rows and clusters relative to 2,000, beside the leaves
# study's table (0.96M, 24 November 2026). Reads WORK/timings/<name>.json for the sessions named on the command line
# (one session per seed, its three arms interleaved) and writes a markdown table to stdout.
#   python3 validate.py valid_s0 valid_s1 valid_s2 > raw/validation.md
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_lib import WORK, TARGETS, summarise  # noqa: E402

OWNER = {  # leaves study, 24 November 2026, 0.96M LAION, time relative to 2,000-row clusters (text, image)
    1000: dict(text=[0.80, 0.83, 1.35], image=[0.92, 0.84, 0.72]),
    4000: dict(text=[1.30, 1.20, 1.07], image=[1.36, 1.40, 1.45]),
}


def main(names):
    rows = []
    for nm in names:
        p = os.path.join(WORK, "timings", nm + ".json")
        rec = json.load(open(p))
        base = [a for a in rec["arms"] if "_pc2000_" in a][0]
        _, tab = summarise(p, base)
        for r in tab:
            if r["ok"]:
                r["pc"] = int(r["arm"].split("_pc")[1].split("_")[0])
                r["seed"] = r["arm"].split("_s")[1].split("_")[0]
                rows.append(r)
    seeds = sorted({r["seed"] for r in rows})
    print(f"Seeds (builds): {', '.join(seeds)}. Per seed: ratio of robust mean times (each query's median over "
          f"passes, mean over queries) to the same seed's 2,000-row build, timed slot-interleaved in one session. Across seeds: mean of per-seed time ratios, with the range over seeds; "
          f"count ratios are of seed means.\n")
    print("| kind | recall | rows/cluster | time / pc2000 (this study) | range over seeds | range over passes (all seeds) | leaves study | rows / pc2000 | clusters / pc2000 | stored vectors / pc2000 | psi | ms/query pc2000 (this machine) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    out = []
    for kind in ("text", "image"):
        for j, tg in enumerate(TARGETS):
            for pc in (1000, 2000, 4000):
                sel = [r for r in rows if r["kind"] == kind and r["target"] == tg and r["pc"] == pc]
                bas = [r for r in rows if r["kind"] == kind and r["target"] == tg and r["pc"] == 2000]
                if not sel:
                    print(f"| {kind} | {tg} | {pc} | n/a | | | | | | | | |")
                    continue
                rat = np.array([r["ratio"] for r in sel])
                lo = min(r["ratio_min"] for r in sel)
                hi = max(r["ratio_max"] for r in sel)
                tou = np.mean([r["touched"] for r in sel]) / np.mean([r["touched"] for r in bas])
                vis = np.mean([r["visited"] for r in sel]) / np.mean([r["visited"] for r in bas])
                vec = np.mean([r["full_reads"] for r in sel]) / np.mean([r["full_reads"] for r in bas])
                own = OWNER.get(pc, {}).get(kind, [None] * 3)[j] if pc != 2000 else 1.0
                psi = np.mean([r["psi"] for r in sel])
                ms = np.mean([r["ms"] for r in bas])
                print(f"| {kind} | {tg} | {pc:,} | **{rat.mean():.2f}** | {rat.min():.2f}–{rat.max():.2f} | {lo:.2f}–{hi:.2f} | "
                      f"{own if own is None else f'{own:.2f}'} | {tou:.2f} | {vis:.2f} | {vec:.2f} | {psi:.2f} | {ms:.2f} |")
                out.append(dict(kind=kind, target=tg, pc=pc, ratio=float(rat.mean()), seeds=len(sel), rows=float(tou),
                                clusters=float(vis), vectors=float(vec), owner=own))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw", "validation.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
