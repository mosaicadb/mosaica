# The bill [model]: counts of the idealised reader (out/F_*.csv, out/N_*.csv) priced in u, one first-level row read,
# with constants from the open-cost study (gates/open-cost/RESULTS.md, §1, Tables 1A, 1B, 1C), then per query set,
# recall and seed: F's best (flat sizes 250 to 2,000, with or without the stored level) against N's best (125- or
# 31-row sub-cells, best P), under two price lists. Writes out/bill_*.csv and out/tables.md.
#   python3 bill.py
import glob, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")

# ---- constants [measured by the open-cost study; LAION and glove at 2,000 rows a cluster, yahoo at 1,000 (its 2,000
# build was lost); each the mean of recall 0.9 and 0.95]
def mean(*x):
    return float(np.mean(x))
OC = {
    # candidate row = (candidates + level rows, Table 1A, u) / candidates (Table 1B)
    "row": {("laion", "image"): mean((14626 + 51661) / 13536, (25252 + 77283) / 29606),
            ("laion", "text"): mean((39990 + 177562) / 51875, (75404 + 331623) / 106802),
            ("yahoo", "item"): mean((6967 + 28382) / 6861, (12836 + 60332) / 15506),
            ("glove", "item"): mean((23079 + 50393) / 25848, (41780 + 93004) / 51968)},
    # centre score, per occurrence (Table 1C, last column)
    "score": {("laion", "image"): mean(9.90, 8.56), ("laion", "text"): mean(7.75, 10.00),
              ("yahoo", "item"): mean(4.33, 4.84), ("glove", "item"): mean(1.77, 2.12)},
    # ordering, per centre = Table 1A "order" / K (K = 500, 500, 677, 592)
    "order": {("laion", "image"): mean(2521, 2657) / 500, ("laion", "text"): mean(3712, 5634) / 500,
              ("yahoo", "item"): mean(2749, 3493) / 677, ("glove", "item"): mean(4529, 6840) / 592},
    # opening a cluster on the index path (Table 1C); LAION: 1,000 and 2,000 rows, both recalls
    "open": {("laion", "image"): mean(1717, 1513, 2143, 1669), ("laion", "text"): mean(1959, 1868, 1922, 1804),
             ("yahoo", "item"): mean(1869, 1679), ("glove", "item"): mean(1130, 1052)},
    # a cluster's spread (sensitivity only): Table 1A "spreads" / Table 1B clusters visited
    "spread": {("laion", "image"): mean(5372 / 6.2, 7616 / 13.4), ("laion", "text"): mean(12334 / 25.9, 22060 / 53.6),
               ("yahoo", "item"): mean(3518 / 8.0, 6088 / 17.5), ("glove", "item"): mean(3032 / 21.9, 5581 / 46.6)},
}
LOOKUP = 0.2        # u a table look-up and add (open-cost §5.1, "a table entry and an add") [model]
LOOKUPS = dict(pq256=32, pq16=64)
PRICES = {"today": dict(open=None, run=300.0), "cheap": dict(open=600.0, run=50.0)}


def consts(ds, kind, price, run=None, spread=False):
    k = (ds, kind)
    c = dict(row=OC["row"][k], centre=OC["score"][k] + OC["order"][k], order=OC["order"][k],
             open=OC["open"][k] if PRICES[price]["open"] is None else PRICES[price]["open"],
             run=PRICES[price]["run"] if run is None else run, spread=OC["spread"][k] if spread else 0.0)
    c["key"] = dict(exact=c["centre"], int8=c["centre"], pq256=c["order"] + LOOKUP * 32, pq16=c["order"] + LOOKUP * 64)
    return c


def load():
    F = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{OUT}/F_*.csv"))], ignore_index=True)
    N = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{OUT}/N_*.csv"))], ignore_index=True)
    F["level"] = F["level"].astype(str)
    return F, N


def price_F(F, c):
    return c["row"] * F["rows"] + (c["open"] + c["spread"]) * F["cells"] + c["centre"] * F["centres"]


def price_N(N, c):
    key = N["desc"].map(c["key"])
    return (c["row"] * N["rows"] + c["open"] * N["parents"] + c["run"] * (N["cells"] - N["parents"]) + c["centre"] * N["centres"]
            + key * N["keys"] + c["spread"] * N["P"])


COMPACT = ["int8", "pq256", "pq16"]


def bests(F, N, price, run=None, spread=False):
    """per (dataset, kind, seed, recall): best F (with level allowed / without), best N compact / exact / per desc"""
    out = []
    for (ds, kind), fk in F.groupby(["dataset", "kind"]):
        c = consts(ds, kind, price, run, spread)
        fk = fk.assign(bill=price_F(fk, c))
        nk = N[(N.dataset == ds) & (N.kind == kind)]
        nk = nk.assign(bill=price_N(nk, c))
        for (seed, r), f in fk.groupby(["seed", "recall"]):
            n = nk[(nk.seed == seed) & (nk.recall == r)]
            if not len(n):
                continue
            row = dict(dataset=ds, kind=kind, seed=seed, recall=r)
            for lab, sel in (("F_level", f), ("F_none", f[f.level == "none"])):
                b = sel.loc[sel.bill.idxmin()]
                row.update({f"{lab}": b.bill, f"{lab}_size": b["size"], f"{lab}_rows": b.rows, f"{lab}_cells": b.cells,
                            f"{lab}_centres": b.centres, f"{lab}_lvl": b.level, f"{lab}_G": b.G})
            for lab, sel in (("N_compact", n[n.desc.isin(COMPACT)]), ("N_exact", n[n.desc == "exact"]), ("N_int8", n[n.desc == "int8"]),
                             ("N_pq256", n[n.desc == "pq256"]), ("N_pq16", n[n.desc == "pq16"])):
                b = sel.loc[sel.bill.idxmin()]
                row.update({f"{lab}": b.bill, f"{lab}_desc": b.desc, f"{lab}_size": b["size"], f"{lab}_P": b.P, f"{lab}_rows": b.rows,
                            f"{lab}_cells": b.cells, f"{lab}_parents": b.parents, f"{lab}_keys": b["keys"], f"{lab}_centres": b.centres})
            out.append(row)
    return pd.DataFrame(out)


def rows_only(F, N):
    out = []
    for (ds, kind, seed, r), f in F.groupby(["dataset", "kind", "seed", "recall"]):
        n = N[(N.dataset == ds) & (N.kind == kind) & (N.seed == seed) & (N.recall == r)]
        if not len(n):
            continue
        row = dict(dataset=ds, kind=kind, seed=seed, recall=r)
        for s in (250, 500, 1000, 2000):
            x = f[(f["size"] == s) & (f.level == "none")]
            row[f"F{s}"] = x.rows.min() if len(x) else np.nan
        row["F_best"] = f.rows.min()
        for lab, sel in (("N_compact", n[n.desc.isin(COMPACT)]), ("N_exact", n[n.desc == "exact"])):
            row[lab] = sel.rows.min()
        for d in ("exact", "int8", "pq256", "pq16"):
            for m in (125, 31):
                x = n[(n.desc == d) & (n["size"] == m)]
                row[f"N_{d}_{m}"] = x.rows.min() if len(x) else np.nan
        out.append(row)
    return pd.DataFrame(out)


def smr(x):
    """seed mean (range)"""
    x = np.asarray(x, float)
    if len(x) == 0 or np.all(np.isnan(x)):
        return "–"
    return f"{np.nanmean(x):.2f} ({np.nanmin(x):.2f}–{np.nanmax(x):.2f})" + ("" if len(x) == 3 else f" [{len(x)} seeds]")


def tie_run(F, N, open_price, ds, kind, r, ref="F_level", lab="N_compact"):
    """run cost (u) at which the seed-mean ratio F/N is 1 under an opening of `open_price` (None: today's)"""
    prev = None
    for run in np.arange(0, 2001, 10.0):
        PRICES["_t"] = dict(open=open_price, run=run)
        b = bests(F[(F.dataset == ds) & (F.kind == kind)], N[(N.dataset == ds) & (N.kind == kind)], "_t")
        b = b[b.recall == r]
        q = (b[ref] / b[lab]).mean()
        if prev is not None and (prev[1] - 1) * (q - 1) <= 0:
            return prev[0] + (run - prev[0]) * (prev[1] - 1) / (prev[1] - q)
        if prev is None and q < 1:
            return float("-inf")          # N loses even with a free run
        prev = (run, q)
    return float("inf")


QS = [("laion", "image"), ("laion", "text"), ("yahoo", "item"), ("glove", "item")]

if __name__ == "__main__":
    F, N = load()
    lines = ["# Tables (generated by bill.py)\n"]
    lines.append("## Constants [measured by the open-cost study, §1; LAION and glove at 2,000 rows, yahoo at 1,000; mean of recall 0.9 and 0.95]\n")
    lines.append("| query set | candidate row (u) | centre scored and ordered | key formed: int8 / 32 B code, 256 words / 16 words | opening (today) | spread (sensitivity) |")
    lines.append("|---|---|---|---|---|---|")
    for ds, kind in QS:
        c = consts(ds, kind, "today")
        lines.append(f"| {ds} {kind} | {c['row']:.2f} | {c['centre']:.1f} | {c['key']['int8']:.1f} / {c['key']['pq256']:.1f} / {c['key']['pq16']:.1f} | {c['open']:,.0f} | {OC['spread'][(ds, kind)]:,.0f} |")
    allb = {}
    for price in ("cheap", "today"):
        for spread in (False, True):
            b = bests(F, N, price, spread=spread)
            b.to_csv(f"{OUT}/bill_{price}{'_spread' if spread else ''}.csv", index=False)
            allb[(price, spread)] = b
    ro = rows_only(F, N); ro.to_csv(f"{OUT}/rows_only.csv", index=False)
    # rows by design
    lines.append("\n## Rows read at equal recall, by design (seed mean; the fewest over every setting: F with every centre scored, N with the best P including all parents open)\n")
    lines.append("| query set | recall | F 2,000 | F 1,000 | F 500 | F 250 | N 125 exact | N 125 int8 | N 125 32 B/256w | N 125 32 B/16w | N 31 exact | N 31 int8 | N 31 32 B/256w | N 31 32 B/16w |")
    lines.append("|---|---|" + "---|" * 12)
    for ds, kind in QS:
        for r in (0.9, 0.95, 0.99):
            x = ro[(ro.dataset == ds) & (ro.kind == kind) & (ro.recall == r)]
            if not len(x):
                continue
            cols = ["F2000", "F1000", "F500", "F250"] + [f"N_{d}_{m}" for m in (125, 31) for d in ("exact", "int8", "pq256", "pq16")]
            lines.append(f"| {ds} {kind} | {r} | " + " | ".join(f"{x[c].mean():,.0f}" + ("" if x[c].notna().sum() == 3 else f" [{x[c].notna().sum()}]") for c in cols) + " |")
    # main table
    lines.append("\n## N's best over F's best: F / N, seed mean (range over seeds); > 1 means N is cheaper\n")
    lines.append("| query set | recall | rows: best F / best compact N | rows: / exact N | cheap-open, F with level: compact N | exact N | cheap-open, F without level: compact N | today, F with level: compact N | exact N | today, F without level: compact N |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for ds, kind in QS:
        for r in (0.9, 0.95, 0.99):
            x = ro[(ro.dataset == ds) & (ro.kind == kind) & (ro.recall == r)]
            if not len(x):
                continue
            cells = [smr(x.F_best / x.N_compact), smr(x.F_best / x.N_exact)]
            for price in ("cheap", "today"):
                b = allb[(price, False)]; b = b[(b.dataset == ds) & (b.kind == kind) & (b.recall == r)]
                cells += [smr(b.F_level / b.N_compact), smr(b.F_level / b.N_exact), smr(b.F_none / b.N_compact)]
            lines.append(f"| {ds} {kind} | {r} | " + " | ".join(cells) + " |")
    lines.append("\n## The same with a spread priced per flat cell read and per parent opened (sensitivity)\n")
    lines.append("| query set | recall | cheap-open, F with level: compact N | today, F with level: compact N |")
    lines.append("|---|---|---|---|")
    for ds, kind in QS:
        for r in (0.9, 0.95, 0.99):
            cells = []
            for price in ("cheap", "today"):
                b = allb[(price, True)]; b = b[(b.dataset == ds) & (b.kind == kind) & (b.recall == r)]
                cells.append(smr(b.F_level / b.N_compact))
            lines.append(f"| {ds} {kind} | {r} | " + " | ".join(cells) + " |")
    # winning designs
    lines.append("\n## The designs chosen (seed 0 shown; bill in u, seed mean)\n")
    lines.append("| query set | recall | price | F best: size, level (groups opened), rows, cells, centres, bill | F without level: size, bill | N compact best: description, size, P, rows, cells read, parents read, keys, centres, bill | N exact: size, bill |")
    lines.append("|---|---|---|---|---|---|---|")
    for ds, kind in QS:
        for r in (0.9, 0.95, 0.99):
            for price in ("cheap", "today"):
                b = allb[(price, False)]; b = b[(b.dataset == ds) & (b.kind == kind) & (b.recall == r)]
                if not len(b):
                    continue
                s0 = b.sort_values("seed").iloc[0]
                lines.append(f"| {ds} {kind} | {r} | {price} | {int(s0.F_level_size)}, {s0.F_level_lvl} ({s0.F_level_G}), {s0.F_level_rows:,.0f}, {s0.F_level_cells:.1f}, {s0.F_level_centres:,.0f}, {b.F_level.mean():,.0f} |"
                             f" {int(s0.F_none_size)}, {b.F_none.mean():,.0f} | {s0.N_compact_desc}, {int(s0.N_compact_size)}, {int(s0.N_compact_P)}, {s0.N_compact_rows:,.0f}, {s0.N_compact_cells:.1f}, {s0.N_compact_parents:.1f}, {s0.N_compact_keys:,.0f}, {s0.N_compact_centres:,.0f}, {b.N_compact.mean():,.0f} |"
                             f" {int(s0.N_exact_size)}, {b.N_exact.mean():,.0f} |")
    # what the stored level does to F, per size, under the cheap-open list
    lines.append("\n## The stored level, per flat size (cheap-open list; per seed the cheapest setting with a level against the cheapest without): seed mean (range)\n")
    lines.append("| query set | recall | size | rows with level / without | centres scored without / with | groups at the top (K_top), groups opened (seed 0) | bill without / with |")
    lines.append("|---|---|---|---|---|---|---|")
    lv = []
    for ds, kind in QS:
        c = consts(ds, kind, "cheap")
        fk = F[(F.dataset == ds) & (F.kind == kind)]
        fk = fk.assign(bill=price_F(fk, c))
        for r in (0.9, 0.95, 0.99):
            for s in (250, 500, 1000, 2000):
                rr, cc, bb, desc0 = [], [], [], ""
                for seed in sorted(set(fk.seed)):
                    x = fk[(fk.recall == r) & (fk["size"] == s) & (fk.seed == seed)]
                    a, b_ = x[x.level == "none"], x[x.level != "none"]
                    if not len(a) or not len(b_):
                        continue
                    a = a.loc[a.bill.idxmin()]; b_ = b_.loc[b_.bill.idxmin()]
                    rr.append(b_.rows / a.rows); cc.append(a.centres / b_.centres); bb.append(a.bill / b_.bill)
                    lv.append(dict(dataset=ds, kind=kind, recall=r, size=s, seed=seed, rows_none=a.rows, rows_level=b_.rows,
                                   centres_none=a.centres, centres_level=b_.centres, K_top=b_.level, G=b_.G, bill_none=a.bill, bill_level=b_.bill))
                    if seed == 0:
                        desc0 = f"{b_.level}, {b_.G}"
                if rr:
                    lines.append(f"| {ds} {kind} | {r} | {s} | {smr(rr)} | {smr(cc)} | {desc0} | {smr(bb)} |")
    pd.DataFrame(lv).to_csv(f"{OUT}/level_effect.csv", index=False)
    # bar
    lines.append("\n## The bar: cheap-open, F with its stored level, recall 0.95, three-seed mean of F / N (compact)\n")
    b = allb[("cheap", False)]
    for ds, kind in (("laion", "image"), ("laion", "text")):
        x = b[(b.dataset == ds) & (b.kind == kind) & (b.recall == 0.95)]
        lines.append(f"- {ds} {kind}: {smr(x.F_level / x.N_compact)}")
    # tie
    lines.append("\n## Run cost (u) at which N (compact) ties F (with level), seed mean of the ratio\n")
    lines.append("| query set | recall | opening 600 u | opening today |")
    lines.append("|---|---|---|---|")
    if "--tie" in sys.argv:
        for ds, kind in QS:
            for r in (0.9, 0.95, 0.99):
                t = [tie_run(F, N, op, ds, kind, r) for op in (600.0, None)]
                lines.append(f"| {ds} {kind} | {r} | " + " | ".join("N loses at any run cost" if v == float("-inf") else ("no tie below 2,000" if v == float("inf") else f"{v:,.0f}") for v in t) + " |")
    open(f"{OUT}/tables.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
