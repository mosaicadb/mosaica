# Tables of the hardness gate from out/stops_*.csv and out/pred_*.csv -> out/tables.md, out/summary_stops.csv,
# out/timings.csv. Time is [model]: the harness cost model (gates/harness/timing.py), LAION only, as a ratio to the
# fixed count's predicted time at the same recall; a second bill charges clusters opened at 1,500 row reads and model
# evaluations at a stated cost.
import glob, os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
from timing import baselines, predict_us  # noqa: E402

# cost of one model evaluation [model, stated]: a 100-tree, 15-leaf GBM is ~400 node visits, taken as 1 us; a linear
# model on ~25 features 0.03 us. The "full" sequential features need a pass over the K unread clusters (expected
# unread count, least zeta) at each decision: charged 0.01 us a cluster (one normal tail each). In row reads (second
# bill): GBM 100 rows, linear 3 rows, full features K rows a decision.
EVAL_US = {"gbm": 1.0, "poisson-linear": 0.03, "ridge": 0.03}
EVAL_ROWS = {"gbm": 100.0, "poisson-linear": 3.0, "ridge": 3.0}
OPEN_ROWS = 1500.0
LEARNED = ("predict-then-read", "learned one-price", "sequential")

S = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{HERE}/out/stops_*.csv"))], ignore_index=True)
S["model"] = S["model"].fillna("")
S["kappa"] = np.where(S.stop == "static one-price", S["model"], "")
S.loc[S.stop == "static one-price", "model"] = "normal"
S["set"] = S["dataset"] + " " + S["kind"]
keycols = ["dataset", "kind", "pc", "seed", "variant", "train", "recall"]


def ref(stop, variant=None):
    r = S[S.stop == stop]
    if stop == "static one-price":
        r = r.drop(columns=["model"])
    cols = keycols if variant is None else [c for c in keycols if c != "variant"]
    r = r if variant is None else r[r.variant == variant]
    return r[cols + ["rows", "clusters"]].rename(columns={"rows": f"rows_{stop}", "clusters": f"cl_{stop}"})


S = S.merge(ref("fixed count"), on=keycols, how="left").merge(ref("static one-price"), on=keycols, how="left") \
     .merge(ref("LP oracle"), on=keycols, how="left")
# references from the exact variant (for mu-only rows)
ex = S[(S.variant == "exact") & (S.stop.isin(["fixed count", "static one-price"]))]
fx = ex[ex.stop == "fixed count"][["dataset", "kind", "pc", "seed", "train", "recall", "rows", "clusters"]] \
    .rename(columns={"rows": "rows_fixed_exact", "clusters": "cl_fixed_exact"})
sx = ex[ex.stop == "static one-price"][["dataset", "kind", "pc", "seed", "train", "recall", "rows"]] \
    .rename(columns={"rows": "rows_static_exact"})
S = S.merge(fx, on=["dataset", "kind", "pc", "seed", "train", "recall"], how="left") \
     .merge(sx, on=["dataset", "kind", "pc", "seed", "train", "recall"], how="left")
S["r_fixed"] = S["rows"] / S["rows_fixed count"]
S["r_static"] = S["rows"] / S["rows_static one-price"]
S["c_fixed"] = S["clusters"] / S["cl_fixed count"]
S["r_fixed_exact"] = S["rows"] / S["rows_fixed_exact"]
S["r_static_exact"] = S["rows"] / S["rows_static_exact"]
S["gap_closed"] = np.log(S["rows_fixed count"] / S["rows"]) / np.log(S["rows_fixed count"] / S["rows_LP oracle"])
S["carried_r_static"] = S["carried_rows"] / S["rows_static one-price"]
S["recall_err"] = S["carried_recall"] - S["recall"]

# ---- time [model], LAION only
B = baselines()
evrows = S["evals"].fillna(0.0)
ev_us = np.array([EVAL_US.get(m, 0.0) for m in S["model"]]) * evrows
full = S["stop"].str.contains(r"\(full\)")
ev_us = ev_us + np.where(full, 0.01 * S["K"] * S["clusters"], 0.0)
S["ev_rows"] = np.array([EVAL_ROWS.get(m, 0.0) for m in S["model"]]) * evrows + np.where(full, S["K"] * S["clusters"], 0.0)


def tmodel(rows, cl, K, kind, r, extra_us=0.0):
    b = B.get(f"laion:{kind}:pc2000:{r:g}")
    if b is None or np.isnan(rows) or np.isnan(cl):
        return np.nan
    c = {"centres": K, "clusters": cl, "rows": rows, "vectors": rows * b["vectors"] / b["rows"], "groups": b["groups"]}
    return predict_us(c, "laion", kind) + extra_us


tm, tm_ev = [], []
for i, row in S.iterrows():
    if row.dataset != "laion" or row.recall not in (0.9, 0.95, 0.99):
        tm.append(np.nan); tm_ev.append(np.nan); continue
    t0 = tmodel(row["rows_fixed count"], row["cl_fixed count"], row.K, row.kind, row.recall)
    tm.append(tmodel(row.rows, row.clusters, row.K, row.kind, row.recall) / t0)
    tm_ev.append(tmodel(row.rows, row.clusters, row.K, row.kind, row.recall, ev_us[i]) / t0)
S["t_fixed"] = tm
S["t_fixed_evals"] = tm_ev
bill = S["rows"] + OPEN_ROWS * S["clusters"] + S["ev_rows"]
bill_fx = S["rows_fixed count"] + OPEN_ROWS * S["cl_fixed count"]
S["bill2_fixed"] = bill / bill_fx
S.to_csv(f"{HERE}/out/summary_stops.csv", index=False)

# ---- aggregate over seeds
def agg(df, cols):
    g = df.groupby(cols)
    out = g.agg(n=("seed", "nunique"), rows=("rows", "mean"), r_fixed=("r_fixed", "mean"),
                r_fixed_lo=("r_fixed", "min"), r_fixed_hi=("r_fixed", "max"),
                r_static=("r_static", "mean"), r_static_lo=("r_static", "min"), r_static_hi=("r_static", "max"),
                c_fixed=("c_fixed", "mean"), clusters=("clusters", "mean"), gap=("gap_closed", "mean"),
                carried_r_static=("carried_r_static", "mean"), rec_err_max=("recall_err", lambda x: x.abs().max()),
                below_half=("below_half", "mean"), t_fixed=("t_fixed", "mean"), t_fixed_evals=("t_fixed_evals", "mean"),
                bill2=("bill2_fixed", "mean"), r_fixed_exact=("r_fixed_exact", "mean"),
                r_static_exact=("r_static_exact", "mean"))
    return out.reset_index()


A = agg(S, ["set", "pc", "variant", "train", "stop", "model", "recall"])
A.to_csv(f"{HERE}/out/summary_agg.csv", index=False)

P = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{HERE}/out/pred_*.csv"))], ignore_index=True)
P["set"] = P["dataset"] + " " + P["kind"]
PA = P.groupby(["set", "pc", "variant", "train", "target", "features", "model"]).agg(
    n=("seed", "nunique"), r2=("r2", "mean"), r2_lo=("r2", "min"), r2_hi=("r2", "max"), rho=("spearman", "mean"),
    top=("top", "first")).reset_index()
PA.to_csv(f"{HERE}/out/pred_agg.csv", index=False)

f2 = lambda x: "–" if pd.isna(x) else f"{x:.2f}"
L = []
SETS = ["yahoo item", "laion image", "laion text", "glove item"]
L.append("# Hardness gate: tables (generated by tables.py)\n")
L.append("## T1. Predictability: out-of-sample R² (rank correlation), models fitted on training queries, scored on the "
         "1,000 test queries; seed mean (R² range)\n")
for tgt in ["all10", "lp0.9", "lp0.95", "lp0.99"]:
    L.append(f"\n**target {tgt}** (log of clusters; all10 = clusters to hold all ten, lpR = the LP oracle's allocation at mean recall R)\n")
    L.append("| set | variant | train | pre ridge | pre GBM | +after 1 GBM | +after 2 GBM | +after 4 GBM | best single feature ρ | top GBM features (pre, seed 0) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for (st, pc, va, trn), g in PA[PA.target == tgt].groupby(["set", "pc", "variant", "train"]):
        def cell(fs, m):
            x = g[(g.features == fs) & (g.model == m)]
            return "–" if x.empty else f"{x.r2.iloc[0]:.2f} ({x.rho.iloc[0]:.2f}; {x.r2_lo.iloc[0]:.2f}–{x.r2_hi.iloc[0]:.2f})"
        sgl = g[g.features == "pre:single"]
        top = g[(g.features == "pre") & (g.model == "gbm")]
        L.append(f"| {st} pc{pc} | {va} | {trn} | {cell('pre', 'ridge')} | {cell('pre', 'gbm')} | {cell('pre+after1', 'gbm')} | "
                 f"{cell('pre+after2', 'gbm')} | {cell('pre+after4', 'gbm')} | "
                 f"{sgl.top.iloc[0] if len(sgl) else '–'} | {top.top.iloc[0] if len(top) else '–'} |")
L.append("\n**per-cluster gain** (true neighbours in a cluster; pairs within the first 50 of the order)\n")
L.append("| set | variant | train | target | model | R² | ρ | top features (seed 0) |")
L.append("|---|---|---|---|---|---|---|---|")
for _, r in PA[PA.target.str.startswith(("gain", "remaining"))].iterrows():
    L.append(f"| {r.set} pc{r.pc} | {r.variant} | {r.train} | {r.target} | {r.model} | {r.r2:.2f} ({r.r2_lo:.2f}–{r.r2_hi:.2f}) | {r.rho:.2f} | {r.top} |")

L.append("\n## T2. Stops at equal mean recall (test queries, dial interpolated), seed mean [min–max]\n")
L.append("Columns: rows over the fixed count; rows over the static one-price cut; clusters over the fixed count's; "
         "share of the oracle gap closed; dial carried from training: rows over the static cut's (interpolated) rows and the largest "
         "|delivered − target| recall over seeds; share of test queries below recall 0.5; time over the fixed count's [model, LAION] "
         "without / with model evaluations; second bill (rows + 1,500 a cluster + evaluations) over the fixed count's.\n")
for (st, pc, va, trn), g0 in A.groupby(["set", "pc", "variant", "train"]):
    L.append(f"\n### {st}, pc{pc}, {va}, train {trn}\n")
    L.append("| stop | model | recall | rows | /fixed | /static | clusters /fixed | gap closed | carried /static | carried |Δrecall| | below 0.5 | time [model] | time+evals | bill 2 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for _, r in g0.sort_values(["recall", "stop", "model"]).iterrows():
        if r.recall == 1.0:
            continue
        L.append(f"| {r.stop} | {r.model} | {r.recall} | {r.rows / 1e3:.1f}k | {f2(r.r_fixed)} [{f2(r.r_fixed_lo)}–{f2(r.r_fixed_hi)}] | "
                 f"{f2(r.r_static)} [{f2(r.r_static_lo)}–{f2(r.r_static_hi)}] | {f2(r.c_fixed)} | {f2(r.gap)} | "
                 f"{f2(r.carried_r_static)} | {('–' if pd.isna(r.rec_err_max) else f'{r.rec_err_max:.3f}')} | "
                 f"{f2(r.below_half)} | {f2(r.t_fixed)} | {f2(r.t_fixed_evals)} | {f2(r.bill2)} |")
# ---- T0: the compact table, best model per stop family, exact sigma, own training
FAM = ["fixed count", "static one-price", "built_psi", "normal M^ (expected unread)", "patience",
       "one-feature (zeta of next)", "predict-then-read (all10)", "predict-then-read (lpR)",
       "learned one-price (pairs, pre-read)", "sequential marginal gain (cheap)", "sequential marginal gain (full)",
       "sequential learned remaining (cheap)", "sequential learned remaining (full)", "LP oracle", "each query >= r"]
A["fam"] = A["stop"].str.replace(r"predict-then-read \(lp0\.9+5?\)", "predict-then-read (lpR)", regex=True)
T0 = []
for (st, pc, va, trn, fam, r), g in A[A.recall < 1].groupby(["set", "pc", "variant", "train", "fam", "recall"]):
    b = g.sort_values("rows").iloc[0]
    T0.append(b)
T0 = pd.DataFrame(T0)
T0.to_csv(f"{HERE}/out/best_per_family.csv", index=False)
def t0_block(va, trn, pc=2000):
    out = []
    for st in SETS:
        g = T0[(T0.set == st) & (T0.variant == va) & (T0.train == trn) & (T0.pc == pc)]
        if g.empty:
            continue
        out.append(f"\n**{st}** (pc{pc}, {va}, train {trn}; rows over fixed / over static [seed range] / clusters over fixed / gap closed / carried |Δrecall| / below 0.5 / time [model] / time+evals / bill 2)\n")
        out.append("| stop (best model) | 0.9 | 0.95 | 0.99 |")
        out.append("|---|---|---|---|")
        for fam in FAM:
            cells = []
            for r in RECALLS_:
                x = g[(g.fam == fam) & (g.recall == r)]
                if x.empty:
                    cells.append("–"); continue
                x = x.iloc[0]
                cells.append(f"{f2(x.r_fixed)} / {f2(x.r_static)} [{f2(x.r_static_lo)}–{f2(x.r_static_hi)}] / {f2(x.c_fixed)} / "
                             f"{f2(x.gap)} / {('–' if pd.isna(x.rec_err_max) else f'{x.rec_err_max:.3f}')} / {f2(x.below_half)} / "
                             f"{f2(x.t_fixed)} / {f2(x.t_fixed_evals)} / {f2(x.bill2)}")
            mods = ",".join(sorted(set(str(m) for m in g[g.fam == fam].model if str(m) not in ("", "nan"))))
            out.append(f"| {fam}{(' (' + mods + ')') if mods else ''} | " + " | ".join(cells) + " |")
    return out
RECALLS_ = [0.9, 0.95, 0.99]
L0 = ["\n## T0. Best model per stop family (seed means; 'best' = fewest mean rows at that recall)\n"]
for va, trn, pc in [("exact", "own", 2000), ("muonly", "own", 2000), ("exact", "corpus", 2000), ("exact", "cv5", 2000), ("exact", "own", 1000)]:
    L0 += t0_block(va, trn, pc)
L = L[:1] + L0 + L[1:]
open(f"{HERE}/out/tables.md", "w").write("\n".join(L) + "\n")
print("written", len(S), "stop rows,", len(P), "prediction rows")
