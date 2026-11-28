# The tables of the filtered replay (out/replay_<name>_<kind>.json) as markdown: out/tables.md.
#   python3 tables_f.py
import json, os
from common_f import HERE, SETS, TARGETS

QS = [("glove", "item"), ("laion", "image"), ("laion", "text")]
L = []


def f3(x):
    return "–" if x is None else f"{x:.3f}"


def ratio(a, b):
    return "–" if a is None or b is None or not b else f"{a / b:.2f}"


def miss(x, r):
    return "–" if x is None else f"{x:.3f} ({x - r:+.3f})"


for name, kind in QS:
    p = f"{HERE}/out/replay_{name}_{kind}.json"
    if not os.path.exists(p):
        continue
    R = json.load(open(p))
    ru = R["rule"]
    L += [f"## {name} {kind}", "",
          f"Rule (unfiltered calibration): kappa {ru['kappa']:g}, m {ru['m']}, f {ru['f']:g}. gamma (idealised, unfiltered training): "
          + ", ".join(f"{float(r):g}: {g:.2f}" for r, g in R["gamma"]["stage1"].items())
          + "; the library's (refined on its reader): " + ", ".join(f"{float(r):g}: {g:.2f}" for r, g in R["gamma_lib"].items())
          + ". Today's psi meeting each target unfiltered (idealised recall, training): "
          + ", ".join(f"{float(r):g}: {g:.2f}" for r, g in R["psi_unf"].items()) + ".", ""]
    L += ["### Stage 1, k = 10", "",
          "| set | scan first (visible / rule's rows) | target | stage 1: delivered (miss) | clusters | visible rows | sigmas | rows / today's at target | today at unfiltered psi: delivered, rows | today at the set's psi: psi, clusters, rows |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for f in SETS:
        s = R["sets"][f"{f}@10"]
        for r in TARGETS:
            e = s["targets"][str(r)]
            a, tu, ts = e["stage1"], e["today_unf"], e["today_set"]
            L.append(f"| {f} | {'yes' if s['scan_first'] else 'no'} ({s['nvis']:,} / {s['scan_lim']:,}) | {r} | {miss(a['recall'], r)} | "
                     f"{a['clusters']:.1f} | {a['rows']:,.0f} | {a['sigmas']:.0f} | {ratio(a['rows'], ts and ts['rows'])} | "
                     + (f"{tu['recall']:.3f}, {tu['rows']:,.0f}" if tu else "–") + " | "
                     + (f"{ts['psi']:.2f}, {ts['clusters']:.1f}, {ts['rows']:,.0f}" if ts else "–") + " |")
    L += ["", "### Variants, k = 10: rows over today's at the set's psi (at the target)", "",
          "| set | target | stage 1 | stage 2, j = 2 / 4 / 8: delivered | rows / today | stage 3 (gamma per set): gamma | rows / today | stage 3 at random-25's gamma: delivered | rows / today | stage 2 (j 8) + 3: rows / today |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for f in SETS:
        s = R["sets"][f"{f}@10"]
        for r in TARGETS:
            e = s["targets"][str(r)]
            tr = e["today_set"] and e["today_set"]["rows"]
            s2 = [e[f"stage2_{j}"] for j in (2, 4, 8)]
            sr = e.get("stage3_random")
            L.append(f"| {f} | {r} | {f3(e['stage1']['recall'])}, {ratio(e['stage1']['rows'], tr)} | "
                     + " / ".join(f3(x["recall"]) for x in s2) + " | " + " / ".join(ratio(x["rows"], tr) for x in s2) + " | "
                     f"{e['stage3']['gamma']:.2f} | {ratio(e['stage3']['rows'], tr)} | "
                     + (f"{sr['recall']:.3f} | {ratio(sr['rows'], tr)}" if sr else "– | –") + f" | {ratio(e['stage2_8+3']['rows'], tr)} |")
    L += ["", "### k = 1 and 100 (gamma and psi from k = 10)", "",
          "| set | k | target | stage 1: delivered (miss) | rows | stage 3: gamma | rows | today at unfiltered psi: delivered, rows | today at the set's psi: psi, rows |",
          "|---|---|---|---|---|---|---|---|---|"]
    for f in ("none", "region-25"):
        for k in (1, 100):
            s = R["sets"][f"{f}@{k}"]
            for r in TARGETS:
                e = s["targets"][str(r)]
                a, tu, ts = e["stage1"], e["today_unf"], e["today_set"]
                L.append(f"| {f} | {k} | {r} | {miss(a['recall'], r)} | {a['rows']:,.0f} | {e['stage3']['gamma']:.2f} | {e['stage3']['rows']:,.0f} | "
                         + (f"{tu['recall']:.3f}, {tu['rows']:,.0f}" if tu else "–") + " | "
                         + (f"{ts['psi']:.2f}, {ts['rows']:,.0f}" if ts else "–") + " |")
    L.append("")
open(f"{HERE}/out/tables.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
