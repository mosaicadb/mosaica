"""How query time grows with the corpus (the scale-size suite): log-log, rows against ms per query.

Rows of panels: text queries (out of distribution) and image queries (in distribution). Columns: approximate k-NN at
recall 0.9, 0.95 and 0.99 (each system's fastest grid point whose mean recall@10 over that kind's queries reaches the
target; a cell's time is the median over those queries of each query's median repetition), then LIMINAL's exact k-NN
(k = 10) and threshold queries (0.01% and 1% of the corpus answering). A system that does not reach a recall at a size
leaves a gap, with a hollow marker at its best grid point's time. Also writes REPORT.md beside the PNG: the same numbers,
the log-log slope from the smallest size to the largest, and the builds.
Usage: python3 bench/suite/plot_scale.py [results/scale-size dir] [suite name]
"""
import collections
import csv
import json
import math
import os
import pathlib
import statistics as st
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suites as S  # noqa: E402
from datasets import DATASETS  # noqa: E402

suite = S.SUITES[sys.argv[2] if len(sys.argv) > 2 else "scale-size"]
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", suite["name"]))
dss = [d for d in suite["datasets"] if (root / d).is_dir()]
NS = {d: DATASETS[d]["N"] for d in dss}
nt = suite["queries"]["text"]
KINDS = [("text", "Text queries (out of distribution)", range(0, nt)),
         ("image", "Image queries (in distribution)", range(nt, nt + suite["queries"]["image"]))]
TARGETS = (0.9, 0.95, 0.99)
SYSTEMS = [("vexact", "LIMINAL", "#2a78d6"), ("faiss-hnsw", "faiss HNSW", "#eb6834"),
           ("pynndescent", "pynndescent", "#6250d6"), ("faiss-ivfpqfs", "faiss IVF-PQ fast scan", "#e34948")]
EXACT = [(("exact", '{"k":10}'), "exact k-NN, k = 10", "-", "o"),
         (("threshold", '{"share":0.0001}'), "threshold, 0.01% answer", "--", "s"),
         (("threshold", '{"share":0.01}'), "threshold, 1% answer", ":", "^")]
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"


def read(ds, sysn):
    p = root / ds / f"{sysn}.csv"
    return list(csv.DictReader(open(p))) if p.exists() else []


def cells(ds, sysn, qtype, qs):
    """{(setting, param): (mean recall, median ms)} over the queries qs."""
    g = collections.defaultdict(lambda: ([], []))
    for r in read(ds, sysn):
        if r["type"] == qtype and r["filter"] == "none" and int(r["query"]) in qs:
            k = (r["setting"], r["param"])
            g[k][0].append(float(r["median_ms"]))
            g[k][1].append(float(r["recall"]) if r["recall"] else float("nan"))
    return {k: (st.mean(rc), st.median(ms)) for k, (ms, rc) in g.items()}


def at_recall(c, t):
    """(ms, grid point) of the fastest point reaching t, or (None, best recall, its ms)."""
    ok = [(ms, k) for k, (rc, ms) in c.items() if rc >= t]
    if ok:
        return min(ok)
    if not c:
        return None
    k = max(c, key=lambda k: (c[k][0], -c[k][1]))
    return (None, c[k][0], c[k][1])


def slope(xs, ys):
    pts = [(x, y) for x, y in zip(xs, ys) if y]
    if len(pts) < 2 or pts[0][0] != xs[0] or pts[-1][0] != xs[-1]:
        return None
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    return math.log(y1 / y0) / math.log(x1 / x0)


def main():
    approx = {(s, kind, ds): cells(ds, s, "approx", qs) for s, *_ in SYSTEMS for kind, _, qs in KINDS for ds in dss}
    exact = {(key, kind, ds): cells(ds, "vexact", key[0], qs) for key, *_ in EXACT for kind, _, qs in KINDS
             for ds in dss}
    xs = [NS[d] for d in dss]

    fig, axes = plt.subplots(2, 4, figsize=(17, 8.6), sharex=True)
    table = collections.OrderedDict()
    for row, (kind, ktitle, qs) in enumerate(KINDS):
        for col, t in enumerate(TARGETS):
            ax = axes[row, col]
            for sysn, name, colr in SYSTEMS:
                ys, best = [], []
                for ds in dss:
                    r = at_recall(approx[(sysn, kind, ds)], t)
                    if r is None:
                        ys.append(None)
                        best.append(None)
                    elif r[0] is None:
                        ys.append(None)
                        best.append(r)
                    else:
                        ys.append(r[0])
                        best.append(None)
                table[(kind, f"approximate k-NN, recall {t}", name)] = (ys, best)
                if not any(y is not None or b is not None for y, b in zip(ys, best)):
                    continue
                lw = 2.4 if sysn == "vexact" else 1.6
                # a line through consecutive sizes that reach the target; a gap where one does not
                segx, segy = [], []
                for x, y in zip(xs + [None], ys + [None]):
                    if y is None:
                        if segx:
                            ax.plot(segx, segy, color=colr, lw=lw, marker="o", ms=5 if sysn == "vexact" else 4,
                                    zorder=3)
                        segx, segy = [], []
                    else:
                        segx.append(x)
                        segy.append(y)
                for x, b in zip(xs, best):
                    if b is not None:
                        ax.scatter(x, b[2], s=34, facecolor="white", edgecolor=colr, lw=1.4, zorder=4)
            ax.set_title(f"{ktitle.split(' (')[0]}: recall@10 ≥ {t}", fontsize=10, color=INK, loc="left")
        ax = axes[row, 3]
        for key, label, ls, mk in EXACT:
            ys = []
            for ds in dss:
                c = exact[(key, kind, ds)]
                pt = [v for k, v in c.items() if k[1] == key[1]]
                ys.append(pt[0][1] if pt else None)
            table[(kind, label, "LIMINAL")] = (ys, [None] * len(ys))
            px = [x for x, y in zip(xs, ys) if y is not None]
            py = [y for y in ys if y is not None]
            if px:
                ax.plot(px, py, color="#2a78d6", lw=2.0, ls=ls, marker=mk, ms=5, label=label, zorder=3)
        ax.set_title(f"{ktitle.split(' (')[0]}: LIMINAL exact and threshold", fontsize=10, color=INK, loc="left")
        ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    for ax in axes.flat:
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(xs)
        ax.set_xticklabels([mlabel(x) for x in xs], fontsize=8.5, color=MUTED)
        ax.minorticks_off()
        ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.tick_params(axis="y", labelsize=8.5, labelcolor=MUTED, length=0)
        ax.tick_params(axis="x", length=0)
        ax.grid(color=GRID, lw=0.8, zorder=0)
        for sp_ in ("top", "right"):
            ax.spines[sp_].set_visible(False)
        for sp_ in ("left", "bottom"):
            ax.spines[sp_].set_color(GRID)
    for row in range(2):
        axes[row, 0].set_ylabel(f"{KINDS[row][1]}\nms per query (log)", fontsize=9, color=INK)
    for ax in axes[1]:
        ax.set_xlabel("rows in the corpus (log)", fontsize=8.5, color=MUTED)
    handles = [plt.Line2D([], [], color=c, marker="o", lw=2, label=n) for _, n, c in SYSTEMS]
    handles.append(plt.Line2D([], [], ls="", marker="o", markerfacecolor="white", markeredgecolor=MUTED,
                              label="recall not reached: best grid point's time"))
    fig.legend(handles=handles, loc="upper right", ncol=len(handles), frameon=False, fontsize=8.5,
               bbox_to_anchor=(0.995, 1.0))
    fig.suptitle("Query time against corpus size, LAION (CLIP ViT-B/32, 512 dimensions)", fontsize=12, color=INK,
                 x=0.01, ha="left", y=0.985)
    fig.text(0.01, 0.925, "One thread pinned to one core; median over 100 queries of each query's median of "
             f"{suite['reps']} repetitions. Approximate: each system's fastest grid point whose mean recall@10 "
             "reaches the target. Unfiltered.", fontsize=8, color=MUTED)
    notes = []
    for ds in dss:
        p = root / ds / "builds.csv"
        bad = sorted({r["system"] for r in csv.DictReader(open(p)) if r["status"] != "ok"}) if p.exists() else []
        for sysn in bad:
            name = dict((s, n) for s, n, _ in SYSTEMS).get(sysn, sysn)
            notes.append(f"{name}: no point at {mlabel(NS[ds])} ({[r['status'] for r in csv.DictReader(open(p)) if r['system'] == sysn][0]} "
                         f"in {suite['mem_max']} of memory)")
    if notes:
        fig.text(0.01, 0.905, "; ".join(notes) + ".", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.9 if notes else 0.92))
    png = root / "scale_size.png"
    fig.savefig(png, dpi=150, facecolor="white")
    print(png)
    write_report(table, xs)


def held(sysn, d):
    """The memory held after the build: runsys's held_after_build_gib (anonymous memory plus the resident pages mapped
    from the system's work directory); for rows from before it was recorded, anonymous memory, and for vexact (whose
    build process maps its saved index and does not read the corpus itself) the process's whole RSS."""
    if "held_after_queries_gib" in d:
        return d["held_after_queries_gib"]
    if "held_after_build_gib" in d:
        return d["held_after_build_gib"]
    return d.get("rss_after_build_gib" if sysn == "vexact" else "anon_after_build_gib", "?")


def mlabel(x):
    return f"{x / 1e6:.3g}M"


def fmt_ms(y):
    return "" if y is None else (f"{y:.3g}" if y < 100 else f"{y:.0f}")


def write_report(table, xs):
    hdr = "| query kind | measure | system | " + " | ".join(mlabel(x) for x in xs) + \
        " | slope (log-log, first to last) |"
    lines = [f"# {suite['name']}: query time against corpus size", "",
             "Milliseconds per query (median over the kind's 100 queries of each query's median of "
             f"{suite['reps']} repetitions), one thread on one pinned core. Approximate k-NN: each system's fastest "
             "grid point whose mean recall@10 over those queries reaches the target; `n/r (0.97)` = not reached, "
             "best mean recall in brackets. The slope is d log(time) / d log(N) between the smallest and the "
             "largest size (1 = linear in N).", "", "![scale_size](scale_size.png)", "", hdr,
             "|" + "---|" * (len(xs) + 4)]
    for (kind, measure, name), (ys, best) in table.items():
        cells_ = []
        for y, b in zip(ys, best):
            cells_.append(fmt_ms(y) if y is not None else (f"n/r ({b[1]:.3f})" if b else "–"))
        sl = slope(xs, ys)
        lines.append(f"| {kind} | {measure} | {name} | " + " | ".join(cells_) + f" | {'' if sl is None else f'{sl:.2f}'} |")
    lines += ["", "## Builds", "",
              "Per system and size: build seconds on 8 threads (cores 0-7) / the build's peak RSS in GiB (the larger "
              "of the process's and its children's, vexact's fit.py; it includes the pages of the memory-mapped "
              "corpus file the build read, about 1 GiB per million rows) / the memory the query process holds once its "
              "queries have run, GiB: anonymous memory plus the resident pages of files mapped from its work "
              "directory (vexact maps its saved index), the mapped corpus excluded (for rows from before that was "
              "recorded, the same just after the build) / the index's size, "
              "GiB (vexact: its work directory on disk, the fit's Xs.npy and the saved index; faiss: vectors and "
              "graph or codes, computed; pynndescent: its f32 vectors and search graph).", "",
              "| system | build | " + " | ".join(mlabel(x) for x in xs) + " |",
              "|" + "---|" * (len(xs) + 2)]
    rows = collections.OrderedDict()
    for i, ds in enumerate(dss):
        p = root / ds / "builds.csv"
        if not p.exists():
            continue
        for r in csv.DictReader(open(p)):
            key = (r["system"], r.get("setting", ""))
            rows.setdefault(key, [""] * len(dss))
            if r["status"] == "ok":
                d = json.loads(r["detail"] or "{}")
                rows[key][i] = f"{float(r['build_s']):.0f} / {r['peak_rss_gib']} / " \
                    f"{held(r['system'], d)} / {float(r['index_gib']):.2f}"
            else:
                rows[key][i] = f"{r['status']}: {r['detail']}"
    for (sysn, setting), v in sorted(rows.items()):
        build = {"n_neighbors=40": "NN-40", "n_neighbors=80": "NN-80-accurate"}.get(setting.split(",")[0], setting)
        lines.append(f"| {sysn} | {build or 'default'} | " + " | ".join(v) + " |")
    (root / "REPORT.md").write_text("\n".join(lines) + "\n")
    print(root / "REPORT.md")


if __name__ == "__main__":
    main()
