"""How query time grows with the corpus (the scale-size suite): log-log, rows against ms per query.

Rows of panels: text queries (out of distribution) and image queries (in distribution). Columns: approximate k-NN at
recall 0.9, 0.95 and 0.99 (each system's fastest grid point whose mean recall@10 over that kind's queries reaches the
target; a cell's time is the median over those queries of each query's median repetition), then LIMINAL's exact k-NN
(k = 10) and threshold queries (0.01% and 1% of the corpus answering). A system that does not reach a recall at a size
leaves a gap, with a hollow marker at its best grid point's time. For the scale-size suite, LIMINAL fitted with 2,000
items per cluster at every size (2,356 at 9.65M, the fewest the library encodes without anchors) is drawn dashed when
its results exist: the scale-size-pc2000 suite's rows where fit.py's default is larger, the default's elsewhere, where
the two fits are the same. Also writes REPORT.md beside the PNG: the same numbers, the log-log slope from the smallest size to the largest, and the builds.
A suite whose threshold type names `counts` (scale-size-count) gets its own chart instead, scale_size_count.png:
LIMINAL's threshold time against N with one line per answer size in rows, text and image queries apart, and the
scale-size suite's fixed-share lines for comparison (`count_main`).
Usage: python3 bench/plot_scale.py [results/scale-size dir] [suite name]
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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "crates", "liminal",
                                "tools"))
from rules import per_cluster  # noqa: E402

suite = S.SUITES[sys.argv[2] if len(sys.argv) > 2 else "scale-size"]
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", suite["name"]))
dss = [d for d in suite["datasets"] if (root / d).is_dir()]
NS = {d: DATASETS[d]["N"] for d in dss}
nt = suite["queries"]["text"]
KINDS = [("text", "Text queries (out of distribution)", range(0, nt)),
         ("image", "Image queries (in distribution)", range(nt, nt + suite["queries"]["image"]))]
TARGETS = (0.9, 0.95, 0.99)
SYSTEMS = [("liminal", "LIMINAL", "#2a78d6"), ("faiss-hnsw", "faiss HNSW", "#eb6834"),
           ("pynndescent", "pynndescent", "#6250d6"), ("faiss-ivfpqfs", "faiss IVF-PQ fast scan", "#e34948")]
EXACT = [(("exact", '{"k":10}'), "exact k-NN, k = 10", "-", "o"),
         (("threshold", '{"share":0.0001}'), "threshold, 0.01% answer", "--", "s"),
         (("threshold", '{"share":0.01}'), "threshold, 1% answer", ":", "^")]
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
# LIMINAL with a fixed cluster size: its suite, the items per cluster it fits, its name
FIXED = ("scale-size-pc2000", 2000, "LIMINAL, ~2,000 per cluster")
fixed_root = root.parent / FIXED[0]
has_fixed = suite["name"] == "scale-size" and fixed_root.is_dir()


def read(ds, sysn, base=None):
    p = (base or root) / ds / f"{sysn}.csv"
    return list(csv.DictReader(open(p))) if p.exists() else []


def fixed_base(ds):
    """Where the fixed-cluster-size LIMINAL's rows for ds are: the default's where its fit has that cluster size, else
    the fixed suite's (None when that has not run at ds)."""
    if per_cluster(NS[ds]) == FIXED[1]:
        return root
    return fixed_root if (fixed_root / ds / "liminal.csv").exists() else None


def cells(ds, sysn, qtype, qs, base=None):
    """{(setting, param): (mean recall, median ms)} over the queries qs."""
    g = collections.defaultdict(lambda: ([], []))
    for r in read(ds, sysn, base) if base is not False else []:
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


def interp_at(c, t):
    """LIMINAL's ms at mean recall t, log-linear between the two psi grid points either side of it (None outside)."""
    pts = sorted((json.loads(k[1])["psi"], rc, ms) for k, (rc, ms) in c.items())
    for (_, r0, m0), (_, r1, m1) in zip(pts, pts[1:]):
        if r0 < t <= r1:
            return math.exp(math.log(m0) + (t - r0) / (r1 - r0) * (math.log(m1) - math.log(m0)))
    return None


def slope(xs, ys):
    pts = [(x, y) for x, y in zip(xs, ys) if y]
    if len(pts) < 2 or pts[0][0] != xs[0] or pts[-1][0] != xs[-1]:
        return None
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    return math.log(y1 / y0) / math.log(x1 / x0)


def main():
    if suite["types"]["threshold"].get("counts"):
        return count_main()
    approx = {(s, kind, ds): cells(ds, s, "approx", qs) for s, *_ in SYSTEMS for kind, _, qs in KINDS for ds in dss}
    exact = {(key, kind, ds): cells(ds, "liminal", key[0], qs) for key, *_ in EXACT for kind, _, qs in KINDS
             for ds in dss}
    xs = [NS[d] for d in dss]
    if has_fixed:
        fb = {ds: fixed_base(ds) for ds in dss}
        fapprox = {(kind, ds): cells(ds, "liminal", "approx", qs, fb[ds] or False) for kind, _, qs in KINDS for ds in dss}
        fexact = {(key, kind, ds): cells(ds, "liminal", key[0], qs, fb[ds] or False) for key, *_ in EXACT
                  for kind, _, qs in KINDS for ds in dss}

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
                lw = 2.4 if sysn == "liminal" else 1.6
                # a line through consecutive sizes that reach the target; a gap where one does not
                segx, segy = [], []
                for x, y in zip(xs + [None], ys + [None]):
                    if y is None:
                        if segx:
                            ax.plot(segx, segy, color=colr, lw=lw, marker="o", ms=5 if sysn == "liminal" else 4,
                                    zorder=3)
                        segx, segy = [], []
                    else:
                        segx.append(x)
                        segy.append(y)
                for x, b in zip(xs, best):
                    if b is not None:
                        ax.scatter(x, b[2], s=34, facecolor="white", edgecolor=colr, lw=1.4, zorder=4)
            if has_fixed:
                ys = [r[0] if r and r[0] is not None else None
                      for r in (at_recall(fapprox[(kind, ds)], t) for ds in dss)]
                table[(kind, f"approximate k-NN, recall {t}", FIXED[2])] = (
                    ys, [r if r and r[0] is None else None for r in (at_recall(fapprox[(kind, ds)], t) for ds in dss)])
                px = [x for x, y in zip(xs, ys) if y is not None]
                ax.plot(px, [y for y in ys if y is not None], color="#2a78d6", lw=1.8, ls="--", marker="D", ms=3.5,
                        zorder=4)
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
            if has_fixed:
                fy = []
                for ds in dss:
                    pt = [v for k, v in fexact[(key, kind, ds)].items() if k[1] == key[1]]
                    fy.append(pt[0][1] if pt else None)
                table[(kind, label, FIXED[2])] = (fy, [None] * len(fy))
                # from the last size the two fits share, so the variant shows where it departs
                own = [i for i, ds in enumerate(dss) if fb[ds] is fixed_root and fy[i] is not None]
                if own:
                    i0 = max(0, own[0] - 1)
                    ax.plot([xs[i] for i in range(i0, len(xs)) if fy[i] is not None],
                            [y for y in fy[i0:] if y is not None], color="#8db7ea", lw=1.6, ls=ls, marker="D", ms=3.5,
                            zorder=2)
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
    if has_fixed:
        handles.insert(1, plt.Line2D([], [], color="#2a78d6", ls="--", marker="D", ms=3.5, lw=1.8,
                                     label=FIXED[2] + " (exact and threshold: pale)"))
    handles.append(plt.Line2D([], [], ls="", marker="o", markerfacecolor="white", markeredgecolor=MUTED,
                              label="recall not reached: best grid point's time"))
    fig.legend(handles=handles, loc="upper right", ncol=(len(handles) + 1) // 2 if has_fixed else len(handles),
               frameon=False, fontsize=8.5,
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
    interp = collections.OrderedDict()
    for kind, _, _ in KINDS:
        for t in TARGETS:
            interp[(kind, t, "LIMINAL")] = [interp_at(approx[("liminal", kind, ds)], t) for ds in dss]
            if has_fixed:
                interp[(kind, t, FIXED[2])] = [interp_at(fapprox[(kind, ds)], t) for ds in dss]
    write_report(table, xs, interp)


def held(sysn, d):
    """The memory held after the build: runsys's held_after_build_gib (anonymous memory plus the resident pages mapped
    from the system's work directory); for rows from before it was recorded, anonymous memory, and for liminal (whose
    build process maps its saved index and does not read the corpus itself) the process's whole RSS."""
    if "held_after_queries_gib" in d:
        return d["held_after_queries_gib"]
    if "held_after_build_gib" in d:
        return d["held_after_build_gib"]
    return d.get("rss_after_build_gib" if sysn == "liminal" else "anon_after_build_gib", "?")


def mlabel(x):
    return f"{x / 1e6:.3g}M"


def fmt_ms(y):
    return "" if y is None else (f"{y:.3g}" if y < 100 else f"{y:.0f}")


def write_report(table, xs, interp):
    hdr = "| query kind | measure | system | " + " | ".join(mlabel(x) for x in xs) + \
        " | slope (log-log, first to last) |"
    lines = [f"# {suite['name']}: query time against corpus size", "",
             "Milliseconds per query (median over the kind's 100 queries of each query's median of "
             f"{suite['reps']} repetitions), one thread on one pinned core. Approximate k-NN: each system's fastest "
             "grid point whose mean recall@10 over those queries reaches the target; `n/r (0.97)` = not reached, "
             "best mean recall in brackets. The slope is d log(time) / d log(N) between the smallest and the "
             "largest size (1 = linear in N)." + (
                 f" `{FIXED[2]}` (dashed): LIMINAL fitted with `--per-cluster {FIXED[1]}` (results/{FIXED[0]}), or at "
                 "9.65M 2,356, the fewest that keep the clusters within the 4,096 the library encodes without anchors; "
                 f"at the sizes where fit.py's default is already {FIXED[1]:,} per cluster its rows are the default's."
                 if has_fixed else ""), "", "![scale_size](scale_size.png)", "", hdr,
             "|" + "---|" * (len(xs) + 4)]
    for (kind, measure, name), (ys, best) in table.items():
        cells_ = []
        for y, b in zip(ys, best):
            cells_.append(fmt_ms(y) if y is not None else (f"n/r ({b[1]:.3f})" if b else "–"))
        sl = slope(xs, ys)
        lines.append(f"| {kind} | {measure} | {name} | " + " | ".join(cells_) + f" | {'' if sl is None else f'{sl:.2f}'} |")
    lines += ["", "## LIMINAL between grid points", "",
              "The fastest grid point reaching a recall moves in steps of psi, so a size's time can jump when its "
              "recall sits just under the target at one point. Here LIMINAL's ms at exactly the target, interpolated "
              "log-linearly in time between the two psi grid points either side of it (the same rows).", "",
              "| query kind | recall | system | " + " | ".join(mlabel(x) for x in xs) + " | slope |",
              "|" + "---|" * (len(xs) + 4)]
    for (kind, t, name), ys in interp.items():
        sl = slope(xs, ys)
        lines.append(f"| {kind} | {t} | {name} | " + " | ".join(fmt_ms(y) if y else "–" for y in ys)
                     + f" | {'' if sl is None else f'{sl:.2f}'} |")
    lines += ["", "## Builds", "",
              "Per system and size: build seconds on 8 threads (cores 0-7) / the build's peak RSS in GiB (the larger "
              "of the process's and its children's, liminal's fit.py; it includes the pages of the memory-mapped "
              "corpus file the build read, about 1 GiB per million rows) / the memory the query process holds once its "
              "queries have run, GiB: anonymous memory plus the resident pages of files mapped from its work "
              "directory (liminal maps its saved index), the mapped corpus excluded (for rows from before that was "
              "recorded, the same just after the build) / the index's size, "
              "GiB (liminal: its work directory on disk, the fit's Xs.npy and the saved index; faiss: vectors and "
              "graph or codes, computed; pynndescent: its f32 vectors and search graph).", "",
              "| system | build | " + " | ".join(mlabel(x) for x in xs) + " |",
              "|" + "---|" * (len(xs) + 2)]
    rows = collections.OrderedDict()
    for i, ds in enumerate(dss):
        for base, label in [(root, None)] + ([(fixed_root, "~2,000 per cluster")] if has_fixed else []):
            add_builds(rows, base / ds / "builds.csv", i, label)
    for (sysn, setting), v in sorted(rows.items()):
        build = {"n_neighbors=40": "NN-40", "n_neighbors=80": "NN-80-accurate"}.get(setting.split(",")[0], setting)
        lines.append(f"| {sysn} | {build or 'default'} | " + " | ".join(v) + " |")
    (root / "REPORT.md").write_text("\n".join(lines) + "\n")
    print(root / "REPORT.md")


def add_builds(rows, p, i, label):
    """builds.csv's rows at size i into rows[(system, build)], labelled `label` when given."""
    if not p.exists():
        return
    for r in csv.DictReader(open(p)):
        key = (r["system"], label or r.get("setting", ""))
        rows.setdefault(key, [""] * len(dss))
        if r["status"] == "ok":
            d = json.loads(r["detail"] or "{}")
            rows[key][i] = f"{float(r['build_s']):.0f} / {r['peak_rss_gib']} / " \
                f"{held(r['system'], d)} / {float(r['index_gib']):.2f}"
        else:
            rows[key][i] = f"{r['status']}: {r['detail']}"


COUNT_COLOURS = ["#9ec5f0", "#5e9fe3", "#2a78d6", "#1b4f99", "#0d2b5c"]


def count_main():
    """The fixed-answer-size threshold chart and REPORT.md (scale-size-count): ms per query against N, one line per
    answer size (a size the corpus does not exceed is not applicable), with the scale-size suite's fixed shares
    dashed in grey; the slope per line between its first and last size."""
    counts = suite["types"]["threshold"]["counts"]
    share_root = root.parent / "scale-size"
    xs = [NS[d] for d in dss]
    lines_ = []  # (kind, label, ys, colour, style)
    for kind, _, qs in KINDS:
        for m, colr in zip(counts, COUNT_COLOURS):
            ys = []
            for ds in dss:
                pt = [v for k, v in cells(ds, "liminal", "threshold", qs).items() if json.loads(k[1]).get("count") == m]
                ys.append(pt[0][1] if pt else None)
            lines_.append((kind, f"{m:,} rows", ys, colr, "-"))
        for key, label, *_ in EXACT[1:]:
            ys = []
            for ds in dss:
                pt = [v for k, v in cells(ds, "liminal", key[0], qs, share_root).items() if k[1] == key[1]]
                ys.append(pt[0][1] if pt else None)
            lines_.append((kind, label.replace("threshold, ", "").replace(" answer", " of the corpus"), ys, MUTED,
                           "--" if "0.01%" in label else ":"))
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True)
    for ax, (kind, ktitle, _) in zip(axes, KINDS):
        for k, label, ys, colr, ls in lines_:
            if k != kind:
                continue
            px = [x for x, y in zip(xs, ys) if y is not None]
            sl = slope(px, [y for y in ys if y is not None]) if len(px) > 1 else None
            ax.plot(px, [y for y in ys if y is not None], color=colr, ls=ls, lw=2.0 if ls == "-" else 1.4, marker="o",
                    ms=4.5 if ls == "-" else 3, label=label + ("" if sl is None else f" (slope {sl:.2f})"), zorder=3)
        ax.set_title(ktitle, fontsize=10, color=INK, loc="left")
        ax.legend(fontsize=7.5, frameon=False, loc="upper left")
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
        ax.set_xlabel("rows in the corpus (log)", fontsize=8.5, color=MUTED)
    axes[0].set_ylabel("ms per query (log)", fontsize=9, color=INK)
    fig.suptitle("LIMINAL threshold queries against corpus size: a fixed answer size in rows, and a fixed share",
                 fontsize=12, color=INK, x=0.01, ha="left", y=0.985)
    fig.text(0.01, 0.895, "LAION (CLIP ViT-B/32, 512 d), default fit, in memory. One thread pinned to one core; median "
             f"over 100 queries of each query's median of {suite['reps']} repetitions. Threshold: the midpoint between "
             "the m-th and (m+1)-th similarity.\nGrey: the scale-size suite's fixed shares. "
             "Slopes: d log(time) / d log(N) from a line's first size to its last.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    png = root / "scale_size_count.png"
    fig.savefig(png, dpi=150, facecolor="white")
    print(png)
    hdr = "| query kind | answer | " + " | ".join(mlabel(x) for x in xs) + " | slope (log-log, first to last size) |"
    out = [f"# {suite['name']}: threshold queries with a fixed answer size", "",
           "LIMINAL (default fit, in memory, the saved index reopened), milliseconds per query: the median over the "
           f"kind's 100 queries of each query's median of {suite['reps']} repetitions, one thread on one pinned core. "
           "Each query's threshold is the midpoint between its m-th and (m+1)-th similarity over the corpus "
           "(`prep_scale.add_counts`), so it answers m rows at every size; `n/a` where the corpus holds no more than "
           "m rows. The fixed-share rows are the scale-size suite's, for comparison. The slope is d log(time) / "
           "d log(N) between the first and last size a line has (1 = linear in N).", "",
           "![scale_size_count](scale_size_count.png)", "", hdr, "|" + "---|" * (len(xs) + 3)]
    for kind, label, ys, _, _ in lines_:
        cs = []
        for x, y in zip(xs, ys):
            m = int(label.split(" ")[0].replace(",", "")) if label.endswith("rows") else 0
            cs.append(fmt_ms(y) if y is not None else ("n/a" if m >= x else "–"))
        px = [x for x, y in zip(xs, ys) if y is not None]
        sl = slope(px, [y for y in ys if y is not None]) if len(px) > 1 else None
        out.append(f"| {kind} | {label} | " + " | ".join(cs) + f" | {'' if sl is None else f'{sl:.2f}'}"
                   + ("" if not px or px[0] == xs[0] else f" (from {mlabel(px[0])})") + " |")
    rows = collections.OrderedDict()
    for i, ds in enumerate(dss):
        add_builds(rows, root / ds / "builds.csv", i, None)
    out += ["", "## Builds", "", "LIMINAL per size: build seconds on 8 threads / the build's peak RSS, GiB / the memory "
            "the query process holds after its queries, GiB / the index's size on disk, GiB (as in "
            "results/scale-size/REPORT.md).", "", "| system | " + " | ".join(mlabel(x) for x in xs) + " |",
            "|" + "---|" * (len(xs) + 1)]
    for (sysn, _), v in rows.items():
        out.append(f"| {sysn} | " + " | ".join(v) + " |")
    (root / "REPORT.md").write_text("\n".join(out) + "\n")
    print(root / "REPORT.md")


if __name__ == "__main__":
    main()
