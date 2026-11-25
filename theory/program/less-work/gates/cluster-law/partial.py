# Measurement 3c: reading part of a cluster. Clusters are scored and ordered as now (mu + psi sigma, psi chosen on the
# training queries at recall 0.95), so routing is unchanged; what changes is how many of a read cluster's rows are
# read. Readers (every free parameter chosen on TRAINING queries per recall; test-chosen values reported, marked):
#   whole           the first m clusters whole (gate A's fixed count)
#   outer_f         the first R clusters whole, the next ones only their outer fraction f by a scale (key: lowest
#                   keys; qmetric: largest upsilon), m swept
#   shells8         proposal 01's replay: units (cluster, shell), 8 equal-count shells by a scale, unit key
#                   mu_c + psi sigma_c * (rms scale of the shell / rms of the cluster), a fixed unit count swept
#   keyshell_exact  upper reference: 8 key shells with each shell's exact mean and spread (8 times the centres)
#   law_inorder     the first m clusters, in each only rows whose law gap g <= gamma (a key range for 'key';
#                   g = ((t^ - loc_i)/nu_i - M)/SD with t^ the normal plug-in threshold), first R in {0, 1} whole
#   law_global      one price: every row with g <= gamma, against whole clusters with zeta_c <= gamma
#   python3 partial.py <name> <pc> <seed>  -> out/partial_<name>_pc<pc>_s<seed>.csv
import csv, sys
import numpy as np
from common import (WORK, HERE, RECALLS, K_ANS, GGRID, GLO, GW, GNB, GVARS, log, part_path, query_sets, curves, at,
                    at_xy, found_matrix)

name, pc, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
D = np.load(f"{WORK}/{name}/pass_pc{pc}_s{seed}.npz")
qs = query_sets(name)
names = [str(x) for x in D["names"]]; kinds = [str(x) for x in D["kinds"]]
sid = D["sid"]; nc = D["nc"].astype(np.int64); K = len(nc)
assign = np.load(part_path(name, pc, seed))["assign"].astype(np.int64)
MU, SD = D["MU"].astype(np.float64), D["SD"].astype(np.float64)
nb_q, nb_row, nb_g = D["nb_q"], D["nb_row"], D["nb_g"]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
RS = [1, 2, 3, 5, 10, 20]
FS = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.75]
# shell of a row by a scale: 8 equal-count shells (np.array_split sizes) of the scale's ascending order
sizes8 = np.stack([np.array([len(p) for p in np.array_split(np.arange(n), 8)]) for n in nc])      # K x 8


def shell_of(qscale, rows):
    c = assign[rows]; r = np.floor(qscale[rows] * nc[c]).astype(np.int64)
    b = np.cumsum(sizes8[c], 1)
    return (r[:, None] >= b).sum(1)


# key rank ascending within the cluster (for the key-ordered exact shells: shell 0 = lowest keys)
perm = np.argsort(assign, kind="stable"); cst = np.searchsorted(assign[perm], np.arange(K + 1))
keyrank = np.empty(len(assign), np.int64)
ka = D["key_a"]
for c in range(K):
    idx = perm[cst[c]:cst[c + 1]]
    keyrank[idx[np.argsort(ka[idx], kind="stable")]] = np.arange(len(idx))
out = []


def emit(kind, method, config, chosen, r, rows, clusters, centres):
    out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, method=method, config=config, chosen_on=chosen,
                    recall=r, rows=rows, clusters=clusters, centres=centres))


def curve_from(pos_ok, rows_per_pos, nq, Kp):
    """pos_ok: positions (0-based) of found neighbours (flattened over queries); rows_per_pos: nq x Kp rows read at
    each position. Fixed count curve over m = 0..Kp."""
    rw = np.concatenate([[0], np.cumsum(rows_per_pos, 1).mean(0)])
    h = np.bincount(pos_ok, minlength=Kp)[:Kp]
    rec = np.concatenate([[0], np.cumsum(h) / (nq * K_ANS)])
    return rw, rec


for kind in kinds:
    te, tr = names.index(f"test_{kind}"), names.index(f"train_{kind}")
    Ntr = found_matrix(assign, qs[f"train_{kind}"][1], K)
    mtr = sid == tr
    psi = min((at(*curves(MU[mtr] + p * SD[mtr], nc, Ntr)[:2], 0.95)[0], p) for p in PSIS)[1]
    res = {}          # (role, method, config) -> {r: (rows, clusters)}
    for role, si in (("train", tr), ("test", te)):
        m = sid == si; q0 = np.nonzero(m)[0][0]
        mu, sg = MU[m], SD[m]; nq = len(mu)
        T = qs[f"{role}_{kind}"][1][:, :K_ANS].astype(np.int64)
        order = np.argsort(-(mu + psi * sg), axis=1, kind="stable")
        pos = np.empty_like(order); np.put_along_axis(pos, order, np.arange(K)[None, :].repeat(nq, 0), 1)
        nrow = T.ravel(); nqq = np.repeat(np.arange(nq), K_ANS); ncl = assign[nrow]; npos = pos[nqq, ncl]
        ncord = nc[order]
        # whole clusters
        rw, rec = curve_from(npos, ncord, nq, K)
        res[(role, "whole", "")] = {r: at(rw, rec, r) for r in RECALLS}
        # outer fraction f of clusters after the first R
        for sc in ("key", f"qmetric_{kind}"):
            qv = D[f"qscale_{sc}"][nrow]
            for R in RS:
                for f in FS:
                    rows_pp = np.where(np.arange(K)[None, :] < R, ncord, np.ceil(f * ncord))
                    ok = (npos < R) | (qv >= 1 - f)
                    rw, rec = curve_from(npos[ok], rows_pp, nq, K)
                    res[(role, f"outer_f[{sc.split('_')[0]}]", f"R={R},f={f}")] = {r: at(rw, rec, r) for r in RECALLS}
        # 8 shells by a scale (proposal 01's replay), units ordered by mu + psi sigma * shell rms ratio
        for sc in (f"qmetric_{kind}", "key"):
            sh = shell_of(D[f"qscale_{sc}"], nrow)
            unit_nb = ncl * 8 + sh
            ratio = D[f"shellrms_{sc}"].astype(np.float64)                      # K x 8
            for ps in PSIS[1:]:
                key = (mu[:, :, None] + ps * sg[:, :, None] * ratio[None]).reshape(nq, K * 8)
                uo = np.argsort(-key, axis=1, kind="stable")
                upos = np.empty_like(uo); np.put_along_axis(upos, uo, np.arange(K * 8)[None, :].repeat(nq, 0), 1)
                rows_pp = sizes8.reshape(-1)[uo]
                rw, rec = curve_from(upos[nqq, unit_nb], rows_pp, nq, K * 8)
                # clusters touched after m units: number of distinct clusters among the first m
                cl_of = uo // 8
                first = np.zeros_like(uo, dtype=bool)
                seen = np.zeros((nq, K), bool)
                # vectorised first occurrence: a unit is the first of its cluster if no earlier unit has its cluster
                srt = np.argsort(cl_of, axis=1, kind="stable")
                cs_ = np.take_along_axis(cl_of, srt, 1)
                isfirst_sorted = np.concatenate([np.ones((nq, 1), bool), cs_[:, 1:] != cs_[:, :-1]], 1)
                np.put_along_axis(first, srt, isfirst_sorted, 1)
                clc = np.concatenate([[0], np.cumsum(first, 1).mean(0)])
                d = {}
                for r in RECALLS:
                    x, mm = at(rw, rec, r)
                    d[r] = (x, np.interp(mm, np.arange(len(clc)), clc) if not np.isnan(mm) else np.nan)
                res[(role, f"shells8[{sc.split('_')[0]}]", f"psi={ps}")] = d
        # exact key shells (upper reference): 8 key shells, each with its exact mean and spread
        smu, ssd = D["shell_mu"][m].astype(np.float64), D["shell_sd"][m].astype(np.float64)
        sh = (keyrank[nrow][:, None] >= np.cumsum(sizes8[ncl], 1)).sum(1)
        unit_nb = ncl * 8 + sh
        for ps in PSIS:
            key = (smu + ps * ssd).reshape(nq, K * 8)
            uo = np.argsort(-key, axis=1, kind="stable")
            upos = np.empty_like(uo); np.put_along_axis(upos, uo, np.arange(K * 8)[None, :].repeat(nq, 0), 1)
            rw, rec = curve_from(upos[nqq, unit_nb], sizes8.reshape(-1)[uo], nq, K * 8)
            res[(role, "keyshell_exact", f"psi={ps}")] = {r: (at(rw, rec, r)[0], np.nan) for r in RECALLS}
        # law-driven key range in order: first m clusters, rows with g <= gamma (first R whole)
        nbsel = np.nonzero(sid[nb_q] == si)[0]
        ql = nb_q[nbsel] - q0; cl2 = assign[nb_row[nbsel]]; p2 = pos[ql, cl2]
        gc = D["gcount"][:, m]                                                 # 3 x nq x K x G
        for gi, gv in enumerate(GVARS):
            g2 = nb_g[gi, nbsel]
            for R in (0, 1):
                for k_, gam in enumerate(GGRID):
                    rows_pp = np.take_along_axis(gc[gi, :, :, k_].astype(np.int64), order, 1)
                    rows_pp = np.where(np.arange(K)[None, :] < R, ncord, rows_pp)
                    ok = (p2 < R) | (g2 <= gam)
                    rw, rec = curve_from(p2[ok], rows_pp, nq, K)
                    res[(role, f"law_inorder[{gv}]", f"R={R},gamma={gam}")] = {r: at(rw, rec, r) for r in RECALLS}
            # one price: rows with g <= gamma over all clusters
            gh = D["ghist"][gi, m].astype(np.float64)                          # nq x GNB
            cumrows = np.cumsum(gh, 1).mean(0)                                 # rows with g < upper edge of bin
            gb = np.clip(((g2 - GLO) / GW).astype(np.int64), 0, GNB - 1)
            cumrec = np.cumsum(np.bincount(gb, minlength=GNB)) / (nq * K_ANS)
            gm = D["gmin"][gi, m]
            edges = GLO + GW * (np.arange(GNB) + 1)
            clus = np.array([(gm <= e).sum(1).mean() for e in edges])
            res[(role, f"law_global[{gv}]", "")] = {r: (at_xy(cumrows, cumrec, r), np.interp(
                at_xy(cumrows, cumrec, r), cumrows, clus) if not np.isnan(at_xy(cumrows, cumrec, r)) else np.nan)
                for r in RECALLS}
        # one price, whole clusters, normal law: read clusters with zeta_c <= gamma
        zc = (D["tau1"][m][:, None] - mu) / np.maximum(sg, 1e-12)
        zo = np.argsort(zc, axis=1, kind="stable")
        zs = np.take_along_axis(zc, zo, 1)
        grid = np.linspace(-3, 12, 301)
        rowsg = np.array([(nc[None, :] * (zc <= g)).sum(1).mean() for g in grid])
        nbz = zc[ql, cl2]
        recg = np.array([(nbz <= g).mean() * len(nbz) / (nq * K_ANS) for g in grid])
        clg = np.array([(zc <= g).sum(1).mean() for g in grid])
        res[(role, "whole_global[normal]", "")] = {r: (at_xy(rowsg, recg, r), np.interp(at_xy(rowsg, recg, r), rowsg, clg))
                                                   for r in RECALLS}
        # the whole-cluster counterpart of law_inorder: first m clusters, each read whole iff zeta_c <= gamma
        zord = np.take_along_axis(zc, order, 1)
        for gam in list(np.arange(0, 8.01, 0.5)) + [np.inf]:
            ok = nbz <= gam
            rw, rec = curve_from(p2[ok], np.where(zord <= gam, ncord, 0), nq, K)
            res[(role, "whole_inorder[normal]", f"gamma={gam}")] = {r: at(rw, rec, r) for r in RECALLS}
        log(kind, role, "done")
    methods = sorted({mm for (_, mm, _) in res})
    for meth in methods:
        cfgs = sorted({c for (rl, mm, c) in res if mm == meth and rl == "train"})
        for r in RECALLS:
            for how in ("train", "test"):
                cand = [(res[(how, meth, c)][r][0], c) for c in cfgs if not np.isnan(res[(how, meth, c)][r][0])]
                if not cand:
                    continue
                c = min(cand)[1]
                x, clu = res[("test", meth, c)][r]
                centres = 8 * K if meth == "keyshell_exact" else K
                emit(kind, meth, c, how, r, x, clu, centres)
    # 06's replay B: within the clusters the whole-cluster reader reads at recall r, the key range at the gamma that
    # loses 0.5 points of recall: share of rows removed (test queries; gamma interpolated, a dial matched to the loss)
    m = sid == te; mu, sg = MU[m], SD[m]; nq = len(mu); q0 = np.nonzero(m)[0][0]
    order = np.argsort(-(mu + psi * sg), axis=1, kind="stable")
    pos = np.empty_like(order); np.put_along_axis(pos, order, np.arange(K)[None, :].repeat(nq, 0), 1)
    nbsel = np.nonzero(sid[nb_q] == te)[0]; ql = nb_q[nbsel] - q0; cl2 = assign[nb_row[nbsel]]; p2 = pos[ql, cl2]
    for r in RECALLS:
        x, mm = res[("test", "whole", "")][r]
        mfix = int(np.ceil(mm))
        base_rec = (p2 < mfix).sum() / (nq * K_ANS); base_rows = nc[order[:, :mfix]].sum(1).mean()
        for gi, gv in enumerate(GVARS):
            g2 = nb_g[gi, nbsel]
            rows_k, rec_k = [], []
            for k_ in range(len(GGRID)):
                rows_k.append(np.take_along_axis(D["gcount"][gi, m, :, k_].astype(np.int64), order[:, :mfix], 1).sum(1).mean())
                rec_k.append(((p2 < mfix) & (g2 <= GGRID[k_])).sum() / (nq * K_ANS))
            # the grid point that removes most rows while losing at most 0.5 points (none: nothing removed)
            ok = [k_ for k_ in range(len(GGRID)) if rec_k[k_] >= base_rec - 0.005]
            kb = min(ok, key=lambda k_: rows_k[k_]) if ok else None
            rr = rows_k[kb] if ok else base_rows
            out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, method=f"replayB_keyrange[{gv}]",
                            config=f"m={mfix},gamma={GGRID[kb] if ok else 'inf'}",
                            chosen_on="test (grid point losing <= 0.5 pt)", recall=r,
                            rows=rr, clusters=mfix, centres=K, base_rows=base_rows, base_recall=base_rec,
                            removed_share=1 - rr / base_rows,
                            removed_at_gamma5=1 - rows_k[-1] / base_rows, loss_at_gamma5=base_rec - rec_k[-1]))

with open(f"{HERE}/out/partial_{name}_pc{pc}_s{seed}.csv", "w", newline="") as fh:
    keys = []
    for r in out:
        for k in r:
            if k not in keys:
                keys.append(k)
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(out)
log("written")
