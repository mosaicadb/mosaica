# Tables of the item-4 replay (out/replay_*.csv, out/tau_*.csv) -> out/tables.md
import glob, os
import numpy as np
import pandas as pd
from common4 import HERE

O = f"{HERE}/out"
R = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(f"{O}/replay_*.csv"))], ignore_index=True)
R["queries"] = R["dataset"] + " " + R["kind"]
lines = []


def md(df, title):
    lines.append(f"### {title}\n")
    lines.append("| " + " | ".join(map(str, df.columns)) + " |")
    lines.append("|" + "---|" * len(df.columns))
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in r.values) + " |")
    lines.append("")


GATE = {("yahoo", "item"): (0.77, 0.73, 0.63), ("laion", "image"): (0.75, 0.69, 0.59),
        ("laion", "text"): (0.83, 0.81, 0.81), ("glove", "item"): (0.71, 0.64, 0.59)}

BAR = []
for iname, X in R[R.arm != "diag"].groupby("index"):
    X = X.copy(); X["recall"] = X["recall"].astype(float)

    def g(arm, reader, col="rows"):
        s = X[(X.arm == arm) & (X.reader == reader)].set_index(["queries", "recall"])[col]
        return s.astype(float)

    fe, fl = g("exact", "fixed"), g("lib", "fixed")
    oe, ol = g("exact", "oneprice"), g("lib", "oneprice")
    fne = g("exact", "fixed_normal")
    T = pd.DataFrame({
        "fixed rows (exact / lib)": [f"{a:,.0f} / {b:,.0f}" for a, b in zip(fe, fl)],
        "cut/fixed exact": oe / fe, "cut/fixed lib": ol / fl,
        "lib cut / exact fixed": ol / fe,
        "mu-only lib / fixed lib": g("lib", "muonly") / fl,
        "cut exact / gate baseline (normal order)": oe / fne,
        "saving ratio (own baselines)": (1 - ol / fl) / (1 - oe / fe),
        "saving ratio (exact fixed baseline)": (1 - ol / fe) / (1 - oe / fe),
    }, index=fe.index).reset_index()
    T["gate (published)"] = [GATE.get(tuple(q.split(" ")), (np.nan,) * 3)[[0.9, 0.95, 0.99].index(r)]
                             for q, r in zip(T.queries, T.recall)]
    md(T, f"{iname}: rows at equal mean recall on test (kappa and psi chosen on training queries)")
    B = T[["queries", "recall", "cut/fixed exact", "cut/fixed lib", "lib cut / exact fixed",
           "saving ratio (own baselines)", "saving ratio (exact fixed baseline)"]].copy()
    B.insert(0, "index", iname)
    BAR.append(B)
    # mixes
    M = pd.DataFrame({arm: g(arm, "oneprice") / g(arm, "fixed") for arm in ("exact", "libmu_exsd", "exmu_libsd", "lib")},
                     index=fe.index).reset_index()
    md(M, f"{iname}: one-price cut over the same arm's fixed count, by where mu and sigma come from")
    Tm = pd.DataFrame({f"top{M} / full": g("lib", f"oneprice_top{M}") / ol for M in (32, 64)
                       if len(X[X.reader == f"oneprice_top{M}"])}, index=fe.index).reset_index()
    md(Tm, f"{iname}: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's")
    # carried gamma
    C = X[(X.reader.isin(["oneprice_carried"])) & X.arm.isin(["exact", "lib"])][
        ["queries", "arm", "recall", "param", "delivered", "rows", "clusters"]].copy()
    C["rows over own fixed at target"] = [r / (fe if a == "exact" else fl).loc[(q, rc)]
                                          for r, a, q, rc in zip(C.rows, C.arm, C.queries, C.recall)]
    md(C.sort_values(["queries", "arm", "recall"]), f"{iname}: gamma (and kappa) chosen on training queries, carried to test")

B = pd.concat(BAR)
md(B[B.recall == 0.95].sort_values(["queries", "index"]), "The bar at 0.95: library-sigma saving over exact-sigma saving")
D = R[R.arm == "diag"][["index", "queries", "reader", "param", "rows", "clusters"]].rename(
    columns={"param": "p10", "rows": "median", "clusters": "p90"})
md(D, "Library statistics against exact ones (test queries; top30: each query's 30 clusters of largest exact mu + 3 sigma)")

for p in sorted(glob.glob(f"{O}/tau_*.csv")):
    t = pd.read_csv(p)
    a = t.groupby(["index", "rule", "start_a", "maxit"]).agg(
        max_abs_err=("max_abs_err", "max"), within_1e4=("share_within_1e4", "min"), cut_flips=("cut_flip_share", "max"),
        iters=("iters_mean", "mean"), tail_evals=("tail_evals_mean", "mean"), tail_evals_max=("tail_evals_max", "max"),
        full_evals=("tail_evals_full", "max"), us_numpy=("us_cheap_numpy", "mean"),
        us_full_numpy=("us_full_numpy", "mean")).reset_index()
    md(a, f"tau-hat: cheap solves against the full bisection, {os.path.basename(p)} (worst over query sets and kappa; "
          "evals and times means)")

open(f"{O}/tables.md", "w").write("\n".join(lines))
print("\n".join(lines))
