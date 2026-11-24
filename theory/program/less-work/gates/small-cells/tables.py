# Tables for RESULTS.md from WORK/<name>/m*_s*.csv; writes out/*.md and copies the small CSVs to out/.
# Everything is the IDEALISED READER (whole cells, exact scores inside a read cell, fixed count), not the library's.
#   python3 tables.py
import glob, os, shutil
import numpy as np, pandas as pd
from common import WORK, HERE, meta

OUT = f"{HERE}/out"; os.makedirs(OUT, exist_ok=True)
DS = [d for d in ("yahoo", "glove", "laion") if glob.glob(f"{WORK}/{d}/m1_*_s*.csv")]


def load(pat):
    fs = [f for d in DS for f in glob.glob(f"{WORK}/{d}/{pat}")]
    if not fs:
        return None
    df = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    return df


def fmt(x, d=0):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    return f"{x:,.{d}f}"


def ms(v, d=0):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    if len(v) == 0:
        return "–"
    s = f"{v.mean():,.{d}f}"
    if len(v) > 1:
        s += f" ±{100 * v.std(ddof=0) / v.mean():.0f}%"
    return s + ("" if len(v) >= 3 else f" ({len(v)} seed{'s' if len(v) > 1 else ''})")


lines = []
m1 = load("m1_*_s*.csv")
if m1 is not None:
    m1 = m1.drop_duplicates(subset=["dataset", "kind", "arrangement", "size", "seed", "order", "recall", "psi_parent", "P"])
    m1.to_csv(f"{OUT}/m1_all.csv", index=False)
    lines.append("## T1. Prize curve: rows read (mean over seeds ± seed sd as % of mean), cells read, centres scored\n")
    for (d, k), g in m1.groupby(["dataset", "kind"], sort=False):
        for r in (0.9, 0.95, 0.99):
            lines.append(f"\n### {d} {k}, recall {r}\n")
            lines.append("| arrangement | rows/cell | cells | μ | μ+ψσ | clairvoyant | gap (μ+ψσ / clair.) | cells read μ+ψσ, clair. | centres scored |")
            lines.append("|---|---|---|---|---|---|---|---|---|")
            for arr in ("flat", "nest_all"):
                for size in sorted(g["size"].unique()):
                    h = g[(g.arrangement == arr) & (g["size"] == size) & (g.recall == r)]
                    if h.empty:
                        continue
                    get = lambda o: h[h.order == o].sort_values("seed")
                    mu, mp, cl = get("mu"), get("mupsi"), get("clairvoyant")
                    gap = (mp.rows_read.values / cl.rows_read.values) if len(mp) == len(cl) else [np.nan]
                    lines.append(f"| {arr} | {size} | {h.K.mean():,.0f} | {ms(mu.rows_read)} | {ms(mp.rows_read)} | "
                                 f"{ms(cl.rows_read)} | {np.mean(gap):.1f} | {mp.cells_read.mean():,.1f}, {cl.cells_read.mean():,.1f} | "
                                 f"{h.centres_scored.mean():,.0f} |")
    # nested policies
    lines.append("\n## T1b. Nested routing policies (μ+ψσ on sub-cells): the cheapest setting whose rows are within 10% of scoring every sub-centre\n")
    lines.append("| dataset, queries | rows/cell | recall | all sub-centres: rows, centres | lazy: rows, centres (ψ_p) | best P: rows, centres (P) | flat same size: rows, centres |")
    lines.append("|---|---|---|---|---|---|---|")
    for (d, k), g in m1.groupby(["dataset", "kind"], sort=False):
        for size in sorted(g[g.arrangement == "nest_all"]["size"].unique()):
            for r in (0.9, 0.95, 0.99):
                base = g[(g.arrangement == "nest_all") & (g["size"] == size) & (g.recall == r) & (g.order == "mupsi")]
                fl = g[(g.arrangement == "flat") & (g["size"] == size) & (g.recall == r) & (g.order == "mupsi")]
                cells = []
                for arr, par in (("nest_lazy", "psi_parent"), ("nest_bestP", "P")):
                    h = g[(g.arrangement == arr) & (g["size"] == size) & (g.recall == r)]
                    agg = h.groupby(par).agg(rows=("rows_read", "mean"), cen=("centres_scored", "mean"),
                                             nseeds=("rows_read", lambda v: np.isfinite(v).sum())).reset_index()
                    agg = agg[agg.nseeds == h.seed.nunique()]
                    ok = agg[agg.rows <= 1.1 * base.rows_read.mean()]
                    if ok.empty:
                        cells.append("–")
                    else:
                        b = ok.sort_values("cen").iloc[0]
                        cells.append(f"{b.rows:,.0f}, {b.cen:,.0f} ({b[par]:g})")
                lines.append(f"| {d} {k} | {size} | {r} | {base.rows_read.mean():,.0f}, {base.centres_scored.mean():,.0f} | "
                             f"{cells[0]} | {cells[1]} | {fl.rows_read.mean():,.0f}, {fl.centres_scored.mean():,.0f} |")
    # audit reproduction
    lines.append("\n## T1c. The audit's ratio: clairvoyant over whole 2,000-row clusters / clairvoyant over nested cells (per seed, then mean)\n")
    lines.append("| dataset, queries | recall | 1,000 | 500 | 250 | 125 | 62 | 31 | flat 31 (clair. flat 2,000 / clair. flat 31) |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for (d, k), g in m1.groupby(["dataset", "kind"], sort=False):
        for r in (0.9, 0.95, 0.99):
            c = g[(g.order == "clairvoyant") & (g.recall == r)]
            par = c[(c.arrangement == "flat") & (c["size"] == 2000)].set_index("seed").rows_read
            cs = []
            for size in (1000, 500, 250, 125, 62, 31):
                ch = c[(c.arrangement == "nest_all") & (c["size"] == size)].set_index("seed").rows_read
                v = (par / ch).dropna()
                cs.append(f"{v.mean():.1f}" if len(v) else "–")
            f31 = c[(c.arrangement == "flat") & (c["size"] == 31)].set_index("seed").rows_read
            v = (par / f31).dropna()
            lines.append(f"| {d} {k} | {r} | " + " | ".join(cs) + f" | {v.mean():.1f} |" if len(v) else
                         f"| {d} {k} | {r} | " + " | ".join(cs) + " | – |")
open(f"{OUT}/tables_m1.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
