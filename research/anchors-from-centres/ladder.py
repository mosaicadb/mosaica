# Phase 2b (PLAN.md, REPORT.md "What next"): do the rows the support table decides in the first pass save per-row reads,
# and do the anchors' gains hold when q.mhat is not computed exactly?
# usage: python3 -I ladder.py DS FIT_DIR_NAME [--nq PER_KIND] [--kinds image] [--sets REGEX] [--nqc N] [--G 12]
# Needs FIT_DIR/anchors.npz (covering.py). Writes FIT_DIR/ladder.json, and caches the local bases in FIT_DIR/basis_G<G>.npz.
#
# Counted, nothing timed. Per query (unit) and threshold t (the k-NN thresholds at k = 10 and 100):
#
# 1. The first pass, as counted.py: each row's bounds from its key, by the centre alone (arm "none") or intersected with
#    the support table of the query's nearest anchor (arm S for each anchor set S), exact arithmetic in f64.
#    Also "#qi8" arms: the query quantised to int8 with one scale, so q.mhat is known only to within e = |q - q8|, and
#    every bound takes its worst case over the interval (the closed form of counted.py's centre-code arms); beta is the
#    chosen anchor's exact q.p (one dot product).
#
# 2. The per-row read: the block ladder of research/sublinear/ladder.py. Exact local PCA coordinates of the residual
#    r = x - m_c (m_c the cluster's mean; G bases, one per group of clusters, from k-means of the centre directions) in
#    dyadic blocks E, the unread blocks bounded by the products of block norms, with the better of alpha = q.m/|m|^2 and
#    alpha = 0 (q.x = q.m + alpha m.r + (q - alpha m).r). A row's level is the number of blocks read before it is decided:
#    the row's own m.r and block norms are free, as in the sublinear study, and coordinates stand in for bytes. Every
#    row the first pass leaves undecided goes to the ladder; so an arm's cost is its undecided rows and the coordinates
#    they read. "ladder only" is every row through the ladder with no first pass.
#
# 3. The centres read in blocks (first nqc queries of each kind): q.mhat from the centres' coordinates in a global PCA
#    basis of the centre directions, in dyadic blocks EC, the unread rest bounded by block norms; the interval after
#    level j is intersected with the earlier ones. For each row, the first level at which its first-pass decision
#    equals the exact centre's; for each cluster the largest of its rows' levels. The cost is the centre coordinates read
#    a query, for arms "none" and every centre, against K n for exact centres.
#
# Every bound (first pass and ladder) is checked against the exact score (f32 products of the f16 rows).
import argparse
import json
import os
import re
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

KS = [10, 100]
TOL = 1e-5
SLACK = 2e-4  # the ladder's f32 arithmetic (research/sublinear/ladder.py)
CH = 32768


def blocks(n):
    """Dyadic block ends 0, 1, 2, 4, ..., n: one coordinate, then doubling (n = 512: ten blocks)."""
    return [0] + [e for e in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024) if e < n] + [n]


def basis(fd, X, rows, assign, cent, G, seed):
    path = os.path.join(fd, f"basis_G{G}.npz")
    if os.path.exists(path):
        d = np.load(path)
        return d["Mean"], d["grp"], d["V"]
    t0 = time.time()
    K, n = cent.shape
    S = np.zeros((K, n))
    cnt = np.bincount(assign, minlength=K).astype(np.float64)
    for s, B in C.chunks(X, rows):
        np.add.at(S, assign[s:s + len(B)], B.astype(np.float64))
    Mean = S / np.maximum(cnt, 1)[:, None]
    g_cent = C.skmeans(cent, G, seed)
    grp = (cent @ g_cent.T).argmax(1).astype(np.int32)
    Cov = np.zeros((G, n, n))
    for s, B in C.chunks(X, rows):
        cl = assign[s:s + len(B)]
        R = B - Mean[cl].astype(np.float32)
        g = grp[cl]
        for gg in np.unique(g):
            Rg = R[g == gg]
            Cov[gg] += (Rg.T @ Rg).astype(np.float64)
    V = np.empty((G, n, n), np.float32)
    for gg in range(G):
        _, v = np.linalg.eigh(Cov[gg])
        V[gg] = v[:, ::-1]
    np.savez(path, Mean=Mean, grp=grp, V=V)
    print(f"bases: {G} groups in {time.time() - t0:.0f} s", flush=True)
    return Mean, grp, V


def worst(c, e, a, rt, rho, R):
    """Upper and lower ends of (u.mhat) a +- sqrt(rho^2 - (u.mhat)^2) rt over u.mhat in [c - e, c + e] (|u| = rho)."""
    lo_, hi_ = np.maximum(c - e, -rho), np.minimum(c + e, rho)
    cu, cl_ = np.clip(rho * a / R, lo_, hi_), np.clip(-rho * a / R, lo_, hi_)
    U = cu * a + np.sqrt(np.maximum(rho * rho - cu * cu, 0)) * rt
    L = cl_ * a - np.sqrt(np.maximum(rho * rho - cl_ * cl_, 0)) * rt
    return U, L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ds")
    ap.add_argument("fit")
    ap.add_argument("--nq", type=int, default=200, help="queries per kind")
    ap.add_argument("--kinds", default="image")
    ap.add_argument("--sets", default="^snapped-1024$", help="anchor sets besides every centre")
    ap.add_argument("--nqc", type=int, default=50, help="queries per kind for the centres read in blocks")
    ap.add_argument("--G", type=int, default=12)
    a = ap.parse_args()
    t0 = time.time()
    fd = os.path.join(C.ds_dir(a.ds), a.fit)
    meta = json.load(open(os.path.join(fd, "meta.json")))
    size_ix = [s["name"] for s in C.sizes(a.ds)].index(meta["size"])
    X = C.corpus(a.ds)
    rows = C.rows_of(a.ds, size_ix)
    N = len(rows)
    cent = np.load(os.path.join(fd, "centres.npy"))
    K, n = cent.shape
    assign = np.load(os.path.join(fd, "assign.npy"))
    ahat = np.load(os.path.join(fd, "ahat.npy"))
    alo = np.full(K, np.inf)
    ahi = np.full(K, -np.inf)
    np.minimum.at(alo, assign, ahat)
    np.maximum.at(ahi, assign, ahat)
    anchors = dict(np.load(os.path.join(fd, "anchors.npz")))
    names = [nm for nm in anchors if re.search(a.sets, nm)] + [f"centres-{K}"]

    Q, kinds = C.queries(a.ds)
    kinds = np.array([str(k) for k in kinds])
    want = a.kinds.split(",")
    pick = np.concatenate([np.flatnonzero(kinds == k)[:a.nq] for k in want])
    Q, kinds = Q[pick], kinds[pick]
    nq = len(Q)
    cpick = np.concatenate([np.flatnonzero(kinds == k)[:a.nqc] for k in want])
    incq = np.zeros(nq, bool)
    incq[cpick] = True

    # each query's anchor per set, and the table rows of the chosen anchors only
    choice = {}
    need = []
    for nm in names:
        bet = Q @ anchors[nm].T
        bj = bet.argmax(1)
        choice[nm] = (bj, bet[np.arange(nq), bj])
        for j in np.unique(bj):
            need.append((nm, int(j)))
    need = sorted(set(need))
    nidx = {k: i for i, k in enumerate(need)}
    P = np.stack([anchors[nm][j] for nm, j in need])
    hi = np.full((len(P), K), -np.inf)
    lo = np.full((len(P), K), np.inf)
    P32 = P.astype(np.float32)
    Q32 = Q.astype(np.float32)
    TOP = max(KS) + 1
    top = np.full((nq, TOP), -np.inf, np.float32)
    R2 = 0.0
    for s, B in C.chunks(X, rows):
        R2 = max(R2, float(np.einsum("ij,ij->i", B.astype(np.float64), B.astype(np.float64)).max()))
        cand = np.concatenate([top, Q32 @ B.T], axis=1)
        top = -np.partition(-cand, TOP - 1, axis=1)[:, :TOP]
        V = P32 @ B.T
        ca = assign[s:s + len(B)]
        o = np.argsort(ca, kind="stable")
        u, st = np.unique(ca[o], return_index=True)
        V = V[:, o]
        hi[:, u] = np.maximum(hi[:, u], np.maximum.reduceat(V, st, axis=1))
        lo[:, u] = np.minimum(lo[:, u], np.minimum.reduceat(V, st, axis=1))
    hi += 2e-6
    lo -= 2e-6
    R = np.sqrt(R2) * (1 + 1e-7)
    top = -np.sort(-top, axis=1).astype(np.float64)
    ts = np.stack([(top[:, k - 1] + top[:, k]) / 2 for k in KS], axis=1)  # between the k-th and (k+1)-th score
    print(f"{meta['size']} K {K}: thresholds and {len(P)} table rows in {time.time() - t0:.0f} s", flush=True)

    Mean, grp, Vb = basis(fd, X, rows, assign, cent, a.G, 1)
    E = blocks(n)
    NB = len(E) - 1
    Eidx = np.array(E)
    Mean32 = Mean.astype(np.float32)
    mn2 = (Mean * Mean).sum(1)
    Mu = np.stack([Mean[c] @ Vb[grp[c]] for c in range(K)]).astype(np.float32)  # K x n
    Mu2 = np.add.reduceat(Mu * Mu, E[:-1], axis=1)
    Qg = np.einsum("gij,qi->gqj", Vb, Q32)  # G x nq x n
    QM = Q @ Mean.T  # nq x K
    QG2 = np.empty((nq, K, NB), np.float32)
    QMU = np.empty((nq, K, NB), np.float32)
    for qi in range(nq):
        qg = Qg[grp, qi]  # K x n: the query in each cluster's group basis
        QG2[qi] = np.add.reduceat(qg * qg, E[:-1], axis=1)
        QMU[qi] = np.add.reduceat(qg * Mu, E[:-1], axis=1)

    # per query, the first pass's constants
    c1q, sq = C.split(Q, cent)  # nq x K
    q8s = np.abs(Q).max(1, keepdims=True) / 127
    e8 = np.linalg.norm(Q - np.round(Q / q8s) * q8s, axis=1) * (1 + 1e-9) + 1e-12  # |q - q8|, so |q.mhat - q8.mhat| <= e8
    tab = {}
    for nm in names:
        bj, bet = choice[nm]
        per = []
        for qi in range(nq):
            beta = bet[qi]
            sg = 1.0 if beta >= 0 else -1.0
            p = sg * anchors[nm][bj[qi]]
            r = nidx[(nm, int(bj[qi]))]
            hp = hi[r] if sg > 0 else -lo[r]
            lp = lo[r] if sg > 0 else -hi[r]
            qp = Q[qi] - abs(beta) * p
            c1p, sp = C.split(qp[None, :], cent)
            pm = cent @ p
            per.append(dict(bp=abs(beta), hp=hp, lp=lp, c1p=c1p[0], sp=sp[0], pm=pm, rho=float(np.linalg.norm(qp)),
                            theta=float(np.degrees(np.arccos(min(1.0, abs(beta)))))))
        tab[nm] = per

    # the centres in blocks: a global PCA basis of the centre directions
    _, W = np.linalg.eigh(cent.T @ cent)
    W = W[:, ::-1]
    Y = cent @ W  # K x n
    EC = [0, 8, 16, 32, 64, 128, 256, n] if n > 256 else [0, 8, 16, 32, 64, n]
    JB = len(EC) - 1
    Yn = np.sqrt(np.add.reduceat(Y * Y, EC[:-1], axis=1))  # K x JB
    cint = {}
    for qi in np.flatnonzero(incq):
        u = Q[qi] @ W
        pb = np.add.reduceat(Y * u, EC[:-1], axis=1)  # K x JB: exact block contributions
        un = np.sqrt(np.add.reduceat(u * u, EC[:-1]))
        lo_j, hi_j = np.full(K, -1.0), np.full(K, 1.0)
        ivs = []
        for j in range(JB + 1):
            part = pb[:, :j].sum(1)
            T = (Yn[:, j:] * un[j:]).sum(1) * (1 + 1e-9) + 1e-12 * (j < JB)
            lo_j, hi_j = np.maximum(lo_j, part - T), np.minimum(hi_j, part + T)
            ivs.append(((lo_j + hi_j) / 2, (hi_j - lo_j) / 2))
        cint[qi] = ivs

    farms = ["none", "none#qi8"] + names + [f"centres-{K}#qi8"]
    nT = len(KS)
    und = np.zeros((len(farms), nq, nT))
    lcoord = np.zeros((len(farms), nq, nT))
    ladder_all = np.zeros((nq, nT))
    viol_first = np.zeros(len(farms), np.int64)
    viol_ladder = 0
    checks = 0
    carms = ["none", f"centres-{K}"]
    jc = {(arm, qi): np.zeros((nT, K), np.int64) for arm in carms for qi in np.flatnonzero(incq)}
    viol_c = 0

    for s, B in C.chunks(X, rows, CH):
        M_ = len(B)
        cl = assign[s:s + M_]
        av = ahat[s:s + M_]
        rt = np.sqrt(np.maximum(R * R - av * av, 0))
        S = (B @ Q32.T)  # M x nq
        g = grp[cl]
        Rr = B - Mean32[cl]
        b = np.einsum("ij,ij->i", B.astype(np.float64), Mean[cl]) - mn2[cl]  # m.r
        Z = np.empty_like(Rr)
        Cq = np.empty((nq, M_, NB), np.float32)
        for gg in np.unique(g):
            mg = np.flatnonzero(g == gg)
            Zg = Rr[mg] @ Vb[gg]
            Z[mg] = Zg
            for bi in range(NB):
                Cq[:, mg, bi] = (Zg[:, E[bi]:E[bi + 1]] @ Qg[gg][:, E[bi]:E[bi + 1]].T).T
        del Rr
        Rn = np.sqrt(np.add.reduceat(Z * Z, E[:-1], axis=1))
        Mrb = np.add.reduceat(Z * Mu[cl], E[:-1], axis=1)
        del Z
        for qi in range(nq):
            sc = S[:, qi].astype(np.float64)
            # the ladder
            qg2, qmu = QG2[qi], QMU[qi]
            U = np.full((M_, NB + 1), np.inf, np.float32)
            L = np.full((M_, NB + 1), -np.inf, np.float32)
            for al in (QM[qi] / mn2, np.zeros(K)):
                D = Cq[qi] - (al[cl, None] * Mrb).astype(np.float32)
                base = QM[qi][cl] + al[cl] * b
                dn = np.sqrt(np.maximum(0, qg2 - 2 * al[:, None] * qmu + al[:, None] ** 2 * Mu2)).astype(np.float32)
                Ec = np.concatenate([base[:, None], base[:, None] + np.cumsum(D, 1)], 1)
                T = np.concatenate([np.cumsum((dn[cl] * Rn)[:, ::-1], 1)[:, ::-1], np.zeros((M_, 1), np.float32)], 1) + SLACK
                U = np.minimum(U, Ec + T)
                L = np.maximum(L, Ec - T)
            viol_ladder += int(((sc[:, None] > U + TOL) | (sc[:, None] < L - TOL)).sum())
            checks += U.size
            U = np.minimum.accumulate(U, 1)
            L = np.maximum.accumulate(L, 1)
            lev = np.empty((nT, M_), np.int64)
            for ti, t in enumerate(ts[qi]):
                lev[ti] = ((L < t) & (U >= t)).sum(1)
            cost = Eidx[np.minimum(lev, NB)]  # coordinates a row reads before it is decided
            for ti in range(nT):
                ladder_all[qi, ti] += cost[ti].sum()

            # the first pass
            U1, L1 = c1q[qi][cl] * av + sq[qi][cl] * rt, c1q[qi][cl] * av - sq[qi][cl] * rt
            fb = {"none": (U1, L1)}
            U1i, L1i = worst(c1q[qi][cl], e8[qi], av, rt, 1.0, R)
            fb["none#qi8"] = (U1i, L1i)
            for nm in names:
                d = tab[nm][qi]
                U2 = d["bp"] * d["hp"][cl] + d["c1p"][cl] * av + d["sp"][cl] * rt
                L2 = d["bp"] * d["lp"][cl] + d["c1p"][cl] * av - d["sp"][cl] * rt
                fb[nm] = (np.minimum(U1, U2), np.maximum(L1, L2))
                if nm == f"centres-{K}":
                    r0 = c1q[qi] - d["bp"] * d["pm"]
                    U2i, L2i = worst(r0[cl], e8[qi], av, rt, d["rho"], R)
                    U2i, L2i = U2i + d["bp"] * d["hp"][cl], L2i + d["bp"] * d["lp"][cl]
                    fb[f"centres-{K}#qi8"] = (np.minimum(U1i, U2i), np.maximum(L1i, L2i))
            for ai, arm in enumerate(farms):
                Uf, Lf = fb[arm]
                viol_first[ai] += int(np.sum(sc > Uf + TOL) + np.sum(sc < Lf - TOL))
                for ti, t in enumerate(ts[qi]):
                    u = (Uf >= t) & (Lf < t)
                    und[ai, qi, ti] += u.sum()
                    lcoord[ai, qi, ti] += cost[ti][u].sum()

            # the centres in blocks
            if incq[qi]:
                for arm in carms:
                    Ue, Le = fb[arm]
                    stat_e = [(Ue < t).astype(np.int8) - (Le >= t).astype(np.int8) for t in ts[qi]]
                    first = np.full((nT, M_), JB, np.int64)
                    for j in range(JB - 1, -1, -1):
                        c, e = cint[qi][j]
                        Uj, Lj = worst(c[cl], e[cl], av, rt, 1.0, R)
                        if arm != "none":
                            d = tab[arm][qi]
                            U2j, L2j = worst((c - d["bp"] * d["pm"])[cl], e[cl], av, rt, d["rho"], R)
                            Uj = np.minimum(Uj, U2j + d["bp"] * d["hp"][cl])
                            Lj = np.maximum(Lj, L2j + d["bp"] * d["lp"][cl])
                        viol_c += int(np.sum(sc > Uj + TOL) + np.sum(sc < Lj - TOL))
                        for ti, t in enumerate(ts[qi]):
                            same = ((Uj < t).astype(np.int8) - (Lj >= t).astype(np.int8)) == stat_e[ti]
                            first[ti][same] = j  # levels are nested, so the last j written is the first that agrees
                    for ti in range(nT):
                        np.maximum.at(jc[(arm, qi)][ti], cl, first[ti])
        print(f"rows {s + M_:,}/{N:,}: {time.time() - t0:.0f} s; violations first {int(viol_first.sum())}, "
              f"ladder {viol_ladder}, centres {viol_c}", flush=True)

    ECa = np.array(EC)
    summ = dict(meta=meta, N=int(N), K=K, n=n, E=E, EC=EC, G=a.G, thresholds=[f"k{k}" for k in KS], nq_per_kind=a.nq,
                nqc_per_kind=a.nqc, violations=dict(first=dict(zip(farms, viol_first.tolist())), ladder=viol_ladder,
                                                     ladder_checks=checks, centres=viol_c), kinds={})
    for k in sorted(set(kinds)):
        m = kinds == k
        r = dict(ladder_only_coords_per_row=(ladder_all[m].mean(0) / N).round(4).tolist(), arms={})
        for ai, arm in enumerate(farms):
            r["arms"][arm] = dict(undecided=(und[ai, m].mean(0) / N).round(6).tolist(),
                                  coords_per_row=(lcoord[ai, m].mean(0) / N).round(4).tolist(),
                                  coords_vs_none=(1 - lcoord[ai, m].mean(0) / np.maximum(lcoord[0, m].mean(0), 1e-12)).round(4).tolist())
            if arm in tab:
                r["arms"][arm]["theta_median"] = round(float(np.median([tab[arm][qi]["theta"] for qi in np.flatnonzero(m)])), 3)
        mc = [qi for qi in np.flatnonzero(m) if incq[qi]]
        if mc:
            r["centres_in_blocks"] = {
                arm: dict(coords_per_query=np.mean([ECa[jc[(arm, qi)]].sum(1) for qi in mc], axis=0).round(1).tolist(),
                          share_of_exact=(np.mean([ECa[jc[(arm, qi)]].sum(1) for qi in mc], axis=0) / (K * n)).round(4).tolist(),
                          clusters_needing_exact=np.mean([(jc[(arm, qi)] == JB).mean(1) for qi in mc], axis=0).round(4).tolist(),
                          clusters_needing_none=np.mean([(jc[(arm, qi)] == 0).mean(1) for qi in mc], axis=0).round(4).tolist())
                for arm in carms}
        summ["kinds"][k] = r
    summ["secs"] = round(time.time() - t0)
    C.save_json(os.path.join(fd, "ladder.json"), summ)
    print(json.dumps(summ["violations"]))
    print(json.dumps(summ["kinds"], indent=1))


if __name__ == "__main__":
    main()
