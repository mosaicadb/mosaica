"""How query time changes with the share of rows visible (the filter-ladder suite): per query type, ms per query against
the share visible, log-log, random and region visible sets in separate columns, image and text queries in separate rows.

A cell's time is the median over that kind's queries of each query's median repetition. Exact systems are solid lines.
Approximate k-NN systems are dashed, at their fastest grid point whose mean recall@10 over that kind's queries reaches
the target (hollow where no grid point did: the most accurate one, with its recall). The unfiltered run is the point
at 100% in both columns. Writes exact.png, threshold.png, approx.png (recall 0.95), approx_r090.png (recall 0.9) and
LADDER.md (the same numbers as tables) into the results directory.
Usage: python3 bench/plot_filter_ladder.py [results/filter-ladder dir]
"""
import collections
import csv
import json
import os
import pathlib
import statistics as st
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plotting as P  # noqa: E402
import suites as S  # noqa: E402
from common import data_dir, prep_dir  # noqa: E402
from report import SYSTEM_ORDER, col_setting  # noqa: E402

SUITE = S.SUITES["filter-ladder"]
DS = SUITE["datasets"][0]
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", SUITE["name"]))


def query_kinds():
    """Query index -> "image" or "text" (BioCLIP's text_q and text_insample prompts are both text)."""
    meta = json.load(open(os.path.join(prep_dir(data_dir(), DS), "meta.json")))
    return {i: ("image" if k == "image" else "text") for i, k in enumerate(meta["query_kinds"])}


KINDS = [("image", "image queries"), ("text", "text-prompt queries (out of distribution)")]
FKINDS = [("random", "random visible set"), ("region", "region visible set (correlated)")]


def share(f):
    return 100.0 if f == "none" else 100.0 * S.FILTERS[f]["share"]


def load():
    """{(type, filter, param, system, setting, kind): (median ms, mean recall or None, n queries)}."""
    kinds = query_kinds()
    g = collections.defaultdict(lambda: ([], []))
    for p in sorted((root / DS).glob("*.csv")):
        if p.name in ("builds.csv", "check.csv") or p.name.endswith("_setup.csv"):
            continue
        for r in csv.DictReader(open(p)):
            k = (r["type"], r["filter"], r["param"], r["system"], col_setting(r["setting"]), kinds[int(r["query"])])
            g[k][0].append(float(r["median_ms"]))
            if r["recall"] != "" and r["type"] == "approx":
                g[k][1].append(float(r["recall"]))
    return {k: (st.median(ms), st.mean(rc) if rc else None, len(ms)) for k, (ms, rc) in g.items()}


def sys_key(s):
    return (SYSTEM_ORDER.index(s[0]) if s[0] in SYSTEM_ORDER else 99, s[1])


def exact_points(cells, qt, param, kind, fkind):
    """{(system, setting): [(x, ms, None, True)]}: the filters of fkind, and the unfiltered run at 100%."""
    out = collections.defaultdict(list)
    unf = {}
    for (t, f, p, s, setting, kd), (ms, _, _) in cells.items():
        if t != qt or p != param or kd != kind:
            continue
        if f == "none":
            unf[s] = ms
        elif S.FILTERS[f]["kind"] == fkind:
            out[(s, setting)].append((share(f), ms, None, True))
    for (s, setting) in list(out):
        if s in unf:
            out[(s, setting)].append((100.0, unf[s], None, True))
    return out


def approx_best(cells, kind, target):
    """{(system, filter): (ms, recall, reached, param)}: the fastest grid point reaching the target, else the most
    accurate one."""
    pts = collections.defaultdict(list)
    for (t, f, p, s, setting, kd), (ms, rc, _) in cells.items():
        if t == "approx" and kd == kind and json.loads(p).get("k") == 10:
            pts[(s, f)].append((ms, rc, p))
    out = {}
    for key, v in pts.items():
        ok = [x for x in v if x[1] >= target]
        if ok:
            ms, rc, p = min(ok)
            out[key] = (ms, rc, True, p)
        else:
            ms, rc, p = max(v, key=lambda x: (x[1], -x[0]))
            out[key] = (ms, rc, False, p)
    return out


def approx_points(best, fkind):
    out = collections.defaultdict(list)
    for (s, f), (ms, rc, ok, _) in best.items():
        if f == "none":
            out[(s, "")].append((100.0, ms, rc, ok))
        elif S.FILTERS[f]["kind"] == fkind:
            out[(s, "")].append((share(f), ms, rc, ok))
    return out


def series(points, exact):
    return [dict(name=P.name(s, setting, approx=not exact), colour=P.colour(s), exact=exact, pts=pts)
            for (s, setting), pts in sorted(points.items(), key=lambda x: sys_key(x[0]))]


TICKS = [0.1, 0.5, 1, 5, 10, 25, 50, 100]


def figure(name, title, panel_series, ylog=True):
    """panel_series(kind, fkind) -> series list; one row per query kind, one column per filter kind."""
    fig, axes = P.figure(plt, len(KINDS), len(FKINDS), panel_w=4.6, panel_h=3.6)
    for i, (kind, ktitle) in enumerate(KINDS):
        for j, (fkind, ftitle) in enumerate(FKINDS):
            P.draw(axes[i][j], panel_series(kind, fkind), "items visible (%)", f"{ktitle}, {ftitle}", TICKS,
                   [f"{t:g}%" for t in TICKS], ylog=ylog, xrev=True)
    P.finish(fig, plt, str(root / name), title,
             f"{DS}, 999,950 vectors of 768 dimensions, 1 thread. Median over each kind's queries (50 image, 100 text) "
             f"of each query's median of {SUITE['reps']} repetitions" + ("" if ylog else ", on a linear time axis") + ".\nSolid lines are exact; dashed lines are approximate "
             "methods at their fastest setting whose mean recall@10 reaches the target (hollow: none did; the label "
             "gives the recall reached).\nThe 100% point, at the left, is the unfiltered run; the filter narrows to the right.")


def table_exact(cells, qt, param, systems):
    head = "| filter | " + " | ".join(f"{P.name(s, st_)} ({k})" for s, st_ in systems for k, _ in KINDS) + " |"
    out = [head, "|---" * (1 + 2 * len(systems)) + "|"]
    for f in SUITE["filters"]:
        line = [f]
        for s, st_ in systems:
            for k, _ in KINDS:
                c = cells.get((qt, f, param, s, st_, k))
                line.append("" if c is None else f"{c[0]:.3g}")
        out.append("| " + " | ".join(line) + " |")
    return out


def table_approx(bests, systems, target):
    out = [f"Recall target {target:g}: ms, then the setting and the mean recall reached (`max` when no setting reached "
           "the target).", "",
           "| filter | " + " | ".join(f"{P.name(s, approx=True)} ({k})" for s in systems for k, _ in KINDS) + " |",
           "|---" * (1 + 2 * len(systems)) + "|"]
    for f in SUITE["filters"]:
        line = [f]
        for s in systems:
            for k, _ in KINDS:
                b = bests[k].get((s, f))
                if b is None:
                    line.append("")
                    continue
                ms, rc, ok, p = b
                p = " ".join(f"{a}={v}" for a, v in json.loads(p).items() if a != "k")
                line.append(f"{ms:.3g} ({p}, {rc:.3f}{'' if ok else ' max'})")
        out.append("| " + " | ".join(line) + " |")
    return out


def main():
    cells = load()
    P.setup(plt)
    for ylog in (True, False):
        figures(cells, ylog)
    tables(cells)


def figures(cells, ylog):
    """exact, threshold and approximate figures; the linear-axis set is named *_linear.png."""
    tag = "" if ylog else "_linear"
    k10, t1 = '{"k":10}', '{"share":0.01}'
    figure(f"exact{tag}.png", "Exact k-NN (k = 10) against the share of items visible",
           lambda kind, fk: series(exact_points(cells, "exact", k10, kind, fk), True), ylog)
    figure(f"threshold{tag}.png", "Threshold queries (answer: 1% of the visible items) against the share of items visible",
           lambda kind, fk: series(exact_points(cells, "threshold", t1, kind, fk), True), ylog)
    bests = {t: {k: approx_best(cells, k, t) for k, _ in KINDS} for t in (0.95, 0.9)}
    for t, name in ((0.95, "approx"), (0.9, "approx_r090")):
        figure(f"{name}{tag}.png", f"Approximate k-NN (k = 10) at recall {t:g} against the share of items visible "
                                   "(LIMINAL exact for reference)",
               lambda kind, fk, t=t: series({k: v for k, v in exact_points(cells, "exact", k10, kind, fk).items()
                                             if k[0] == "liminal"}, True) + series(approx_points(bests[t][kind], fk),
                                                                                   False), ylog)


def tables(cells):
    k10, t1 = '{"k":10}', '{"share":0.01}'
    bests = {t: {k: approx_best(cells, k, t) for k, _ in KINDS} for t in (0.95, 0.9)}
    ex_sys = sorted({(s, st_) for (t, _, _, s, st_, _) in cells if t == "exact"}, key=sys_key)
    th_sys = sorted({(s, st_) for (t, _, _, s, st_, _) in cells if t == "threshold"}, key=sys_key)
    ap_sys = [s for s, _ in sorted({(s, "") for (t, _, _, s, _, _) in cells if t == "approx"}, key=sys_key)]
    md = [f"# The filter-ladder suite: {DS}", "",
          "Generated by `plot_filter_ladder.py` from the CSV files beside it. ms per query, one thread: the median over "
          "the kind's queries (50 image, 100 text prompts) of each query's median repetition. The figures are "
          "`exact.png`, `threshold.png`, `approx.png` (recall 0.95) and `approx_r090.png` (recall 0.9); exactness of "
          "the exact answers is in `REPORT.md` (check.py).", "",
          "## Exact k-NN, k = 10", ""] + table_exact(cells, "exact", k10, ex_sys) + [
          "", "## Threshold, answer 1% of the visible items", ""] + table_exact(cells, "threshold", t1, th_sys)
    for t in (0.95, 0.9):
        md += ["", f"## Approximate k-NN, k = 10, recall {t:g}", ""] + table_approx(
            {k: bests[t][k] for k, _ in KINDS}, ap_sys, t)
    (root / "LADDER.md").write_text("\n".join(md) + "\n")
    print(f"wrote {root}/exact, threshold, approx, approx_r090 (.png and _linear.png) and LADDER.md")


if __name__ == "__main__":
    main()
