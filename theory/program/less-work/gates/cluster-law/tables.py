# Tables for RESULTS.md from out/*.csv: seed means (and seed ranges where a comparison is concluded from).
#   python3 tables.py  -> out/tables.md, out/counts.csv (timing input)
import glob, os
import numpy as np
import pandas as pd
from common import HERE

O = f"{HERE}/out"
md = []


def load(pat):
    fs = sorted(f for f in glob.glob(f"{O}/{pat}") if not f.endswith("_all.csv"))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()


def qset(d):
    return d["dataset"] + " " + d["set"].str.replace("test_", "").str.replace("train_", "train ")


def fmt(x, nd=2):
    if isinstance(x, str):
        return x
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if abs(x) >= 1000:
        return f"{x / 1000:.1f}k"
    return f"{x:.{nd}f}"


def table(df, cols, title):
    md.append(f"\n### {title}\n")
    md.append("| " + " | ".join(cols) + " |")
    md.append("|" + "---|" * len(cols))
    for _, r in df.iterrows():
        md.append("| " + " | ".join(fmt(r[c]) if not isinstance(r[c], str) else r[c] for c in cols) + " |")


# ---------------------------------------------------------------- M1, M2: tails
sh = load("shape_*.csv")
if len(sh):
    sh = sh[(sh.pc == 2000) & sh.set.str.startswith("test")]
    sh["queries"] = qset(sh)
    g = sh.groupby(["queries", "variant", "ranks"]).agg(
        **{f"P{t}/normal": (f"P{t}_over_normal", "mean") for t in (2, 3, 4, 5, 6)},
        decay_3_6=("decay_3_6", "mean"), decay_min=("decay_3_6", "min"), decay_max=("decay_3_6", "max"),
        decay_3_4=("decay_3_4", "mean"), decay_5_6=("decay_5_6", "mean"), seeds=("seed", "nunique")).reset_index()
    t1 = g[g.variant == "gauss"][g.ranks.isin(["1-10", "11-100", "101+", "all"])]
    table(t1, ["queries", "ranks", "P2/normal", "P3/normal", "P4/normal", "P5/normal", "P6/normal", "decay_3_4",
               "decay_3_6", "decay_5_6", "seeds"], "T1. The pooled law of z = (s − μ_c)/σ_c (2,000 rows a cluster, seed means)")
    t2 = g[g.ranks.isin(["1-100"])]
    table(t2, ["queries", "variant", "P3/normal", "P4/normal", "P5/normal", "P6/normal", "decay_3_6", "decay_min",
               "decay_max"], "T2. Re-standardised by a per-row scale: tails and decay, clusters ranked 1–100")
cl = load("clusters_*.csv")
if len(cl):
    cl = cl[(cl.pc == 2000) & cl.set.str.startswith("test")]
    cl["queries"] = qset(cl)
    for t in (3, 4, 5):
        cl[f"sd_between_P{t}"] = np.sqrt(np.maximum(cl[f"var_lnratio_P{t}"] - cl[f"poisson_var_P{t}"], 0))
    g = cl.groupby(["queries", "variant"]).mean(numeric_only=True).reset_index()
    table(g, ["queries", "variant", "sd_between_P3", "sd_between_P4", "sd_between_P5", "scalefit_expl_P4",
              "scalefit_expl_P5", "between_cluster_share_z3", "between_cluster_share_z4"],
          "T3. How the tail varies between clusters (pairs with the cluster in the query's 100 best)")
wh = load("where_*.csv")
if len(wh):
    wh = wh[(wh.pc == 2000) & wh.set.str.startswith("test")]
    wh["queries"] = qset(wh)
    st = wh[wh.scale == "stats"].groupby("queries").mean(numeric_only=True).reset_index()
    w = wh[wh.scale != "stats"].groupby(["queries", "scale", "ranks"]).mean(numeric_only=True).reset_index()
    w = w[w.ranks.isin(["first", "2-3", "4-10", "11+", "not first"])]
    w["ranks"] = pd.Categorical(w["ranks"], ["first", "2-3", "4-10", "11+", "not first"])
    w = w.sort_values(["queries", "scale", "ranks"])
    table(w, ["queries", "scale", "ranks", "share_of_answers", "outer_quartile", "top_fifth", "median_quantile",
              "inner_quartile"], "T4. Where true neighbours sit in their cluster's scale order (seed means)")
    table(st, ["queries", "logsd_qmetric_median", "logsd_key_median", "logsd_p16_median", "sdratio_outer_inner_median"],
          "T5. Spread of ln(scale) within a cluster (median over clusters) and 03's sd ratio")

# ---------------------------------------------------------------- M3a: orders
od = load("orders_*.csv")
if len(od):
    od = od[od.pc == 2000]
    od["queries"] = od["dataset"] + " " + od["kind"]
    base = od[(od.order == "normal") & (od.chosen_on == "train")][["queries", "seed", "recall", "rows"]].rename(
        columns={"rows": "base"})
    x = od.merge(base, on=["queries", "seed", "recall"])
    x["ratio"] = x["rows"] / x["base"]
    g = x.groupby(["queries", "order", "chosen_on", "recall"]).agg(rows=("rows", "mean"), ratio=("ratio", "mean"),
                                                                   rmin=("ratio", "min"), rmax=("ratio", "max"),
                                                                   seeds=("seed", "nunique")).reset_index()
    g = g[g.chosen_on == "train"]
    p = g.pivot_table(index=["queries", "order"], columns="recall", values="ratio").reset_index()
    p.columns = [str(c) for c in p.columns]
    table(p, ["queries", "order", "0.9", "0.95", "0.99"],
          "T6. The order: rows over the normal-law order's rows at a fixed cluster count (parameters chosen on training queries, seed means)")
    od.to_csv(f"{O}/orders_all.csv", index=False)

# ---------------------------------------------------------------- M3b: stops
sd = load("stops_*.csv")
if len(sd):
    sd = sd[sd.pc == 2000]
    sd["queries"] = sd["dataset"] + " " + sd["kind"]
    sd["name"] = np.where(sd["law"].fillna("") == "", sd["stop"], "expected unread: " + sd["law"].fillna(""))
    fx = sd[sd["stop"] == "fixed count"][["queries", "seed", "recall", "rows"]].rename(columns={"rows": "fixed"})
    y = sd.merge(fx, on=["queries", "seed", "recall"])
    y["ratio"] = y["rows"] / y["fixed"]
    g = y.groupby(["queries", "name", "recall"]).agg(rows=("rows", "mean"), ratio=("ratio", "mean"),
                                                    rmin=("ratio", "min"), rmax=("ratio", "max"),
                                                    seeds=("seed", "nunique")).reset_index()
    g["cell"] = [f"{fmt(a)} ({b:.2f}; {c:.2f}–{d:.2f})" for a, b, c, d in zip(g.rows, g.ratio, g.rmin, g.rmax)]
    p = g.pivot_table(index=["queries", "name"], columns="recall", values="cell", aggfunc="first").reset_index()
    p.columns = [str(c) for c in p.columns]
    table(p, ["queries", "name", "0.9", "0.95", "0.99"],
          "T7. The stop: mean rows at equal mean recall (over the fixed count's; seed range)")
    e = sd[sd["stop"] == "expected unread"].groupby(["queries", "law", "recall"]).agg(
        delivered=("delivered_recall", "mean"), dl_rows=("delivered_rows", "mean"),
        below=("share_queries_below_r", "mean")).reset_index()
    table(e, ["queries", "law", "recall", "delivered", "dl_rows", "below"],
          "T8. The stop with theta chosen on training queries: delivered mean recall and rows on test; share of test queries below r at the theta that gives mean recall r")
ca = load("calib_*.csv")
if len(ca):
    ca = ca[ca.pc == 2000]
    ca["queries"] = ca["dataset"] + " " + ca["kind"]
    g = ca.groupby(["queries", "law", "decile"]).mean(numeric_only=True).reset_index()
    g = g[g.decile.isin([1, 3, 5, 7, 9, 10])]
    table(g, ["queries", "law", "decile", "pred", "real_rows_above", "real_unread_nb", "dispersion", "p_zero",
              "poisson_p_zero"], "T9. Calibration and dependence by decile of the prediction (pairs of query and step with 0.01 ≤ M̂ ≤ 10)")

# ---------------------------------------------------------------- M3c: partial reads
pa = load("partial_*.csv")
if len(pa):
    pa = pa[pa.pc == 2000]
    pa["queries"] = pa["dataset"] + " " + pa["kind"]
    # each partial reader against the whole-cluster reader of the same kind of rule
    def basename(m):
        if m.startswith("law_inorder"):
            return "whole_inorder[normal]"
        if m.startswith("law_global"):
            return "whole_global[normal]"
        return "whole"
    pa = pa[~pa.method.str.startswith("replayB")]
    pa["basemethod"] = pa.method.map(basename)
    base = pa[pa.chosen_on == "train"][["queries", "seed", "recall", "method", "rows"]].rename(
        columns={"rows": "base", "method": "basemethod"})
    x = pa.merge(base, on=["queries", "seed", "recall", "basemethod"])
    x["gain"] = x["base"] / x["rows"]
    g = x.groupby(["queries", "method", "chosen_on", "recall"]).agg(
        rows=("rows", "mean"), gain=("gain", "mean"), gmin=("gain", "min"), gmax=("gain", "max"),
        clusters=("clusters", "mean"), seeds=("seed", "nunique")).reset_index()
    table(g[g.chosen_on == "train"].sort_values(["queries", "recall", "method"]),
          ["queries", "method", "recall", "rows", "gain", "gmin", "gmax", "clusters", "seeds"],
          "T10. Partial reads: rows, and whole-cluster rows over the reader's (gain; min and max over seeds), parameters chosen on training queries")
    pa.to_csv(f"{O}/partial_all.csv", index=False)

# ---------------------------------------------------------------- timing input: mean counts per query
rows_ = []
if len(od):
    for _, r in od[od.chosen_on == "train"].iterrows():
        rows_.append(dict(dataset=r.dataset, kind=r.kind, pc=r.pc, seed=r.seed, reader="whole clusters",
                          rule=("one price: " if r.order.startswith("oneprice") else "fixed count, order: ") + r.order.replace("oneprice:", ""),
                          recall=r.recall, centres_scored=r.centres, clusters_read=r.clusters, rows_read=r.rows))
if len(sd):
    for _, r in sd.iterrows():
        rows_.append(dict(dataset=r.dataset, kind=r.kind, pc=r.pc, seed=r.seed, reader="whole clusters",
                          rule=r["name"], recall=r.recall, centres_scored=r.centres, clusters_read=r.clusters,
                          rows_read=r.rows))
if len(pa):
    for _, r in pa[pa.chosen_on.isin(["train"])].iterrows():
        rows_.append(dict(dataset=r.dataset, kind=r.kind, pc=r.pc, seed=r.seed, reader="partial: " + r.method,
                          rule=str(r.config), recall=r.recall, centres_scored=r.centres, clusters_read=r.clusters,
                          rows_read=r.rows))
if rows_:
    pd.DataFrame(rows_).to_csv(f"{O}/counts.csv", index=False)

open(f"{O}/tables.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))
