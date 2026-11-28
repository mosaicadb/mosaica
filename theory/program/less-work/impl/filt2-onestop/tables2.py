# filt2's tables from the replays (out/kcurve_*.json, out/keff_*.json) -> out/tables.md.
# Every cell: delivered recall (miss against the target where below it) and rows over today's stop at the psi
# re-fitted on that set / k ("set"); "unf": today's stop at the unfiltered k = 10 psi of the training queries (what a
# user has today): its delivered recall and rows over today's at the set's psi. Bar (rows only here; time from lw.py):
# delivered >= target - 0.01 and rows <= today's at the set's psi; such cells are marked *.
import json, os
from common2 import HERE, SETS, TARGETS

RUNS = [("glove", "item"), ("laion", "image"), ("laion", "text")]
out = []


def cell(e, base, tg, key="recall"):
    if e is None or base is None:
        return "–"
    r, rows = e[key], e["rows"] / base
    ok = r >= tg - 0.01 - 1e-12 and rows <= 1.0 + 1e-9
    return f"{'*' if ok else ''}{r:.3f} ({rows:.2f})"


def unf(e, base):
    if e is None or base is None:
        return "–"
    return f"{e['recall']:.3f} ({e['rows'] / base:.2f})"


for name, kind in RUNS:
    p = f"{HERE}/out/kcurve_{name}_{kind}.json"
    if not os.path.exists(p):
        continue
    R = json.load(open(p))
    out += [f"## {name} {kind}: the k-curve, unfiltered", "",
            f"Rule kappa {R['rule']['kappa']:g}, m {R['rule']['m']}, f {R['rule']['f']}. gamma per k (kappa scaled, grown: the reader's rule) at 0.9 / 0.95 / 0.99: "
            + "; ".join(f"k {k}: " + " / ".join(f"{v[t]:.2f}" for t in ("0.9", "0.95", "0.99")) for k, v in R["gamma_gk"].items()), "",
            "| k | target | today@set: psi, rows | **reader: kappa scaled, s7 + knee, lin** | kappa scaled, own gamma | kappa fixed, grown: own gamma | s7 lin | s4 lin (1,10,100,1000) | s4 near | s3 quad (1,10,100) | not grown, own | today at k=10's psi |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, row in R["ks"].items():
        for tg in TARGETS:
            e = row[str(tg)]
            ts = e.get("today_set")
            b = ts["rows"] if ts else None
            out.append(f"| {k} | {tg} | " + (f"{ts['psi']:.2f}, {ts['rows']:,.0f}" if ts else "–") + " | "
                       + " | ".join(cell(e.get(a), b, tg) for a in ("gk_s7k_lin" if "gk_s7k_lin" in e else "gk_s7_lin", "gk_own", "g2_own", "g2_s7_lin", "g2_s4_lin", "g2_s4_near", "g2_s3_quad", "g0_own"))
                       + f" | {unf(e.get('today_k10psi'), b)} |")
    out.append("")
for name, kind in RUNS:
    p = f"{HERE}/out/keff_{name}_{kind}.json"
    if not os.path.exists(p):
        continue
    R = json.load(open(p))
    out += [f"## {name} {kind}: visible sets", "",
            "| set @ k | target | today@set: psi, rows | stage 1 | k only | k_eff glob, grow 0 | k_eff glob, grow 2 | **k_eff glob, kappa scaled (reader)** | reader with its guard (share handed to today's stop) | k_eff local | d2c glob | d2p glob | d2x glob | d3, 200 (worst) | d3, 500 | stage 3 (bound) | today unf psi |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key, row in R["sets"].items():
        for tg in TARGETS:
            e = row["targets"][str(tg)]
            ts = e.get("today_set")
            b = ts["rows"] if ts else None
            d3 = e.get("d3_200")
            out.append(f"| {key} | {tg} | " + (f"{ts['psi']:.2f}, {ts['rows']:,.0f}" if ts else "–") + " | "
                       + " | ".join(cell(e.get(a), b, tg) for a in ("stage1", "k_only", "keff_glob_g0", "keff_glob_g2", "keff_glob_gk"))
                       + (f" | {cell(e['guard'], b, tg)} [{e['guard']['handed']:.2f}]" if 'guard' in e else ' | –') + ' | '
                       + " | ".join(cell(e.get(a), b, tg) for a in ("keff_loc_g2", "d2c_glob", "d2p_glob", "d2x_glob"))
                       + f" | {cell(d3, b, tg)} [{d3['worst']:.3f}] | {cell(e.get('d3_500'), b, tg)} | {cell(e.get('stage3'), b, tg)} | {unf(e.get('today_unf'), b)} |")
        out.append(f"| {key} | | share local p10/50/90 {row['share_loc']['10']:.2f} / {row['share_loc']['50']:.2f} / {row['share_loc']['90']:.2f}; no root grow 0 / 2: "
                   f"{row['noroot']['grow0']:.2f} / {row['noroot']['grow2']:.2f}; visible {row['nvis']:,} | | | | | | | | | | | | | | |")
    out.append("")
for name, kind in RUNS:
    p = f"{HERE}/out/tilt_{name}_{kind}.json"
    if not os.path.exists(p):
        continue
    R = json.load(open(p))
    out += [f"## {name} {kind}: tilted 25% sets (k 10; effective k with kappa fixed, grown)", "",
            "| set | dispersion | target | today@set: psi, rows | k_eff glob | k_eff local | stage 3 (bound) | today unf psi |", "|---|---|---|---|---|---|---|---|"]
    for fs, row in R["sets"].items():
        for tg in TARGETS:
            e = row["targets"][str(tg)]
            ts = e.get("today_set")
            b = ts["rows"] if ts else None
            out.append(f"| {fs} | {row['disp']:.1f} | {tg} | " + (f"{ts['psi']:.2f}, {ts['rows']:,.0f}" if ts else "–") + " | "
                       + " | ".join(cell(e.get(a), b, tg) for a in ("keff_glob", "keff_loc", "stage3")) + f" | {unf(e.get('today_unf'), b)} |")
    out.append("")
open(f"{HERE}/out/tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:5]))
