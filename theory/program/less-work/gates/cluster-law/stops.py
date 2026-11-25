# Measurement 3b and 4: the stop on expected unread neighbours, with the running k-th best as a real reader has it.
# Clusters are read whole in the order mu + psi sigma (psi chosen on the training queries at recall 0.95). After j
# clusters, t^ is the 10th best score read; the prediction is M^_j = sum over unread c of n_c F-bar_c((t^ - mu_c)/sig_c)
# under each law; the query stops at the first j with M^_j <= theta. theta is swept (a dial), rows compared at equal
# mean recall; theta is also chosen on training queries and carried to test (delivered recall).
# Calibration: predicted M^ against realised (a) rows above t^ in unread clusters (counted from each cluster's 10 best,
# so capped at 10 a cluster) and (b) unread true neighbours, by decile of M^.
#   python3 stops.py <name> <pc> <seed>  -> out/stops_<name>_pc<pc>_s<seed>.csv, out/calib_<name>_pc<pc>_s<seed>.csv
import csv, sys
import numpy as np
from common import WORK, HERE, RECALLS, K_ANS, log, part_path, query_sets, curves, at, at_xy, found_matrix
from laws import EmpTail, Law, TabLaw, fit_scale, fit_nonpar, TS

name, pc, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
D = np.load(f"{WORK}/{name}/pass_pc{pc}_s{seed}.npz")
qs = query_sets(name)
names = [str(x) for x in D["names"]]; kinds = [str(x) for x in D["kinds"]]
sid = D["sid"]; nc = D["nc"].astype(np.float64); K = len(nc)
assign = np.load(part_path(name, pc, seed))["assign"]
MU, SD = D["MU"].astype(np.float64), D["SD"].astype(np.float64)
rank = D["rank"]; hist = D["hist"]; pe = D["pair_exc"]; TOP = D["top10"]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
J = min(K, 450)
THETAS = np.exp(np.linspace(np.log(1e-9), np.log(30), 160))
lnc = np.log(nc)
out, cal = [], []


def qstop(order, found, ncs, r):
    """Gate A's per-query oracle stop for a mean recall (LP fill over each query's concave hull)."""
    segs = []
    Q = order.shape[0]
    for q in range(Q):
        pos = np.nonzero(found[q])[0]
        R = np.cumsum(ncs[order[q]])[pos]; F = np.cumsum(found[q][pos]) / K_ANS
        pts = [(0.0, 0.0, 0)] + [(R[j], F[j], pos[j] + 1) for j in range(len(pos))]
        hull = [pts[0]]
        for p in pts[1:]:
            while len(hull) >= 2:
                (x1, y1, _), (x2, y2, _) = hull[-2], hull[-1]
                if (y2 - y1) * (p[0] - x1) <= (p[1] - y1) * (x2 - x1):
                    hull.pop()
                else:
                    break
            hull.append(p)
        for a, b in zip(hull[:-1], hull[1:]):
            segs.append(((b[1] - a[1]) / max(b[0] - a[0], 1e-9), b[1] - a[1], b[0] - a[0], b[2] - a[2]))
    segs.sort(key=lambda s: -s[0])
    need = r * Q; got = rows = cl = 0.0
    for sl, dr, dx, dc in segs:
        if got + dr >= need:
            f = (need - got) / dr
            return (rows + f * dx) / Q, (cl + f * dc) / Q
        got += dr; rows += dx; cl += dc
    return np.nan, np.nan


def qstop_each(order, found, ncs, r):
    cf = np.cumsum(found, 1) / K_ANS
    m = np.argmax(cf >= r - 1e-12, 1)
    rows = np.take_along_axis(np.cumsum(ncs[order], 1), m[:, None], 1)[:, 0]
    return rows.mean(), (m + 1).mean()


for kind in kinds:
    te, tr = names.index(f"test_{kind}"), names.index(f"train_{kind}")
    common = EmpTail(hist[0, tr, :5].sum(0))
    emp_key = EmpTail(hist[1, tr, :5].sum(0)); emp_q = EmpTail(hist[3, tr, :5].sum(0))
    mtr = sid == tr
    rel = rank[mtr] < 100
    rowsK = rel.sum(0) * nc
    cnt = np.stack([(pe[0, ti][mtr] * rel).sum(0) for ti in range(len(TS))]).astype(np.float64)
    q16k = D["q16_key"].astype(np.float64); q16q = D[f"q16_qmetric_{kind}"].astype(np.float64)
    laws = {"normal": Law("normal"), "common": Law("common", base=common),
            "mix_key": Law("mix", nu16=q16k), "mix_key_emp": Law("mix", base=emp_key, nu16=q16k),
            "mix_qmetric": Law("mix", nu16=q16q), "mix_qmetric_emp": Law("mix", base=emp_q, nu16=q16q),
            "scale_fit": Law("scale", base=common, a_c=fit_scale(common, cnt, rowsK)),
            "nonpar_fit": Law("nonpar", base=common, cl_logsf=fit_nonpar(common, cnt, rowsK))}
    # psi of the order from the training queries at recall 0.95
    Ntr = found_matrix(assign, qs[f"train_{kind}"][1], K)
    psi = min((at(*curves(MU[mtr] + p * SD[mtr], nc, Ntr)[:2], 0.95)[0], p) for p in PSIS)[1]
    theta_tr = {}
    for role, si in (("train", tr), ("test", te)):
        m = sid == si
        mu, sg, top = MU[m], np.maximum(SD[m], 1e-9), TOP[m]
        Nc = found_matrix(assign, qs[f"{role}_{kind}"][1], K)
        nq = len(mu)
        order = np.argsort(-(mu + psi * sg), axis=1, kind="stable")
        found = np.take_along_axis(Nc, order, 1)
        cumrows = np.cumsum(nc[order], 1)[:, :J]
        cumfound = np.cumsum(found, 1)[:, :J]
        # running t^ after j = 1..J clusters
        that = np.empty((nq, J)); T10 = np.full((nq, 10), -np.inf)
        ar = np.arange(nq)
        for j in range(J):
            T10 = np.partition(np.concatenate([T10, top[ar, order[:, j]]], 1), 10, axis=1)[:, 10:]
            that[:, j] = T10.min(1)
        # realised rows above t^ in unread clusters (capped at 10 a cluster)
        above = np.zeros((nq, J))
        rd = np.zeros((nq, K), bool)
        for j in range(J):
            rd[ar, order[:, j]] = True
            if j % 1 == 0:
                above[:, j] = ((top >= that[:, j][:, None, None]).sum(2) * ~rd).sum(1)
        unread_nb = K_ANS - cumfound
        if role == "train":
            # 'stopfit': the rate of rows above t^ per row of the clusters still unread, by zeta_c(t^), over the
            # training queries' steps (every step to 50, then every 10th); a law fitted to the stop's own situation
            zb = np.arange(0, 14, 0.1)
            rows_b = np.zeros(len(zb)); n_b = np.zeros(len(zb))
            rdt = np.zeros((nq, K), bool)
            for j in range(J):
                rdt[ar, order[:, j]] = True
                if j >= 50 and j % 10:
                    continue
                z = (that[:, j][:, None] - mu) / sg
                real = (top >= that[:, j][:, None, None]).sum(2)
                ok = (~rdt) & (z >= 0)
                b = np.clip((z[ok] / 0.1).astype(np.int64), 0, len(zb) - 1)
                rows_b += np.bincount(b, weights=real[ok], minlength=len(zb))
                n_b += np.bincount(b, weights=np.broadcast_to(nc[None, :], z.shape)[ok], minlength=len(zb))
            laws["stopfit"] = TabLaw(zb, rows_b, n_b)
        # the laws' calibration per unread cluster, as the stop sees it: after j = 5, 10, 20, 40 clusters, every unread
        # cluster binned by zeta_c(t^); realised rows above t^ (capped at 10) against each law's n_c F-bar_c (test only)
        if role == "test":
            zrows = []
            for j in (4, 9, 19, 39):
                rdj = np.zeros((nq, K), bool)
                np.put_along_axis(rdj, order[:, :j + 1], True, 1)
                z = (that[:, j][:, None] - mu) / sg
                real = (top >= that[:, j][:, None, None]).sum(2)
                for lname in ("normal", "common", "mix_key", "scale_fit", "nonpar_fit", "stopfit"):
                    pred = np.exp(laws[lname].logsf(z)) * nc[None, :]
                    for lo, hi in ((1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 8), (8, 99)):
                        mm = (~rdj) & (z >= lo) & (z < hi)
                        if mm.sum() == 0:
                            continue
                        zrows.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, step=j + 1, law=lname,
                                          zeta_lo=lo, zeta_hi=hi, clusters=int(mm.sum()),
                                          pred=float(pred[mm].sum()), real=float(real[mm].sum())))
            with open(f"{HERE}/out/zcal_{name}_{kind}_pc{pc}_s{seed}.csv", "w", newline="") as fh:
                w = csv.DictWriter(fh, list(zrows[0])); w.writeheader(); w.writerows(zrows)
        # fixed count and oracle stops for this order (test only)
        if role == "test":
            rw, rec = np.concatenate([[0], cumrows.mean(0)]), np.concatenate([[0], cumfound.mean(0) / K_ANS])
            for r in RECALLS:
                x, cl_ = at(np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)]),
                            np.concatenate([[0], np.cumsum(found, 1).mean(0) / K_ANS]), r)
                out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, psi=psi, stop="fixed count", law="",
                                recall=r, rows=x, clusters=cl_, centres=K))
                x, cl_ = qstop(order, found, nc, r)
                out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, psi=psi, stop="per-query oracle (LP)",
                                law="", recall=r, rows=x, clusters=cl_, centres=K))
                x, cl_ = qstop_each(order, found, nc, r)
                out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, psi=psi, stop="each query >= r",
                                law="", recall=r, rows=x, clusters=cl_, centres=K))
        # the built stop, idealised (every unread cluster priced): stop when no unread cluster has mu_c + psi sig_c >= t^,
        # i.e. when min over unread of zeta_c(t^) >= psi; carried on the same theta grid as exp(-min zeta)
        mz = np.zeros((nq, J))
        rd2 = np.zeros((nq, K), bool)
        for j in range(J):
            rd2[ar, order[:, j]] = True
            z = (that[:, j][:, None] - mu) / sg
            z[rd2] = np.inf
            mz[:, j] = z.min(1)
        for ln_, law in list(laws.items()) + [("oracle_pairs", None), ("built_psi", None)]:
            if ln_ == "oracle_pairs":          # a perfect within-cluster law: the realised rows above t^ in unread clusters
                Mh = above.copy()
            elif ln_ == "built_psi":
                Mh = np.exp(-np.minimum(mz, 700))
            # M^_j, non-increasing in j; recomputed fully where t^ changed, else the newly read cluster subtracted
            rd = np.zeros((nq, K), bool)
            cur = np.zeros(nq); tprev = np.full(nq, np.nan)
            if law is not None:
                Mh = np.zeros((nq, J))
            for j in (range(J) if law is not None else []):
                rd[ar, order[:, j]] = True
                t = that[:, j]
                ch = ~(t == tprev)
                if ch.any():
                    z = (t[ch][:, None] - mu[ch]) / sg[ch]
                    lf = law.logsf(z) + lnc[None, :]
                    lf[rd[ch]] = -np.inf
                    mx = np.maximum(lf.max(1), -700)
                    cur[ch] = np.exp(mx) * np.exp(lf - mx[:, None]).sum(1)
                nch = ~ch
                if nch.any():
                    cj = order[nch, j]
                    z = ((t[nch] - mu[nch, cj]) / sg[nch, cj])[:, None]
                    cur[nch] = np.maximum(cur[nch] - np.exp(law.logsf(z, cols=cj[:, None])[:, 0] + lnc[cj]), 0)
                Mh[:, j] = cur; tprev = t
            # stop at the first j (1-based) with M^ <= theta; at J if never
            res = []
            for th in THETAS:
                js = np.minimum((Mh > th).sum(1), J - 1)
                res.append((cumrows[ar, js].mean(), cumfound[ar, js].mean() / K_ANS, js.mean() + 1,
                            (cumfound[ar, js] / K_ANS)))
            rws = np.array([x[0] for x in res]); recs = np.array([x[1] for x in res])
            if role == "train":
                for r in RECALLS:
                    ok = np.nonzero(recs >= r)[0]
                    theta_tr[(ln_, r)] = THETAS[ok[-1]] if len(ok) else THETAS[0]
                continue
            for r in RECALLS:
                x = at_xy(rws, recs, r)
                o_ = np.argsort(rws)
                cl_ = float(np.interp(x, rws[o_], np.array([z[2] for z in res])[o_])) if not np.isnan(x) else np.nan
                # share of queries below r at the theta that gives mean recall r (nearest grid point above)
                ok = np.nonzero(recs >= r)[0]
                below = float((res[ok[-1]][3] < r - 1e-9).mean()) if len(ok) else np.nan
                th = theta_tr.get((ln_, r), np.nan)
                js = np.minimum((Mh > th).sum(1), J - 1)
                out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, psi=psi, stop="expected unread", law=ln_,
                                recall=r, rows=x, clusters=cl_, centres=K, share_queries_below_r=below,
                                theta_from_train=th, delivered_recall=cumfound[ar, js].mean() / K_ANS,
                                delivered_rows=cumrows[ar, js].mean()))
            # calibration by decile of M^ over (query, step) pairs with 0.01 <= M^ <= 10
            sel = (Mh >= 0.01) & (Mh <= 10)
            pm, ra, ru = Mh[sel], above[sel], unread_nb[sel]
            if len(pm) > 100 and ln_ != "built_psi":
                qe = np.quantile(pm, np.linspace(0, 1, 11))
                b = np.clip(np.searchsorted(qe, pm, side="right") - 1, 0, 9)
                for d in range(10):
                    mm = b == d
                    u = ru[mm]
                    cal.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, law=ln_, decile=d + 1, pairs=int(mm.sum()),
                                    pred=float(pm[mm].mean()), real_rows_above=float(ra[mm].mean()),
                                    real_unread_nb=float(u.mean()), var_unread_nb=float(u.var()),
                                    dispersion=float(u.var() / max(u.mean(), 1e-9)),
                                    p_zero=float((u == 0).mean()), poisson_p_zero=float(np.exp(-pm[mm]).mean())))
            log(kind, role, ln_, "done")

with open(f"{HERE}/out/stops_{name}_pc{pc}_s{seed}.csv", "w", newline="") as fh:
    keys = []
    for r in out:
        for k in r:
            if k not in keys:
                keys.append(k)
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(out)
with open(f"{HERE}/out/calib_{name}_pc{pc}_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(cal[0])); w.writeheader(); w.writerows(cal)
log("written")
