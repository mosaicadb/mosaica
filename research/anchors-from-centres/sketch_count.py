# Does the table's whole-cluster cut stack with a sketched centre stage? (REPORT.md "Under a coded or sketched centre
# stage"). Counted on one fit, clusters only, at the exact k-NN thresholds (k = 10, 100).
# usage: python3 -I sketch_count.py DS FIT_DIR_NAME [--nq PER_KIND] [--r 32]
#
# For each query and cluster:
#   - the table's cut as built (Proposition 1.7.1, `support_pre`): beta hi_c + rho R < t skips the cluster, from one
#     anchor product and one table entry, with no centre score (anchor: the query's nearest centre direction);
#   - the centre's bound (Lemma 1.7.2 (i)) at its largest over the cluster's key range, cap_c(q), which needs q.mhat;
#   - the sketch of research/visit-order/hierarchy/layered.md (section 6): each centre scored on its first r int8
#     coordinates in the centres' principal basis, ranked by that estimate + 3 sigma_c (sigma_c the exact spread of the
#     query's scores over the cluster); its survivors the top D, D/K as research/centre-codes measured at recall 0.95
#     (99% criterion) for this fit's query kind, or the clusters the sketch ranks above the lowest-ranked cluster the
#     exact k-NN answer touches, whichever is larger.
# Counts: the share of clusters left open by each of: the table's cut alone; the centre's bound alone; both; the
# sketch's survivors; survivors the table's cut skips; and clusters the exact answer needs (holding a top-k row).
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

KS = [10, 100]
DK = {"image": 0.042, "text": 0.218}  # research/centre-codes, LAION 9.65M, sketch r = 32, D/K at recall 0.95


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ds")
    ap.add_argument("fit")
    ap.add_argument("--nq", type=int, default=200)
    ap.add_argument("--r", type=int, default=32)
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
    alo, ahi = np.full(K, np.inf), np.full(K, -np.inf)
    np.minimum.at(alo, assign, ahat)
    np.maximum.at(ahi, assign, ahat)
    cnt = np.bincount(assign, minlength=K).astype(np.float64)
    Q, kinds = C.queries(a.ds)
    kinds = np.array([str(k) for k in kinds])
    pick = np.concatenate([np.flatnonzero(kinds == k)[:a.nq] for k in sorted(set(kinds))])
    Q, kinds = Q[pick], kinds[pick]
    nq = len(Q)
    # the anchor: the nearest centre direction (every centre an anchor); its table row hi (and lo) over the clusters
    bet = Q @ cent.T
    bj = bet.argmax(1)
    beta = bet[np.arange(nq), bj]
    need = np.unique(bj)
    row_of = {int(j): i for i, j in enumerate(need)}
    P32 = cent[need].astype(np.float32)
    hi = np.full((len(need), K), -np.inf)
    s1 = np.zeros((nq, K))
    s2 = np.zeros((nq, K))
    Q32 = Q.astype(np.float32)
    TOP = max(KS) + 1
    top = np.full((nq, TOP), -np.inf, np.float32)
    topc = np.zeros((nq, TOP), np.int64)
    R2 = 0.0
    for s, B in C.chunks(X, rows):
        R2 = max(R2, float(np.einsum("ij,ij->i", B.astype(np.float64), B.astype(np.float64)).max()))
        ca = assign[s:s + len(B)]
        o = np.argsort(ca, kind="stable")
        u, st = np.unique(ca[o], return_index=True)
        V = (P32 @ B.T)[:, o]
        hi[:, u] = np.maximum(hi[:, u], np.maximum.reduceat(V, st, axis=1))
        S = Q32 @ B.T  # nq x m
        Ss = S[:, o].astype(np.float64)
        s1[:, u] += np.add.reduceat(Ss, st, axis=1)
        s2[:, u] += np.add.reduceat(Ss * Ss, st, axis=1)
        cand = np.concatenate([top, S], axis=1)
        cc = np.concatenate([topc, np.broadcast_to(ca, S.shape)], axis=1)
        ix = np.argpartition(-cand, TOP - 1, axis=1)[:, :TOP]
        top = np.take_along_axis(cand, ix, 1)
        topc = np.take_along_axis(cc, ix, 1)
    hi += 2e-6
    R = np.sqrt(R2) * (1 + 1e-7)
    srt = np.argsort(-top, axis=1)
    top = np.take_along_axis(top, srt, 1).astype(np.float64)
    topc = np.take_along_axis(topc, srt, 1)
    mu = s1 / np.maximum(cnt, 1)
    sd = np.sqrt(np.maximum(s2 / np.maximum(cnt, 1) - mu * mu, 0))
    print(f"{meta['size']} K {K}: pass over the rows in {time.time() - t0:.0f} s", flush=True)

    # the sketch: the centres' principal basis (about their mean), first r coordinates in int8 with one scale each
    mbar = cent.mean(0)
    _, _, Vt = np.linalg.svd(cent - mbar, full_matrices=False)
    Pc = (cent - mbar) @ Vt[:a.r].T
    sc = np.abs(Pc).max(0) / 127
    Pq = np.round(Pc / sc) * sc
    est = Q @ mbar[:, None] + (Q @ Vt[:a.r].T) @ Pq.T  # nq x K
    c1, sq = C.split(Q, cent)
    capq = C.cap(c1, sq, alo, ahi, R)  # the centre's bound, largest over the key range
    rho = np.sqrt(np.maximum(1 - beta * beta, 0)) * (1 + 1e-9) + 1e-12
    out = dict(meta=meta, N=int(N), K=K, r=a.r, kinds={})
    res = {k: {f"k{kk}": {} for kk in KS} for k in sorted(set(kinds))}
    acc = {}
    for qi in range(nq):
        kd = kinds[qi]
        tb = beta[qi] * hi[row_of[int(bj[qi])]] + rho[qi] * R  # the table's cut, as support_pre
        key = est[qi] + 3 * sd[qi]
        rank = np.empty(K, np.int64)
        rank[np.argsort(-key, kind="stable")] = np.arange(K)
        for kk in KS:
            t = (top[qi, kk - 1] + top[qi, kk]) / 2
            ans = np.zeros(K, bool)
            ans[topc[qi, :kk]] = True
            D = max(int(np.ceil(DK.get(kd, 0.1) * K)), int(rank[ans].max()) + 1)
            surv = rank < D
            open_tab = tb >= t
            open_cen = capq[qi] >= t
            assert not (ans & ~open_tab).any() and not (ans & ~open_cen).any(), "a bound dropped a cluster of the answer"
            m = dict(open_table_cut=open_tab.mean(), open_centre=open_cen.mean(), open_both=(open_tab & open_cen).mean(),
                     sketch_survivors=surv.mean(), survivors_cut_by_table=(surv & ~open_tab).sum() / max(surv.sum(), 1),
                     survivors_cut_by_centre=(surv & ~open_cen).sum() / max(surv.sum(), 1),
                     survivors_cut_by_either=(surv & ~(open_tab & open_cen)).sum() / max(surv.sum(), 1),
                     answer_clusters=ans.mean())
            for f, v in m.items():
                acc.setdefault((kd, kk, f), []).append(float(v))
    for (kd, kk, f), v in acc.items():
        res[kd][f"k{kk}"][f] = round(float(np.mean(v)), 4)
    out["kinds"] = res
    out["secs"] = round(time.time() - t0)
    C.save_json(os.path.join(fd, "sketch_count.json"), out)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
