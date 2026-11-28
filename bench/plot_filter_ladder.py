"""How query time changes with the share of rows visible (a filter-ladder suite): per query type, ms per query against
the share visible, log-log, random and region visible sets in separate columns, one row per kind of query (image and
text).

A cell's time is the median over that kind's queries of each query's median repetition. Exact systems are solid lines.
Approximate k-NN systems are dashed, at their fastest grid point whose mean recall@10 over that kind's queries reaches
the target (hollow where no grid point did: the most accurate one, with its recall). The unfiltered run is the point
at 100% in both columns. Writes exact.png, threshold.png, approx.png (recall 0.95), approx_r090.png (recall 0.9), each
also on a linear time axis (*_linear.png), and LADDER.md (the same numbers as tables) into the results directory.
The dataset's size and its queries come from its prep (meta.json under $SUITE_DATA).
Usage: python3 bench/plot_filter_ladder.py [SUITE [DATASET [RESULTS_DIR]]]   (default: filter-ladder, its first dataset,
       results/SUITE)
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
from report import SYSTEM_ORDER, col_setting, query_kinds  # noqa: E402

SUITE = S.SUITES[sys.argv[1] if len(sys.argv) > 1 else "filter-ladder"]
DS = sys.argv[2] if len(sys.argv) > 2 else SUITE["datasets"][0]
root = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", SUITE["name"]))
META = json.load(open(os.path.join(prep_dir(data_dir(), DS), "meta.json")))
QKINDS = query_kinds(DS)  # query index -> "image" or "text"
NQ = collections.Counter(QKINDS.values())
KINDS = [(k, f"{k} queries" + (" (out of distribution)" if k == "text" and META.get("ood") else ""))
         for k in ("image", "text") if NQ[k]]
FKINDS = [("random", "random visible set"), ("region", "region visible set (correlated)")]


def queries_label():
    return ", ".join(f"{NQ[k]} {k}" for k, _ in KINDS)


def share(f):
    return 100.0 if f == "none" else 100.0 * S.FILTERS[f]["share"]


def load():
    """{(type, filter, param, system, setting, kind): (median ms, mean recall or None, n queries)}."""
    kinds = QKINDS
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
             f"{DS}, {META['N']:,} vectors of {META['d']} dimensions, 1 thread. Median over each kind's queries "
             f"({queries_label()}{fewer_label()}) of each query's median of {SUITE['reps']} repetitions" + ("" if ylog else ", on a linear time axis") + ".\nSolid lines are exact; dashed lines are approximate "
             "methods at their fastest setting whose mean recall@10 reaches the target (hollow: none did; the label "
             "gives the recall reached).\nThe 100% point, at the left, is the unfiltered run; the filter narrows to the right.")


def fewer_label():
    """The systems run on fewer of the queries (`--step`), as text; "" when none was."""
    return "; " + "; ".join(f"{P.name(s)} on {n} of the {NQ_ALL} queries" for s, n in FEWER.items()) if FEWER else ""


def exact_systems(cells, qt):
    """The (system, setting) columns of an exact type: a system's main setting is left out when it ran unfiltered only
    and another setting ran under the visible sets (its unfiltered run is then shown in that setting's column)."""
    have = {(s, st_) for (t, _, _, s, st_, _) in cells if t == qt}
    out = []
    for s, st_ in have:
        if st_ == "" and any(s2 == s and x != "" for s2, x in have) and \
                not any(t == qt and f != "none" and s2 == s and x == "" for (t, f, _, s2, x, _) in cells):
            continue
        out.append((s, st_))
    return sorted(out, key=sys_key)


def table_exact(cells, qt, param, systems):
    head = "| filter | " + " | ".join(f"{P.name(s, st_)} ({k})" for s, st_ in systems for k, _ in KINDS) + " |"
    out = [head, "|---" * (1 + 2 * len(systems)) + "|"]
    for f in SUITE["filters"]:
        line = [f]
        for s, st_ in systems:
            for k, _ in KINDS:
                c = cells.get((qt, f, param, s, st_, k))
                if c is None and f == "none":
                    c = cells.get((qt, f, param, s, "", k))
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


NQ_ALL, FEWER = len(QKINDS), {}


def table_compacted(cells, qt, param):
    """faiss flat over a compacted copy beside LIMINAL: the copy's preparation per visible set (faiss-flat_setup.csv)
    and both systems' query times, with LIMINAL's over the copy's. [] when no compacted copy ran."""
    path = root / DS / "faiss-flat_setup.csv"
    if not path.exists():
        return [], None
    setup = {r["filter"]: r for r in csv.DictReader(open(path)) if r["type"] == qt and r["setting"] == "compacted"}
    if not setup:
        return [], None
    out = ["| filter | copy built, s | selector built, s | " + " | ".join(
        f"{n} ({k})" for n in ("LIMINAL", "faiss flat, compacted copy", "LIMINAL / copy") for k, _ in KINDS) + " |",
        "|---" * (3 + 3 * len(KINDS)) + "|"]
    ratios = []
    for f in SUITE["filters"]:
        if f not in setup:
            continue
        lim = [cells.get((qt, f, param, "liminal", "", k)) for k, _ in KINDS]
        cp = [cells.get((qt, f, param, "faiss-flat", "compacted", k)) for k, _ in KINDS]
        rs = [a[0] / b[0] if a and b else None for a, b in zip(lim, cp)]
        ratios += [(r, f, k) for r, (k, _) in zip(rs, KINDS) if r is not None]
        out.append(f"| {f} | {float(setup[f]['setting_ms']) / 1e3:.3g} | {float(setup[f]['set_visible_ms']) / 1e3:.2g} | "
                   + " | ".join("" if c is None else f"{c[0]:.3g}" for c in lim + cp) + " | "
                   + " | ".join("" if r is None else f"{r:.2g}x" for r in rs) + " |")
    return out, ratios


def compacted_section(cells):
    """LADDER.md's section on the compacted-copy baseline: what it is, what preparing it costs, and LIMINAL beside it."""
    k10, t1 = '{"k":10}', '{"share":0.01}'
    ex, rx = table_compacted(cells, "exact", k10)
    if not ex:
        return []
    th, rt = table_compacted(cells, "threshold", t1)

    def span(rs):
        hi, lo = max(rs), min(rs)
        n = sum(1 for r in rs if r[0] < 1)
        return (f"within {hi[0]:.2g}x of it at worst ({hi[1]}, {hi[2]} queries), and faster in {n} of the {len(rs)} "
                f"cells (sets by query kind), down to {lo[0]:.2g}x ({lo[1]}, {lo[2]})")
    return ["", "## Against a pre-built copy of the visible rows (faiss flat, compacted copy)", "",
            "The compacted copy is not a filter. It is a separate faiss index holding only the visible rows, built before "
            "the queries from the corpus for each visible set (`faiss-flat_setup.csv`), so each query scans exactly the "
            "visible rows and nothing else. A deployment cannot hold one for every per-query or per-viewer filter. "
            "LIMINAL answers over the whole index with the visible set given at query time, building nothing. "
            "`copy built` is the time to build the copy (`setting_ms`); `selector built` is the time to make the "
            "visible set's bitmap (`set_visible_ms`; the copy does not use it). Query times are ms; `LIMINAL / copy` "
            "is LIMINAL's time over the copy's (below 1x: LIMINAL is faster).", "",
            "Against a search over a pre-built copy of only the visible rows, LIMINAL, building nothing, is: exact "
            f"k-NN {span(rx)}" + ("." if not rt else f"; threshold queries {span(rt)}."), "",
            "### Exact k-NN, k = 10", ""] + ex + ([] if not th else
                                                 ["", "### Threshold, answer 1% of the visible items", ""] + th)


def main():
    cells = load()
    # a system whose cells hold fewer queries than the dataset has ran on every n-th one (`--step`)
    for (t, f, p, s, setting, kd), (_, _, n) in cells.items():
        tot = sum(c[2] for k, c in cells.items() if k[:5] == (t, f, p, s, setting))
        if tot < NQ_ALL:
            FEWER[s] = min(FEWER.get(s, NQ_ALL), tot)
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
    ex_sys = exact_systems(cells, "exact")
    th_sys = exact_systems(cells, "threshold")
    ap_sys = [s for s, _ in sorted({(s, "") for (t, _, _, s, _, _) in cells if t == "approx"}, key=sys_key)]
    md = [f"# The {SUITE['name']} suite: {DS}", "",
          "Generated by `plot_filter_ladder.py` from the CSV files beside it. ms per query, one thread: the median over "
          f"the kind's queries ({queries_label()}{fewer_label()}) of each query's median of {SUITE['reps']} "
          f"repetitions; {DS} holds {META['N']:,} vectors of {META['d']} dimensions. The figures are "
          "`exact.png`, `threshold.png`, `approx.png` (recall 0.95) and `approx_r090.png` (recall 0.9); exactness of "
          "the exact answers is in `REPORT.md` (check.py).", "",
          "## Exact k-NN, k = 10", ""] + table_exact(cells, "exact", k10, ex_sys) + [
          "", "## Threshold, answer 1% of the visible items", ""] + table_exact(cells, "threshold", t1, th_sys)
    md += compacted_section(cells)
    for t in (0.95, 0.9):
        md += ["", f"## Approximate k-NN, k = 10, recall {t:g}", ""] + table_approx(
            {k: bests[t][k] for k, _ in KINDS}, ap_sys, t)
    (root / "LADDER.md").write_text("\n".join(md) + "\n")
    print(f"wrote {root}/exact, threshold, approx, approx_r090 (.png and _linear.png) and LADDER.md")


if __name__ == "__main__":
    main()
