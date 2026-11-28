# RESULTS.md's summary tables from the replays (out/kcurve_*, out/keff_*): the reader's rule (kappa scaled past k = 10,
# the curve through 1, 3, 10, 30, 100, 300, 1,000 and the knee, piecewise linear in ln k; under a visible set the
# effective k, the guard) against today's stop at its re-fitted psi, and the directions compared at k = 10.
#   python3 summary2.py  ->  out/summary.md
import json
from common2 import HERE

RUNS = [("glove", "item"), ("laion", "image"), ("laion", "text")]
T = ("0.9", "0.95", "0.99")
out = []


def c(e, b, t, key="recall"):
    if e is None or b is None:
        return "–"
    r, rows = e[key], e["rows"] / b
    ok = r >= float(t) - 0.01 - 1e-12 and rows <= 1 + 1e-9
    return f"{'**' if ok else ''}{r:.3f} ({rows:.2f}){'**' if ok else ''}"


out += ["### The curve across k, unfiltered (reader's rule)", "",
        "Delivered recall@k (rows over today's stop at its psi re-fitted at that k) at 0.9 / 0.95 / 0.99; bold: meets the bar. "
        "Stored k: 1, 3, 10, 30, 100, 300, 1,000 (and the knee, 160 on LAION); 2, 5, 20, 50, 200, 500 are held out. "
        "Last column: today's stop at its k = 10 psi (what a user has at any k today), recall (rows over today's re-fitted).", "",
        "| query set | k | reader | today at k = 10's psi |", "|---|---|---|---|"]
for name, kind in RUNS:
    R = json.load(open(f"{HERE}/out/kcurve_{name}_{kind}.json"))
    for k in ("1", "2", "5", "20", "50", "100", "200", "500", "1000"):
        cells, u = [], []
        for t in T:
            e = R["ks"][k][t]
            b = e.get("today_set", {}) or {}
            b = b.get("rows")
            a = e.get("gk_s7k_lin") or e.get("gk_s7_lin")
            cells.append(c(a, b, t))
            x = e.get("today_k10psi")
            u.append(f"{x['recall']:.3f} ({x['rows'] / b:.2f})" if x and b else "–")
        out.append(f"| {name} {kind} | {k}{' (held out)' if k in ('2', '5', '20', '50', '200', '500') else ''} | {' / '.join(cells)} | {' / '.join(u)} |")
out.append("")

out += ["### Visible sets (reader's rule: effective k on the same curve, guard)", "",
        "Delivered recall (rows over today's stop at its psi re-fitted on that set) at 0.9 / 0.95 / 0.99; bold: meets the bar. "
        "'routed': what the reader does with the set (dispersion over the clusters at most 10: the stop; above: today's stop). "
        "[g] the share of queries the guard hands to today's stop. Last column: today's stop at the unfiltered k = 10 psi.", "",
        "| query set | set @ k | routed | reader | today at unfiltered psi |", "|---|---|---|---|---|"]
DISP = {"random-25": 1.0, "random-1": 1.0, "top-25": 0.0, "bottom-25": 0.0, "region-25": 450, "region-1": 380, "cap-1": 42}
for name, kind in RUNS:
    R = json.load(open(f"{HERE}/out/keff_{name}_{kind}.json"))
    for key, row in R["sets"].items():
        fs = key.split("@")[0]
        if fs == "none":
            continue
        routed = "stop" if DISP[fs] <= 10 else "today (clustered)"
        cells, u, gs = [], [], []
        for t in T:
            e = row["targets"][t]
            ts = e.get("today_set")
            b = ts["rows"] if ts else None
            a = e.get("guard") if e.get("guard") else e["keff_glob_gk"]
            cells.append(c(a, b, t))
            if e.get("guard"):
                gs.append(e["guard"]["handed"])
            x = e.get("today_unf")
            u.append(f"{x['recall']:.3f} ({x['rows'] / b:.2f})" if x and b else "–")
        g = f" [g {max(gs):.2f}]" if gs and max(gs) > 0.005 else ""
        out.append(f"| {name} {kind} | {key} | {routed} | {' / '.join(cells)}{g} | {' / '.join(u)} |")
out.append("")

out += ["### The directions compared, k = 10", "",
        "Delivered (rows over today's at the set's psi) at 0.9 / 0.95 / 0.99. k_eff: the effective k with kappa scaled "
        "(direction 1, the reader's); d2c: the visible rows' centroid and trace ratio per cluster (direction 2, cheap form); "
        "d2x: their exact mean and sd (direction 2, oracle); d3: gamma fitted on 200 example queries under the set (direction 3, "
        "5 draws, mean; worst draw in brackets at 0.9); corr4: the per-query correction from the first 4 clusters (direction 3); "
        "stage 3: gamma fitted on the set's own test queries (the bound).", "",
        "| query set | set | k_eff | d2c | d2x | d3 (200) | corr4 | stage 3 |", "|---|---|---|---|---|---|---|---|"]
for name, kind in RUNS:
    R = json.load(open(f"{HERE}/out/keff_{name}_{kind}.json"))
    for key, row in R["sets"].items():
        fs = key.split("@")[0]
        if not key.endswith("@10") or fs == "none":
            continue
        cols = []
        for a in ("keff_glob_gk", "d2c_glob", "d2x_glob", "d3_200", "corr4", "stage3"):
            cl = []
            for t in T:
                e = row["targets"][t]
                ts = e.get("today_set")
                b = ts["rows"] if ts else None
                cl.append(c(e.get(a), b, t))
            s = " / ".join(cl)
            if a == "d3_200":
                s += f" [{row['targets']['0.9']['d3_200']['worst']:.3f}]"
            cols.append(s)
        out.append(f"| {name} {kind} | {fs} | " + " | ".join(cols) + " |")
out.append("")
open(f"{HERE}/out/summary.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
