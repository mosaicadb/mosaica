# Phases 1 and 2 (PLAN.md): what the support table decides beyond the centre's own bound, counted, per anchor set.
# usage: python3 -I counted.py DS FIT_DIR_NAME [--nq PER_KIND] [--sets REGEX] [--q8 REGEX]
# Needs FIT_DIR/anchors.npz from covering.py. Writes FIT_DIR/counted.json (summary) and counted.npz (per query).
#
# For each query q (unit) and each row x with key a = x.mhat of its cluster c, the bounds as built
# (chapter 1, Lemma 1.7.2; crates/liminal/src/v2/q.rs, cut_params2 / sorted_range2), exact arithmetic in f64:
#   centre:  q.x <= (q.mhat) a + |q_m| sqrt(R^2 - a^2)        and the matching lower bound
#   table:   q.x <= beta hi_c + (q_perp.mhat) a + |(q_perp)_m| sqrt(R^2 - a^2), beta = q.p for the nearest anchor p
# taken together per row (the index intersects them per key value). Against a threshold t a row is out when its upper
# bound is below t, in when its lower bound is at least t, and undecided otherwise. t: the k-NN thresholds at k = 10
# and 100 and the threshold queries' at shares 1e-4 and 1e-2, each the midpoint between the k-th and (k+1)-th score.
# Every bound is checked against the row's score (f32 products of the f16 rows; tolerance 1e-5).
#
# Arm "none" is the centre's bound alone (A = 0). An anchor set S gives arm S; with --q8, also "S@q8": the table
# stored as 8-bit deficits D = cap_c(p) - hi_c(p), rounded down on a grid of w_c(p) / 255, w_c(p) = cap_c(p) +
# cap_c(-p) (the band's width along p), so the recovered hi is never below the true one (and lo likewise); and
# "S@abs8": hi rounded up and lo down on a fixed grid of 2 / 255 over [-1, 1].
#
# Per (query, cluster) the decomposition of PLAN.md is also recorded at the cluster level, for the clusters the centre's
# bound leaves open at t_k10: the gain Delta = B1 - B2 of the table's maximum over the centre's, the deficit D along
# the anchor, the splitting loss L and its bound sin(theta) w_c(q_perp direction).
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
SHARES = [1e-4, 1e-2]
TOL = 1e-5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ds")
    ap.add_argument("fit")
    ap.add_argument("--nq", type=int, default=200, help="queries per kind")
    ap.add_argument("--sets", default=".*")
    ap.add_argument("--q8", default="^$")
    ap.add_argument("--batch", type=int, default=0)
    ap.add_argument("--kinds", default="", help="only these query kinds (comma-separated)")
    ap.add_argument("--cbits", default="", help="centre code widths, e.g. 8,4: q.mhat known only to an interval")
    a = ap.parse_args()
    t0 = time.time()
    fd = os.path.join(C.ds_dir(a.ds), a.fit)
    meta = json.load(open(os.path.join(fd, "meta.json")))
    size_ix = [s["name"] for s in C.sizes(a.ds)].index(meta["size"])
    X = C.corpus(a.ds)
    rows = C.rows_of(a.ds, size_ix)
    N = len(rows)
    cent = np.load(os.path.join(fd, "centres.npy"))
    K = len(cent)
    assign = np.load(os.path.join(fd, "assign.npy"))
    ahat = np.load(os.path.join(fd, "ahat.npy"))
    order = np.argsort(assign, kind="stable")
    cl = assign[order]
    starts = np.searchsorted(cl, np.arange(K))
    a_s = ahat[order]
    alo, ahi = np.minimum.reduceat(a_s, starts), np.maximum.reduceat(a_s, starts)
    anchors = dict(np.load(os.path.join(fd, "anchors.npz")))
    names = [n for n in anchors if re.search(a.sets, n)]
    q8 = [n for n in names if re.search(a.q8, n)]
    allP = np.concatenate([anchors[n] for n in names])
    offs = np.cumsum([0] + [len(anchors[n]) for n in names])

    # R, and the support table of every anchor (hi, lo: A_total x K), in one pass over the rows
    R2 = 0.0
    hi = np.full((len(allP), K), -np.inf)
    lo = np.full((len(allP), K), np.inf)
    P32 = allP.astype(np.float32)
    step = max(4096, min(C.CHUNK, int(6e8 / 4 / max(1, len(allP)))))
    for s, B in C.chunks(X, rows, step):
        R2 = max(R2, float(np.einsum("ij,ij->i", B.astype(np.float64), B.astype(np.float64)).max()))
        V = P32 @ B.T  # A x m
        ca = assign[s:s + len(B)]
        o = np.argsort(ca, kind="stable")
        u, st = np.unique(ca[o], return_index=True)
        V = V[:, o]
        hi[:, u] = np.maximum(hi[:, u], np.maximum.reduceat(V, st, axis=1))
        lo[:, u] = np.minimum(lo[:, u], np.minimum.reduceat(V, st, axis=1))
    R = np.sqrt(R2) * (1 + 1e-7)
    # the f32 products carry error; widen by a margin far above it (the check below would catch a miss)
    hi += 2e-6
    lo -= 2e-6
    print(f"{meta['size']} K {K}: table of {len(allP)} anchors in {time.time() - t0:.0f} s; R {R:.6f}", flush=True)
    rt = np.sqrt(np.maximum(R * R - a_s * a_s, 0))

    Q, kinds = C.queries(a.ds)
    kinds = np.array([str(k) for k in kinds])
    want = sorted(set(kinds)) if not a.kinds else a.kinds.split(",")
    pick = np.concatenate([np.flatnonzero(kinds == k)[:a.nq] for k in want])
    Q, kinds = Q[pick], kinds[pick]
    nq = len(Q)
    tnames = [f"k{k}" for k in KS] + [f"share{s:g}" for s in SHARES]
    tk = [k for k in KS] + [max(1, round(s * N)) for s in SHARES]
    arms = ["none"] + names + [f"{n}@q8" for n in q8] + [f"{n}@abs8" for n in q8]
    # quantised centres: each centre direction coded to b bits a coordinate with one scale; |q.mhat - q.mq| <= |mhat - mq|
    # for a unit q, so q.mhat lies in an interval and every bound takes its worst case over it
    cq = {}
    for b in [int(x) for x in a.cbits.split(",") if x]:
        sc_ = np.abs(cent).max(axis=1, keepdims=True) / (2 ** (b - 1) - 1)
        mq = np.round(cent / sc_) * sc_
        cq[b] = (mq, np.linalg.norm(cent - mq, axis=1) * (1 + 1e-9) + 1e-12)
        arms += [f"none#c{b}"] + [f"{n}#c{b}" for n in q8]
    und = np.zeros((len(arms), nq, len(tk)))
    opened = np.zeros((len(arms), nq, len(tk)))
    theta = np.full((len(arms), nq), np.nan)
    viol = np.zeros(len(arms), np.int64)
    dec = {n: {f: np.full(nq, np.nan) for f in ("gain_pos", "d_over_w", "slack_removed", "l_over_bound")} for n in names}
    batch = a.batch or max(1, int(1.5e9 / 4 / N))

    def capc(c1, s):
        return C.cap(c1, s, alo, ahi, R)

    for b0 in range(0, nq, batch):
        Qb = Q[b0:b0 + batch]
        Sb = np.empty((len(Qb), N), np.float32)
        Q32 = Qb.astype(np.float32)
        for s, B in C.chunks(X, rows):
            Sb[:, s:s + len(B)] = Q32 @ B.T
        for j, q in enumerate(Qb):
            qi = b0 + j
            sc = Sb[j][order]
            top = np.partition(-sc, [k for k in tk] + [k - 1 for k in tk])
            ts = np.array([(-top[k - 1] - top[k]) / 2 for k in tk])
            hc = np.maximum.reduceat(sc, starts)
            c1q, sq = C.split(q[None, :], cent)
            c1q, sq = c1q[0], sq[0]
            U1 = c1q[cl] * a_s + sq[cl] * rt
            L1 = c1q[cl] * a_s - sq[cl] * rt
            B1 = capc(c1q, sq)

            def record(ai, U, L):
                viol[ai] += int(np.sum(sc > U + TOL) + np.sum(sc < L - TOL))
                for ti, t in enumerate(ts):
                    out = U < t
                    inn = L >= t
                    u = ~out & ~inn
                    und[ai, qi, ti] = u.sum() / N
                    opened[ai, qi, ti] = np.count_nonzero(np.bincount(cl[~out], minlength=K)) / K

            record(0, U1, L1)
            qb = {}
            for b, (mq, e) in cq.items():
                c = mq @ q
                lo_, hi_ = np.maximum(c - e, -1)[cl], np.minimum(c + e, 1)[cl]
                cu, cl_ = np.clip(a_s / R, lo_, hi_), np.clip(-a_s / R, lo_, hi_)
                U1b = cu * a_s + np.sqrt(np.maximum(1 - cu * cu, 0)) * rt
                L1b = cl_ * a_s - np.sqrt(np.maximum(1 - cl_ * cl_, 0)) * rt
                qb[b] = (c, e, U1b, L1b)
                record(arms.index(f"none#c{b}"), U1b, L1b)
            for ni, n in enumerate(names):
                P = anchors[n]
                bet = P @ q
                bj = int(np.argmax(bet))  # the largest q.p, as Prep2::anc; a negative beta uses -p and lo
                beta = bet[bj]
                sg = 1.0 if beta >= 0 else -1.0
                p = sg * P[bj]
                bp = abs(beta)
                row = offs[ni] + bj
                h_p = hi[row] if sg > 0 else -lo[row]  # h_c(p)
                l_p = lo[row] if sg > 0 else -hi[row]  # -h_c(-p)
                qp = q - bp * p
                c1p_, sp_ = C.split(qp[None, :], cent)
                c1p_, sp_ = c1p_[0], sp_[0]
                variants = [(1 + ni, h_p, l_p)]
                if n in q8:
                    c1a, sa = C.split(p[None, :], cent)
                    capp, capm = capc(c1a[0], sa[0]), capc(-c1a[0], sa[0])
                    w = capp + capm
                    g = np.maximum(w, 1e-12) / 255
                    Dh = np.floor(np.maximum(capp - h_p, 0) / g) * g
                    Dl = np.floor(np.maximum(capm + l_p, 0) / g) * g
                    variants.append((len(names) + 1 + q8.index(n), capp - Dh, -(capm - Dl)))
                    gg = 2 / 255
                    variants.append((len(names) + 1 + len(q8) + q8.index(n), np.ceil((h_p + 1) / gg) * gg - 1,
                                     np.floor((l_p + 1) / gg) * gg - 1))
                if n in q8:
                    rho = np.linalg.norm(qp)
                    pm = C.split(p[None, :], cent)[0][0]
                    for b, (c, e, U1b, L1b) in qb.items():
                        r0 = (c - bp * pm)
                        lo_, hi_ = np.maximum(r0 - e, -rho)[cl], np.minimum(r0 + e, rho)[cl]
                        ru, rl = np.clip(rho * a_s / R, lo_, hi_), np.clip(-rho * a_s / R, lo_, hi_)
                        U2b = bp * h_p[cl] + ru * a_s + np.sqrt(np.maximum(rho * rho - ru * ru, 0)) * rt
                        L2b = bp * l_p[cl] + rl * a_s - np.sqrt(np.maximum(rho * rho - rl * rl, 0)) * rt
                        ai = arms.index(f"{n}#c{b}")
                        record(ai, np.minimum(U1b, U2b), np.maximum(L1b, L2b))
                        theta[ai, qi] = np.degrees(np.arccos(min(1.0, bp)))
                for ai, hp, lp in variants:
                    U2 = bp * hp[cl] + c1p_[cl] * a_s + sp_[cl] * rt
                    L2 = bp * lp[cl] + c1p_[cl] * a_s - sp_[cl] * rt
                    record(ai, np.minimum(U1, U2), np.maximum(L1, L2))
                    theta[ai, qi] = np.degrees(np.arccos(min(1.0, bp)))
                # the cluster-level decomposition, over the clusters the centre's bound leaves open at t_k10
                B2 = bp * h_p + capc(c1p_, sp_)
                live = B1 >= ts[0]
                if live.any():
                    c1a, sa = C.split(p[None, :], cent)
                    D = capc(c1a[0], sa[0]) - h_p
                    nperp = np.linalg.norm(qp)
                    if nperp > 0:
                        c1u, su = c1p_ / nperp, sp_ / nperp
                        w = capc(c1u, su) + capc(-c1u, su)
                    else:
                        w = np.zeros(K)
                    Lsplit = bp * capc(c1a[0], sa[0]) + capc(c1p_, sp_) - B1
                    gain = B1 - B2
                    slack = B1 - hc
                    dd = dec[n]
                    dd["gain_pos"][qi] = np.mean(gain[live] > 0)
                    dd["d_over_w"][qi] = np.median(D[live] / np.maximum(w[live], 1e-12))
                    dd["slack_removed"][qi] = np.median(np.maximum(gain[live], 0) / np.maximum(slack[live], 1e-12))
                    dd["l_over_bound"][qi] = np.max(Lsplit[live] - nperp * w[live])
        print(f"{min(b0 + batch, nq)}/{nq} queries, {time.time() - t0:.0f} s", flush=True)

    summ = dict(meta=meta, N=int(N), K=K, R=R, nq_per_kind=a.nq, thresholds=tnames, violations={}, arms={})
    for ai, arm in enumerate(arms):
        summ["violations"][arm] = int(viol[ai])
        r = {}
        for k in sorted(set(kinds)):
            m = kinds == k
            r[k] = dict(undecided=und[ai, m].mean(axis=0).round(6).tolist(),
                        opened=opened[ai, m].mean(axis=0).round(5).tolist(),
                        value_vs_none=(1 - und[ai, m].mean(axis=0) / np.maximum(und[0, m].mean(axis=0), 1e-12)).round(4).tolist(),
                        theta_median=None if np.isnan(theta[ai, m]).all() else round(float(np.nanmedian(theta[ai, m])), 3))
            if arm in dec and not np.isnan(dec[arm]["gain_pos"][m]).all():
                r[k]["clusters"] = {f: round(float(np.nanmedian(v[m])), 5) for f, v in dec[arm].items()
                                    if f != "l_over_bound"}
        summ["arms"][arm] = r
    summ["max_split_loss_minus_bound"] = {n: None if np.isnan(d["l_over_bound"]).all() else float(np.nanmax(d["l_over_bound"]))
                                          for n, d in dec.items()}
    summ["secs"] = round(time.time() - t0)
    C.save_json(os.path.join(fd, "counted.json"), summ)
    np.savez(os.path.join(fd, "counted.npz"), arms=np.array(arms), kinds=kinds, undecided=und, opened=opened,
             theta=theta, thresholds=np.array(tnames))
    print(json.dumps(dict(violations=summ["violations"], loss_bound=summ["max_split_loss_minus_bound"])))
    for arm in arms:
        print(arm, {str(k): (v["undecided"], v["value_vs_none"]) for k, v in summ["arms"][arm].items()})


if __name__ == "__main__":
    main()
