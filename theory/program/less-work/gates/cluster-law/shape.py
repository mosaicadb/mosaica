# Measurements 1 and 2: the law of the standardised score and where its tail comes from.
#   python3 shape.py <name> [pc seed ...]   -> out/shape_<name>.csv, out/clusters_<name>.csv, out/where_<name>.csv
# Reads WORK/<name>/pass_pc<pc>_s<seed>.npz. [measured] on the dataset and partition named.
import sys
import numpy as np
from scipy.stats import norm
from common import WORK, HERE, ZLO, ZW, ZNB, STRATA_NAMES, VARIANTS, log, part_path

name = sys.argv[1]
parts = [(int(sys.argv[i]), int(sys.argv[i + 1])) for i in range(2, len(sys.argv), 2)] or [(2000, 0), (2000, 1), (2000, 2)]
TS = [2, 3, 4, 5, 6]
GROUPS = {"1-10": [0, 1, 2], "11-100": [3, 4], "101+": [5], "1-100": [0, 1, 2, 3, 4], "all": [0, 1, 2, 3, 4, 5]}
edges = ZLO + ZW * np.arange(ZNB + 1)


def tail(h):
    """P(z >= t) from a histogram over bins [edges_i, edges_i+1)."""
    c = np.cumsum(h[::-1])[::-1] / h.sum()
    return {t: float(c[int(round((t - ZLO) / ZW))]) for t in TS + [3.5, 4.5, 5.5]}


out_shape, out_cl, out_where = [], [], []
for pc, seed in parts:
    D = np.load(f"{WORK}/{name}/pass_pc{pc}_s{seed}.npz")
    names = [str(x) for x in D["names"]]; kinds = [str(x) for x in D["kinds"]]
    hist = D["hist"]; sid = D["sid"]; nc = D["nc"]; rank = D["rank"]
    # ---------------------------------------------------------------- M1/M2: pooled tails per variant and stratum
    for si, sn in enumerate(names):
        for vi, vn in enumerate(VARIANTS):
            for gname, gs in GROUPS.items():
                h = hist[vi, si, gs].sum(0)
                tl = tail(h)
                lp = {t: np.log(max(tl[t], 1e-300)) for t in tl}
                row = dict(dataset=name, pc=pc, seed=seed, set=sn, variant=vn, ranks=gname, n=int(h.sum()),
                           **{f"P{t}": tl[t] for t in TS},
                           **{f"P{t}_over_normal": tl[t] / norm.sf(t) for t in TS},
                           decay_3_6=(lp[3] - lp[6]) / 3 if tl[6] > 0 else np.nan,
                           decay_3_4=lp[3] - lp[4], decay_4_5=lp[4] - lp[5],
                           decay_5_6=lp[5] - lp[6] if tl[6] > 0 else np.nan)
                out_shape.append(row)
    # ---------------------------------------------------------------- M1: shape between clusters (gauss variant)
    pe = D["pair_exc"]                                                # V x T x nQ x K
    for si, sn in enumerate(names):
        qsel = sid == si
        rel = rank[qsel] < 100                                        # relevant pairs: the cluster in the query's 100 best
        npairs = rel.sum(0)
        for vi, vn in enumerate(VARIANTS):
            if vn not in ("gauss", "key", "qmetric"):
                continue
            cnt = np.stack([(pe[vi, ti][qsel] * rel).sum(0) for ti in range(len(TS))])   # T x K
            rowsK = npairs * nc
            ok = rowsK > 0
            pool = cnt[:, ok].sum(1) / rowsK[ok].sum()
            P = cnt[:, ok] / rowsK[ok]
            # (1) dispersion of ln(P_c(t)/P_pool(t)) over clusters, against Poisson noise
            disp = {}
            for ti, t in enumerate(TS):
                lam = pool[ti] * rowsK[ok]
                good = lam >= 5
                if good.sum() < 20:
                    disp[t] = (np.nan, np.nan); continue
                x = np.log((cnt[ti, ok][good] + 0.5) / (lam[good] + 0.5))
                disp[t] = (float(x.var()), float((1 / lam[good]).mean()))
            # (2) one shape with a per-cluster scale: a_c from P_c(3) on the pooled shape, predict P_c(5)
            # pooled shape from this variant's 1-100 histogram
            h = hist[vi, si, GROUPS["1-100"]].sum(0)
            sf = np.cumsum(h[::-1])[::-1] / h.sum()
            zc = edges[:-1]
            def G(z):
                return np.exp(np.interp(z, zc, np.log(np.maximum(sf, 1e-300))))
            agrid = np.linspace(0.5, 2.5, 401)
            g3 = G(3 / agrid)
            res = {}
            for tp in (4, 5):
                ti5 = TS.index(tp)
                lam5 = pool[ti5] * rowsK[ok]
                good = (lam5 >= 5) & (cnt[1, ok] >= 5)
                if good.sum() < 20:
                    res[tp] = (np.nan, np.nan); continue
                p3 = P[1][good]
                ac = agrid[np.clip(np.searchsorted(g3, p3), 0, len(agrid) - 1)]
                pred = G(tp / ac) * rowsK[ok][good]
                obs = cnt[ti5, ok][good]
                x0 = np.log((obs + 0.5) / (lam5[good] + 0.5)); x1 = np.log((obs + 0.5) / (pred + 0.5))
                noise = (1 / lam5[good]).mean()
                v0 = max(x0.var() - noise, 1e-12); v1 = max(x1.var() - noise, 0)
                res[tp] = (float(1 - v1 / v0), float(np.sqrt(v0)))
            # (3) pairs: between clusters against between queries, counts at z >= 3 and 4 (method of moments)
            dec = {}
            for ti, t in ((1, 3), (2, 4)):
                y = pe[vi, ti][qsel].astype(np.float64)
                yy = np.where(rel, y / nc[None, :], np.nan)
                pois = np.where(rel, y / nc[None, :] ** 2, np.nan)
                tot = np.nanvar(yy) - np.nanmean(pois)
                cm = np.nanmean(yy, 0)
                w = npairs[ok]
                between = np.average((cm[ok] - np.nansum(yy) / rel.sum()) ** 2, weights=w) - \
                    np.average(np.nanmean(pois, 0)[ok] / np.maximum(npairs[ok], 1), weights=w)
                dec[t] = (float(max(between, 0) / max(tot, 1e-30)), float(tot), float(np.nanmean(yy)))
            out_cl.append(dict(dataset=name, pc=pc, seed=seed, set=sn, variant=vn, clusters=int(ok.sum()),
                               **{f"pool_P{t}": float(pool[i]) for i, t in enumerate(TS)},
                               **{f"var_lnratio_P{t}": disp[t][0] for t in TS},
                               **{f"poisson_var_P{t}": disp[t][1] for t in TS},
                               scalefit_expl_P4=res[4][0], sd_ln_P4=res[4][1],
                               scalefit_expl_P5=res[5][0], sd_ln_P5=res[5][1],
                               between_cluster_share_z3=dec[3][0], between_cluster_share_z4=dec[4][0],
                               pair_var_z3=dec[3][1], pair_mean_z3=dec[3][2]))
    # ---------------------------------------------------------------- M2: where the neighbours sit
    nb_q, nb_row = D["nb_q"], D["nb_row"]
    assign = np.load(part_path(name, pc, seed))["assign"]
    nb_c = assign[nb_row]
    nb_rank = rank[nb_q, nb_c]
    RG = {"first": (0, 0), "2-3": (1, 2), "4-10": (3, 9), "11+": (10, 10 ** 9), "not first": (1, 10 ** 9)}
    for si, sn in enumerate(names):
        kind = sn.split("_", 1)[1]
        sel = sid[nb_q] == si
        for scale in ["key", "res", "p16", f"qmetric_{kind}"]:
            qv = D[f"qscale_{scale}"][nb_row]
            for rg, (lo, hi) in RG.items():
                m = sel & (nb_rank >= lo) & (nb_rank <= hi)
                if m.sum() == 0:
                    continue
                out_where.append(dict(dataset=name, pc=pc, seed=seed, set=sn, scale=scale.split("_")[0], ranks=rg,
                                      neighbours=int(m.sum()), share_of_answers=float(m.sum() / sel.sum()),
                                      outer_quartile=float((qv[m] >= 0.75).mean()),
                                      top_fifth=float((qv[m] >= 0.8).mean()), median_quantile=float(np.median(qv[m])),
                                      inner_quartile=float((qv[m] <= 0.25).mean())))
        # 01 (a): spread of ln(upsilon) within a cluster; 03 statistic 2: sd ratio outer/inner key quartile
        rel = (rank[sid == si] >= 1) & (rank[sid == si] < 100)
        sdr = D["sdratio"][sid == si][rel]
        out_where.append(dict(dataset=name, pc=pc, seed=seed, set=sn, scale="stats", ranks="",
                              logsd_qmetric_median=float(np.median(D[f"logsd_qmetric_{kind}"])),
                              logsd_key_median=float(np.median(D["logsd_key"])),
                              logsd_p16_median=float(np.median(D["logsd_p16"])),
                              sdratio_outer_inner_median=float(np.median(sdr[sdr > 0]))))
    log(name, pc, seed, "done")


def dump(rows, fn):
    import csv
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(fn, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)


tag = "" if len(sys.argv) <= 2 else "_" + "_".join(sys.argv[2:])
dump(out_shape, f"{HERE}/out/shape_{name}{tag}.csv")
dump(out_cl, f"{HERE}/out/clusters_{name}{tag}.csv")
dump(out_where, f"{HERE}/out/where_{name}{tag}.csv")
