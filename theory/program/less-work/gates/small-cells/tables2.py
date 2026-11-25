# Tables for measurements 3 to 6 and the theorist's tests S1 to S5 (IDEALISED READER, not the library's).
#   python3 tables2.py -> out/tables_m3.md ... and copies of the small CSVs in out/
import glob, os
import numpy as np, pandas as pd
from common import WORK, HERE

OUT = f"{HERE}/out"


def load(pat):
    fs = sorted(glob.glob(f"{WORK}/*/{pat}"))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else None


def save(df, name):
    if df is not None:
        df.to_csv(f"{OUT}/{name}.csv", index=False)


m1 = pd.read_csv(f"{OUT}/m1_all.csv")
L = []
m3 = load("m3_*_s*.csv"); save(m3, "m3_all")
if m3 is not None:
    L.append("## T3. Composed centres against exact centres at the same cell count (μ order, no spread; seed means)\n")
    L.append("rows ratio = composed rows / exact nested-μ rows (in brackets: / exact flat-μ rows); scored ratio = codewords and parents scored / flat K. Bar: rows ratio ≤ 1.25 and scored ratio ≤ 0.1 at some size ≤ 250.\n")
    L.append("| dataset, queries | rows/cell | recall | system | cells | composed rows | exact mean, same cells | rows ratio (flat) | scored (ratio) | B/row | bar |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    m3m = m3.groupby(["dataset", "kind", "size", "system", "cfg", "order", "recall"]).agg(
        rows=("rows_read", "mean"), cells=("cells", "mean"), scored=("scored", "mean"), B=("bytes_row", "mean"),
        seeds=("seed", "nunique")).reset_index()
    ref = m1[(m1.order == "mu")].groupby(["dataset", "kind", "arrangement", "size", "recall"]).agg(
        rows=("rows_read", "mean"), K=("K", "mean")).reset_index()
    for (d, k, size, r), g in m3m.groupby(["dataset", "kind", "size", "recall"]):
        if r == 0.99:
            continue
        nest = ref[(ref.dataset == d) & (ref.kind == k) & (ref.arrangement == "nest_all") & (ref["size"] == size) & (ref.recall == r)]
        flat = ref[(ref.dataset == d) & (ref.kind == k) & (ref.arrangement == "flat") & (ref["size"] == size) & (ref.recall == r)]
        rn = nest.rows.iloc[0] if len(nest) else np.nan
        rf = flat.rows.iloc[0] if len(flat) else np.nan
        Kf = flat.K.iloc[0] if len(flat) else np.nan
        for (sysn, cfg), h in g.groupby(["system", "cfg"]):
            c = h[h.order == "composed"].iloc[0]; e = h[h.order == "exact_mean_same_cells"].iloc[0]
            rr = c.rows / rn; sr = c.scored / Kf
            ok = "pass" if (rr <= 1.25 and sr <= 0.1 and size <= 250) else "fail"
            L.append(f"| {d} {k} | {size} | {r} | {sysn} {cfg} | {c.cells:,.0f} | {c.rows:,.0f} | {e.rows:,.0f} | "
                     f"{rr:.2f} ({c.rows / rf:.2f}) | {c.scored:,.0f} ({sr:.3f}) | {c.B:.2f} | {ok} ({int(c.seeds)} seed{'s' if c.seeds > 1 else ''}) |")
        L.append(f"| {d} {k} | {size} | {r} | *exact nested μ / flat μ* | | {rn:,.0f} / {rf:,.0f} | | | {Kf:,.0f} flat | | |")
s1 = load("s1_*_s*.csv"); save(s1, "s1_all")
if s1 is not None:
    L.append("\n## S1. Variance ledger (shares of V_tot, per query then averaged; seed means)\n")
    L.append("| dataset, kinds | b | system | ϑ_c | ϑ_ex(free) | ϑ_ex(sys) | ϑ_key(sys) | ϑ_het | λ = (ϑ_key−ϑ_c)/(ϑ_free−ϑ_c) | membership ratio | key ratio ϑ_key/ϑ_ex | slope |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    g = s1.groupby(["dataset", "kinds", "size", "system", "cfg"]).mean(numeric_only=True).reset_index()
    for _, x in g.iterrows():
        L.append(f"| {x.dataset} {x.kinds} | {x['size']} | {x.system} {x.cfg} | {x.theta_c:.3f} | {x.theta_ex_free:.3f} | "
                 f"{x.theta_ex_sys:.3f} | {x.theta_key_sys:.3f} | {x.theta_het:.3f} | {x.lam:.2f} | {x.membership:.2f} | "
                 f"{x.key_ratio:.2f} | {x.slope:.2f} |")
s2 = load("s2_*_s*.csv"); save(s2, "s2_all")
if s2 is not None:
    L.append("\n## S2. Composed keys with a spread: rows to recall (best ψ; seed means)\n")
    L.append("| dataset, queries | b | recall | system | κ composed, σ: 0 / (ii) / (iii) exact / (iii) rank 16 / (iv) | κ exact, σ (iv) | parents μ+ψσ | free cells μ+ψσ | (a) iii16 / parents | (b) iii16 / free | (c) iii16 / iv |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    g = s2.groupby(["dataset", "kind", "size", "recall", "system", "cfg", "key", "spread"]).rows_read.mean().reset_index()
    mp = m1[(m1.order == "mupsi")].groupby(["dataset", "kind", "arrangement", "size", "recall"]).rows_read.mean()
    for (d, k, b, r, sysn, cfg), h in g.groupby(["dataset", "kind", "size", "recall", "system", "cfg"]):
        v = {(x.key, x.spread): x.rows_read for _, x in h.iterrows()}
        par = mp.get((d, k, "flat", 2000, r), np.nan); free = mp.get((d, k, "nest_all", b, r), np.nan)
        c16 = v.get(("composed", "iii_group_code_rank16"), np.nan); civ = v.get(("composed", "iv_cell_exact"), np.nan)
        L.append(f"| {d} {k} | {b} | {r} | {sysn} {cfg} | " + " / ".join(f"{v.get(('composed', s), np.nan):,.0f}" for s in
                 ("0", "ii_parent_scaled", "iii_group_code_exact", "iii_group_code_rank16", "iv_cell_exact")) +
                 f" | {v.get(('exact_mean', 'iv_cell_exact'), np.nan):,.0f} | {par:,.0f} | {free:,.0f} | {c16 / par:.2f} | {c16 / free:.2f} | {c16 / civ:.2f} |")
s5 = load("s5_*_s*.csv"); save(s5, "s5_all")
if s5 is not None:
    L.append("\n## S5. Lazy two-stage reader with composed keys (κ + ψσ rank 16): the setting with fewest cell keys whose rows are within 10% of forming every key (seed means)\n")
    L.append("| dataset, queries | b | recall | system | ψ_p | rows (all keys) | parents opened (flat order reads) | groups touched | cell keys formed | cells read | (a) keys ≤ 0.25 rows | (b) opened ≤ 2× | (c) groups·F ≤ K₁ |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    g = s5.groupby(["dataset", "kind", "size", "recall", "system", "cfg", "psi_parent"]).mean(numeric_only=True).reset_index()
    for (d, k, b, r, sysn, cfg), h in g.groupby(["dataset", "kind", "size", "recall", "system", "cfg"]):
        ok = h[h.rows_read <= 1.1 * h.rows_all_keys]
        if ok.empty:
            continue
        x = ok.sort_values("cell_keys_formed").iloc[0]
        K1 = x.parents_scored
        L.append(f"| {d} {k} | {b} | {r} | {sysn} {cfg} | {x.psi_parent:g} | {x.rows_read:,.0f} ({x.rows_all_keys:,.0f}) | "
                 f"{x.parents_opened:.1f} ({x.parents_flat_order_reads:.1f}) | {x.groups_touched:.1f} | {x.cell_keys_formed:,.0f} | "
                 f"{x.cells_read:.1f} | {'yes' if x.cell_keys_formed <= 0.25 * x.rows_read else 'no'} | "
                 f"{'yes' if x.parents_opened <= 2 * x.parents_flat_order_reads else 'no'} | {'yes' if x.groups_touched * x.F <= K1 else 'no'} |")
m4 = load("m4_s*.csv"); save(m4, "m4_all")
if m4 is not None:
    L.append("\n## T4. Sub-centre precision: rows to recall with all sub-centres scored, offset product-quantised at b bits (μ order; seed means)\n")
    L.append("| dataset, queries | rows/cell | recall | b = 0 | 8 | 16 | 32 | 64 | 128 | 256 | exact | rel. error at 64 / 256 bits |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    m4["bits"] = m4["bits"].map(lambda b: "inf" if str(b) == "inf" or float(b) == float("inf") else str(int(float(b))))
    g = m4.groupby(["dataset", "kind", "size", "recall", "bits"]).agg(rows=("rows_mu", "mean"), err=("rel_err", "mean")).reset_index()
    for (d, k, b, r), h in g.groupby(["dataset", "kind", "size", "recall"]):
        v = {str(x.bits): x for _, x in h.iterrows()}
        f = lambda key: f"{v[key].rows:,.0f}" if key in v else "–"
        L.append(f"| {d} {k} | {b} | {r} | " + " | ".join(f(x) for x in ("0", "8", "16", "32", "64", "128", "256", "inf")) +
                 f" | {v['64'].err if '64' in v else np.nan:.2f} / {v['256'].err if '256' in v else np.nan:.2f} |")
m5 = load("m5_s*.csv"); save(m5, "m5_all")
if m5 is not None:
    L.append("\n## T5. Share of a 2,000-row cluster's within variance of q·x explained by its sub-cells, and where the costly answers sit (seed means)\n")
    L.append("| dataset, queries | rows/cell | share: answer clusters / read clusters / all | within-parent rank of answer's sub-cell (0 best): all / hardest 10% / hardest 2% | share in top quarter: all / hard 10% / hard 2% | parent in the read set: all / hard 10% / hard 2% | parent rank median: all / hard 2% |")
    L.append("|---|---|---|---|---|---|---|")
    g = m5.groupby(["dataset", "kind", "size"]).mean(numeric_only=True).reset_index()
    for _, x in g.iterrows():
        L.append(f"| {x.dataset} {x.kind} | {x['size']} | {x.share_answer_clusters:.2f} / {x.share_read_clusters:.2f} / {x.share_all_clusters:.2f} | "
                 f"{x.all_within_rank_mean:.2f} / {x.hard10_within_rank_mean:.2f} / {x.hard2_within_rank_mean:.2f} | "
                 f"{x.all_within_top_quarter:.2f} / {x.hard10_within_top_quarter:.2f} / {x.hard2_within_top_quarter:.2f} | "
                 f"{x.all_parent_in_read_set:.2f} / {x.hard10_parent_in_read_set:.2f} / {x.hard2_parent_in_read_set:.2f} | "
                 f"{x.all_parent_rank_median:.0f} / {x.hard2_parent_rank_median:.0f} |")
m6 = load("m6_s0.csv"); save(m6, "m6_all")
if m6 is not None:
    L.append("\n## T6. Exact modes: share of rows undecided after the cut and the sorted range (seed 0; exact arithmetic)\n")
    L.append("| dataset, queries | threshold | reference point | cells | undecided: table+range / range only | cells cut | cells with no undecided row (table) | key ranges to locate (table) |")
    L.append("|---|---|---|---|---|---|---|---|")
    for _, x in m6.iterrows():
        L.append(f"| {x.dataset} {x.kind} | {x.threshold} | {x.arrangement} {x['size']} | {x.cells:,} | {100 * x.share_table:.2f}% / {100 * x.share_range:.2f}% | "
                 f"{x.cells_cut:,.0f} | {x.cells_whole_table:,.0f} | {x.ranges_table:,.0f} |")
s3 = load("s3_s*.csv"); save(s3, "s3_all")
s4 = load("s4_s*.csv"); save(s4, "s4_all")
if s3 is not None:
    L.append("\n## S3. Leave-out keys on nested cells (seed means)\n")
    L.append("| dataset, queries | b | recall | rows μ exact → leave-out (ratio) | rows μ+ψσ exact → leave-out (ratio) | shift of answer cells' key (mean, median; units of sd of μ_cell − μ_p) |")
    L.append("|---|---|---|---|---|---|")
    g = s3.groupby(["dataset", "kind", "size", "recall"]).mean(numeric_only=True).reset_index()
    for _, x in g.iterrows():
        L.append(f"| {x.dataset} {x.kind} | {x['size']} | {x.recall} | {x.rows_exact_mu:,.0f} → {x.rows_leaveout_mu:,.0f} ({x.ratio_mu:.2f}) | "
                 f"{x.rows_exact_mupsi:,.0f} → {x.rows_leaveout_mupsi:,.0f} ({x.ratio_mupsi:.2f}) | {x.shift_mean:.2f}, {x.shift_median:.2f} |")
if s4 is not None:
    L.append("\n## S4. Noisy and coded sub-centre keys, recall 0.9 (seed means): share of the log gain kept\n")
    L.append("| dataset, queries | b | arm | parameter | bits a cell | ρ_e | rows | share kept | predicted 1/(1+ρ_e) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    g = s4.groupby(["dataset", "kind", "size", "arm", "param", "shrunk"], dropna=False).mean(numeric_only=True).reset_index()
    for _, x in g.iterrows():
        arm = x.arm + ("" if x.arm != "noise" else (" shrunk" if x.shrunk in (True, "True") else " unshrunk"))
        L.append(f"| {x.dataset} {x.kind} | {x['size']} | {arm} | {x.param:g} | {x.bits_cell if not pd.isna(x.bits_cell) else '':} | {x.rho_e:.2f} | {x.rows:,.0f} | {x.share_kept:.2f} | {x.predicted:.2f} |")
lo = load("lo_s*.csv"); save(lo, "lo_all")
if lo is not None:
    L.append("\n## T1-LO. Prize curve with leave-out keys beside exact keys (rows; seed means; ratio to the same arrangement's 2,000-row figure in brackets)\n")
    L.append("| dataset, queries | arrangement | rows/cell | recall | μ exact | μ leave-out | μ+ψσ exact | μ+ψσ leave-out | seeds |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    g = lo.groupby(["dataset", "kind", "arrangement", "size", "recall", "keys"]).agg(mu=("rows_mu", "mean"), mp=("rows_mupsi", "mean"), ns=("seed", "nunique")).reset_index()
    for (d, k, arr, size, r), h in g.groupby(["dataset", "kind", "arrangement", "size", "recall"]):
        e = h[h["keys"] == "exact"].iloc[0]; l_ = h[h["keys"] == "leaveout"].iloc[0]
        base = g[(g.dataset == d) & (g.kind == k) & (g["size"] == 2000) & (g.recall == r)]
        be = base[base["keys"] == "exact"]; bl = base[base["keys"] == "leaveout"]
        f = lambda v, b: f"{v:,.0f} ({b / v:.1f}×)" if len(base) else f"{v:,.0f}"
        L.append(f"| {d} {k} | {arr} | {size} | {r} | {f(e.mu, be.mu.iloc[0] if len(be) else np.nan)} | {f(l_.mu, bl.mu.iloc[0] if len(bl) else np.nan)} | "
                 f"{f(e.mp, be.mp.iloc[0] if len(be) else np.nan)} | {f(l_.mp, bl.mp.iloc[0] if len(bl) else np.nan)} | {int(e.ns)} |")
open(f"{OUT}/tables_m3_m6.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
