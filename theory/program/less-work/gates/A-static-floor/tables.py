# Aggregate the per-dataset CSVs of analyse.py into the gate's small tables (markdown to stdout, CSVs to out/).
# Every count is of the IDEALISED static reader (analyse.py header), not the library's.
#   python3 tables.py > out/tables.md
import csv, os, sys
from collections import defaultdict
import numpy as np
from scipy.stats import norm, spearmanr
from common import WORK, HERE

sys.path.insert(0, HERE)
from analyse_fns import law12, floor_share, a_K

OUT = f"{HERE}/out"; os.makedirs(OUT, exist_ok=True)
DS = [d for d in ("glove", "yahoo", "laion") if os.path.exists(f"{WORK}/{d}/reader.csv")]
NN = {"glove": 1183514, "yahoo": 677305, "laion": 999448}


def load(fn):
    rows = []
    for d in DS:
        p = f"{WORK}/{d}/{fn}"
        if os.path.exists(p):
            rows += list(csv.DictReader(open(p)))
    return rows


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


R = load("reader.csv"); FP = load("footprint.csv"); LW = load("laws.csv"); PT = load("partitions.csv")
for d in DS:  # N from the partitions
    pass
# ------------------------------------------------------------------ counts.csv (for the timing model)
with open(f"{OUT}/counts.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["dataset", "kind", "rows_per_cluster", "seed", "order", "stop", "recall", "psi", "centres_scored",
                "clusters_read", "rows_read"])
    for r in R:
        w.writerow([r["dataset"], r["kind"], r["pc"], r["seed"], r["order"], r["stop"], r["recall"], r["psi"],
                    r["centres_scored"], f"{f(r['clusters_read']):.2f}", f"{f(r['rows_read']):.0f}"])

idx = defaultdict(list)
for r in R:
    idx[(r["dataset"], r["kind"], int(r["pc"]), r["order"], r["stop"], float(r["recall"]))].append(
        (int(r["seed"]), f(r["rows_read"]), f(r["clusters_read"]), r["psi"]))
kinds = sorted({(r["dataset"], r["kind"]) for r in R}, key=lambda x: (DS.index(x[0]), x[1]))
PCS = [1000, 2000, 4000, 8000]


def get(ds, kind, pc, order, stop="fixed", rec=0.95, seeds=(0, 1, 2)):
    v = [x for x in idx[(ds, kind, pc, order, stop, rec)] if x[0] in seeds]
    return np.array([x[1] for x in v]), np.array([x[2] for x in v])


def ms(a):
    return f"{a.mean():,.0f} ±{100 * a.std() / a.mean():.0f}%" if len(a) else "-"


print("## T1. Idealised static reader: rows read (mean over 3 seeds, ± seed sd as % of mean), fixed count\n")
for rec in (0.9, 0.95, 0.99):
    print(f"\n### recall {rec}\n")
    print("| dataset, queries | rows/cluster | K | μ | μ+ψσ (ψ) | clairvoyant | gap μ+ψσ / clairvoyant | clusters: μ+ψσ, clairvoyant |")
    print("|---|---|---|---|---|---|---|---|")
    for ds, kind in kinds:
        for pc in PCS:
            mu, _ = get(ds, kind, pc, "mu", rec=rec)
            mp, mpc = get(ds, kind, pc, "mupsi", rec=rec)
            cl, clc = get(ds, kind, pc, "clairvoyant", rec=rec)
            if not len(mp):
                continue
            psis = sorted({x[3] for x in idx[(ds, kind, pc, "mupsi", "fixed", rec)]})
            K = round(NN[ds] / pc)
            g = mp / cl
            print(f"| {ds} {kind} | {pc} | {K} | {ms(mu)} | {ms(mp)} ({','.join(psis)}) | {ms(cl)} | "
                  f"{g.mean():.1f} ({g.min():.1f}–{g.max():.1f}) | {mpc.mean():.1f}, {clc.mean():.1f} |")

print("\n## T1b. Stops: rows read by the μ+ψσ order and the clairvoyant order with three stops (seed means)\n")
print("| dataset, queries | rows/cluster | recall | μ+ψσ fixed | μ+ψσ each query ≥ r | μ+ψσ per-query oracle (mean recall) | clairvoyant fixed | clairvoyant per-query oracle |")
print("|---|---|---|---|---|---|---|---|")
for ds, kind in kinds:
    for pc in PCS:
        for rec in (0.9, 0.95, 0.99):
            a = [get(ds, kind, pc, o, s, rec)[0].mean() for o, s in
                 (("mupsi", "fixed"), ("mupsi", "each query >= r"), ("mupsi", "per-query oracle"),
                  ("clairvoyant", "fixed"), ("clairvoyant", "per-query oracle"))]
            print(f"| {ds} {kind} | {pc} | {rec} | " + " | ".join(f"{x:,.0f}" for x in a) + " |")

print("\n## T2. Footprint: clusters holding at least one of the true 10 (seed means)\n")
print("| dataset, queries | rows/cluster | mean | 10% / 50% / 90% | share of queries with 1, 2–3, 4–6, 7–10 | most in one cluster (mean) |")
print("|---|---|---|---|---|---|")
fpi = defaultdict(list)
for r in FP:
    fpi[(r["dataset"], r["kind"], int(r["pc"]))].append(r)
for ds, kind in kinds:
    for pc in PCS:
        v = fpi[(ds, kind, pc)]
        if not v:
            continue
        h = np.array([[int(x[f"h{i}"]) for i in range(1, 11)] for x in v]).mean(0) / 1000
        print(f"| {ds} {kind} | {pc} | {np.mean([f(x['mean']) for x in v]):.2f} | "
              f"{np.mean([f(x['p10']) for x in v]):.1f} / {np.mean([f(x['p50']) for x in v]):.1f} / "
              f"{np.mean([f(x['p90']) for x in v]):.1f} | {h[0]:.2f}, {h[1:3].sum():.2f}, {h[3:6].sum():.2f}, "
              f"{h[6:].sum():.2f} | {np.mean([f(x['max_in_one']) for x in v]):.1f} |")

# ------------------------------------------------------------------ laws
print("\n## T3a. Proposal 01, Conjecture 1.5 (a), (b): nothing fitted. Predicted rows N·Φ̄(m_Z − z_r s_Z) over measured "
      "(seed mean; range over seeds), and the two ρ̂\n")
print("| dataset, queries | rows/cluster | key | pred/meas r=0.9 | r=0.95 | r=0.99 | m_Z (a_K) | s_Z | ρ̂ from m_Z | ρ̂ from s_Z | cells' keys ≥ 3 sd, ≥ 4 sd (normal: 0.00135, 0.00003) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
li = defaultdict(list)
for r in LW:
    li[(r["dataset"], r["kind"], int(r["pc"]), r["order"], float(r["recall"]))].append(r)
z_rows = []
for ds, kind in kinds:
    for pc in PCS:
        for key in ("mu", "mupsi"):
            cells = []
            for rec in (0.9, 0.95, 0.99):
                v = li[(ds, kind, pc, key, rec)]
                rr = np.array([f(x["pred_Z_rows"]) / f(x["measured_rows"]) for x in v])
                cells.append(f"{rr.mean():.2f} ({rr.min():.2f}–{rr.max():.2f})")
                z_rows.append((ds, kind, pc, key, rec, rr))
            v = li[(ds, kind, pc, key, 0.95)]
            rm = np.mean([f(x["rho_from_mZ"]) for x in v]); rs = np.mean([f(x["rho_from_sZ"]) for x in v])
            mz = np.mean([f(x["mZ"]) for x in v]); sz = np.mean([f(x["sZ"]) for x in v])
            t3 = np.mean([f(x.get("cells_ge3")) for x in v]); t4 = np.mean([f(x.get("cells_ge4")) for x in v])
            print(f"| {ds} {kind} | {pc} | {key} | " + " | ".join(cells) +
                  f" | {mz:.2f} ({a_K(round(NN[ds] / pc)):.2f}) | {sz:.2f} | {rm:.2f} | {rs:.2f} | {t3:.4f}, {t4:.4f} |")

print("\n## T3b. Proposal 01, test 2: one ρ per dataset and query kind, fitted on the seed-mean rows at recall 0.9 "
      "and 0.95 over the four cluster sizes; law (1.2) over measured\n")
print("| dataset, queries | order | ρ | 1,000: r=0.9, 0.95 | 2,000 | 4,000 | 8,000 | worst | r=0.99 (not fitted): 1,000 / 2,000 / 4,000 / 8,000 |")
print("|---|---|---|---|---|---|---|---|---|")
RHO = {}; FIT95 = []
grid = np.arange(0.40, 0.995, 0.0005)
for ds, kind in kinds:
    for key in ("mu", "mupsi"):
        pts = []
        for pc in PCS:
            for rec in (0.9, 0.95, 0.99):
                a, _ = get(ds, kind, pc, key, rec=rec)
                if len(a):
                    pts.append((pc, round(NN[ds] / pc), rec, a.mean() / NN[ds]))
        fit = [p for p in pts if p[2] < 0.99]
        if not fit:
            continue
        fit95 = [p for p in pts if p[2] == 0.95]
        e95 = [sum((np.log(law12(K, rho, rec)) - np.log(sh)) ** 2 for _, K, rec, sh in fit95) for rho in grid]
        rho95 = grid[int(np.argmin(e95))]
        r95 = [law12(K, rho95, rec) / sh for _, K, rec, sh in pts if rec == 0.95]
        r90 = [law12(K, rho95, rec) / sh for _, K, rec, sh in pts if rec == 0.9]
        FIT95.append(f"| {ds} {kind} | {key} | {rho95:.3f} | " + " / ".join(f"{x:.2f}" for x in r95) + " | " +
                     " / ".join(f"{x:.2f}" for x in r90) + " |")
        err = [sum((np.log(law12(K, rho, rec)) - np.log(sh)) ** 2 for _, K, rec, sh in fit) for rho in grid]
        rho = grid[int(np.argmin(err))]; RHO[(ds, kind, key)] = rho
        rat = {(pc, rec): law12(K, rho, rec) / sh for pc, K, rec, sh in pts}
        worst = max(abs(np.log(rat[(p[0], p[2])])) for p in fit)
        print(f"| {ds} {kind} | {key} | {rho:.3f} | " + " | ".join(
            f"{rat[(pc, 0.9)]:.2f}, {rat[(pc, 0.95)]:.2f}" for pc in PCS) +
              f" | {np.exp(worst):.2f}× | " + " / ".join(f"{rat[(pc, 0.99)]:.2f}" for pc in PCS) + " |")

print("\nThe same law with ρ fitted at recall 0.95 only (proposal 01's own fit), then carried to 0.9:\n")
print("| dataset, queries | order | ρ (0.95 only) | at 0.95: 1,000 / 2,000 / 4,000 / 8,000 | at 0.9 (not fitted) |")
print("|---|---|---|---|---|")
print("\n".join(FIT95))

print("\n## T3a'. Conjecture 1.5's functional without the normal form: N·M_r with M_r from the held-out training pairs, "
      "over the test queries' measured rows at recall 0.95 (seed mean, range)\n")
print("| dataset, queries | key | 1,000 | 2,000 | 4,000 | 8,000 |")
print("|---|---|---|---|---|---|")
ptx = {(r["dataset"], int(r["pc"]), int(r["seed"])): r for r in PT}
for ds, kind in kinds:
    for key, col in (("mu", "Mr_mu"), ("mupsi", "Mr_mupsi")):
        cells = []
        for pc in PCS:
            rows, _ = get(ds, kind, pc, key)
            mr = np.array([f(ptx[(ds, pc, s)].get(f"{kind}_{col}")) * NN[ds] for s in (0, 1, 2) if (ds, pc, s) in ptx])
            if len(rows) == 3 and len(mr) == 3:
                rr = mr / rows
                cells.append(f"{rr.mean():.2f} ({rr.min():.2f}–{rr.max():.2f})")
            else:
                cells.append("-")
        print(f"| {ds} {kind} | {key} | " + " | ".join(cells) + " |")

print("\n## T3c. Proposal 02, the two-radius law's general form, nothing fitted (centre order μ): predicted rows over "
      "measured (seed mean), and after one common factor per dataset and query kind\n")
print("| dataset, queries | ϑ (mean) | z_N (mean) | raw pred/meas 1,000 / 2,000 / 4,000 / 8,000 at r=0.9; at 0.95 | common factor | after it: worst |")
print("|---|---|---|---|---|---|")
for ds, kind in kinds:
    rat = {}
    th = []; zn = []
    for pc in PCS:
        for rec in (0.9, 0.95):
            v = li[(ds, kind, pc, "mu", rec)]
            rat[(pc, rec)] = np.array([f(x["pred_2radius_rows"]) / f(x["measured_rows"]) for x in v])
            th += [f(x["theta"]) for x in v]; zn += [f(x["zN"]) for x in v]
    allr = np.concatenate(list(rat.values()))
    cf = np.exp(np.mean(np.log(allr)))
    worst = np.exp(np.max(np.abs(np.log(allr / cf))))
    print(f"| {ds} {kind} | {np.mean(th):.3f} | {np.mean(zn):.2f} | " +
          " / ".join(f"{rat[(pc, 0.9)].mean():.2f}" for pc in PCS) + "; " +
          " / ".join(f"{rat[(pc, 0.95)].mean():.2f}" for pc in PCS) + f" | {cf:.2f} | {worst:.2f}× |")

# ------------------------------------------------------------------ realisation
print("\n## T4a. Orders available before reading rows, against μ+ψσ (rows at a fixed count; seed 0; ratio < 1 is "
      "fewer rows). Centres scored: K for cluster-level keys, ~16K for sub-centre keys\n")
OR = ["gauss_rate", "sub16max", "sub16_gauss_rate", "mupsi+prop", "glm_mu_sigma", "glm_+prop", "glm_+sub16",
      "glm_+prop+sub16", "pseudo_rate_11_100", "clairvoyant"]
print("| dataset, queries | rows/cluster | recall | μ+ψσ rows | " + " | ".join(OR) + " |")
print("|---|---|---|---|" + "---|" * len(OR))
best_static = {}
for ds, kind in kinds:
    for pc in PCS:
        for rec in (0.9, 0.95, 0.99):
            b, _ = get(ds, kind, pc, "mupsi", rec=rec, seeds=(0,))
            if not len(b):
                continue
            cells = []; bs = b[0]
            for o in OR:
                a, _ = get(ds, kind, pc, o, rec=rec, seeds=(0,))
                cells.append(f"{a[0] / b[0]:.2f}" if len(a) else "-")
                if len(a) and o not in ("pseudo_rate_11_100", "clairvoyant"):
                    bs = min(bs, a[0])
            best_static[(ds, kind, pc, rec)] = bs
            print(f"| {ds} {kind} | {pc} | {rec} | {b[0]:,.0f} | " + " | ".join(cells) + " |")

print("\n## T4c. Split-half test of realisation: the true top 20 split by rank parity; rows for one half (ten answers) "
      "at a fixed count, by μ+ψσ, by the other half's cells (split), and clairvoyantly; seed mean, both directions\n")
print("| dataset, queries | rows/cluster | recall | μ+ψσ | split | clairvoyant | split / μ+ψσ | clairvoyant / μ+ψσ | share of the log gap the split closes |")
print("|---|---|---|---|---|---|---|---|---|")
for ds, kind in kinds:
    for pc in PCS:
        for rec in (0.9, 0.95, 0.99):
            a, _ = get(ds, kind, pc, "half_mupsi", rec=rec); b, _ = get(ds, kind, pc, "half_split", rec=rec)
            c, _ = get(ds, kind, pc, "half_clairvoyant", rec=rec)
            if not len(a):
                continue
            a, b, c = a.mean(), b.mean(), c.mean()
            print(f"| {ds} {kind} | {pc} | {rec} | {a:,.0f} | {b:,.0f} | {c:,.0f} | {b / a:.2f} | {c / a:.2f} | "
                  f"{np.log(a / b) / np.log(a / c):.2f} |")

print("\n## T4b. Theorem 1.3's floor at the fitted ρ (T3b, μ+ψσ) against the best static order found (T4a, seed 0) "
      "and the clairvoyant order\n")
print("| dataset, queries | rows/cluster | recall | floor rows N·Sh_fl | best static / floor | μ+ψσ / floor | clairvoyant / floor |")
print("|---|---|---|---|---|---|---|")
for ds, kind in kinds:
    rho = RHO.get((ds, kind, "mupsi"))
    for pc in PCS:
        for rec in (0.9, 0.95, 0.99):
            if (ds, kind, pc, rec) not in best_static:
                continue
            K = round(NN[ds] / pc)
            fl = floor_share(K, rho, rec) * NN[ds]
            b, _ = get(ds, kind, pc, "mupsi", rec=rec, seeds=(0,))
            c, _ = get(ds, kind, pc, "clairvoyant", rec=rec, seeds=(0,))
            print(f"| {ds} {kind} | {pc} | {rec} | {fl:,.0f} | {best_static[(ds, kind, pc, rec)] / fl:.2f} | "
                  f"{b[0] / fl:.2f} | {c[0] / fl:.2f} |")
with open(f"{OUT}/rho_fits.csv", "w") as fh:
    fh.write("dataset,kind,order,rho\n")
    for (ds, kind, key), rho in RHO.items():
        fh.write(f"{ds},{kind},{key},{rho:.4f}\n")

# ------------------------------------------------------------------ seeds
print("\n## T5. What makes a good seed: rank correlation between a build-time functional and rows read at recall 0.95 "
      "(μ+ψσ, fixed count, test queries)\n")
pt = {(r["dataset"], int(r["pc"]), int(r["seed"])): r for r in PT}
FUN = [("Mr_mupsi", "M_r (μ+ψσ key, training pairs)", +1), ("Mr_mu", "M_r (μ key)", +1),
       ("rhohat_m", "ρ̂ = m_Z/a_K (training pairs)", -1), ("expl_q", "explained share, query metric", -1),
       ("expl_noq", "explained share, no queries", -1), ("nn10_own", "share of 10-NN in own cluster", -1),
       ("sse", "k-means objective (SSE)", +1), ("size_cv", "cluster-size CV", +1)]


def fval(ds, kind, pc, s, key):
    r = pt.get((ds, pc, s))
    if r is None:
        return np.nan
    return f(r.get(f"{kind}_{key}", r.get(key)))


print("Three seeds: mean Spearman over (dataset, kind, size) groups of 3 [and share of groups where the functional's "
      "best seed is the best seed]; expected sign in brackets.\n")
print("| functional | " + " | ".join(f"{ds} {kind}" for ds, kind in kinds) + " | all groups |")
print("|---|" + "---|" * (len(kinds) + 1))
for key, lab, sgn in FUN:
    cells = []; allc = []; allb = []
    for ds, kind in kinds:
        cs = []; bs = []
        for pc in PCS:
            rows, _ = get(ds, kind, pc, "mupsi", seeds=(0, 1, 2))
            fv = np.array([fval(ds, kind, pc, s, key) for s in (0, 1, 2)])
            if len(rows) < 3 or np.isnan(fv).any():
                continue
            cs.append(spearmanr(fv, rows)[0])
            bs.append(float(np.argmin(sgn * fv) == np.argmin(rows)))
        cells.append(f"{np.mean(cs):+.2f} [{np.mean(bs):.2f}]" if cs else "-"); allc += cs; allb += bs
    print(f"| {lab} ({'+' if sgn > 0 else '−'}) | " + " | ".join(cells) + f" | {np.mean(allc):+.2f} [{np.mean(allb):.2f}] |")

if "laion" in DS:
    print("\nTen seeds, LAION, 2,000 rows a cluster: Spearman (p) between functional and rows read at recall 0.95\n")
    print("| functional | image (μ+ψσ) | text (μ+ψσ) | image (μ) | text (μ) |")
    print("|---|---|---|---|---|")
    seeds = sorted({int(r["seed"]) for r in R if r["dataset"] == "laion" and int(r["pc"]) == 2000})
    spread = {}
    for key, lab, sgn in FUN:
        cells = []
        for order in ("mupsi", "mu"):
            for kind in ("image", "text"):
                rows = np.array([get("laion", kind, 2000, order, seeds=(s,))[0][0] for s in seeds])
                spread[(kind, order)] = rows
                fv = np.array([fval("laion", kind, 2000, s, key) for s in seeds])
                rho_, p = spearmanr(fv, rows)
                cells.append(f"{rho_:+.2f} ({p:.2f})")
        print(f"| {lab} ({'+' if sgn > 0 else '−'}) | {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} |")
    print("\nConjecture 1.5 (c), second part, over the ten seeds: share of the variance of ln(rows at 0.95, μ+ψσ) "
          "explained (R², least squares with an intercept) by (m_Z, s_Z) of the training pairs, and by the k-means objective\n")
    print("| queries | R² on (m_Z, s_Z) | R² on SSE | R² on explained share (query metric) |")
    print("|---|---|---|---|")
    for kind in ("image", "text"):
        y = np.log([get("laion", kind, 2000, "mupsi", seeds=(s,))[0][0] for s in seeds])
        def r2(cols):
            X = np.column_stack([np.ones(len(y))] + cols); b = np.linalg.lstsq(X, y, rcond=None)[0]
            return 1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        mz = [fval("laion", kind, 2000, s, "mZ") for s in seeds]; sz = [fval("laion", kind, 2000, s, "sZ") for s in seeds]
        sse = [fval("laion", kind, 2000, s, "sse") for s in seeds]; eq = [fval("laion", kind, 2000, s, "expl_q") for s in seeds]
        print(f"| {kind} | {r2([np.array(mz), np.array(sz)]):.2f} | {r2([np.array(sse)]):.2f} | {r2([np.array(eq)]):.2f} |")
    for k, v in spread.items():
        print(f"\nrows at 0.95, {k}: mean {v.mean():,.0f}, sd {100 * v.std() / v.mean():.1f}%, best/worst "
              f"{v.min() / v.max():.3f}")
