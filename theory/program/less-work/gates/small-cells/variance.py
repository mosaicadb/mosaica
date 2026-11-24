# Measurement 5: why sub-centres helped little in gate A. (a) The share of a 2,000-row cluster's within-cluster variance
# of q.x that its sub-cells explain, sum_s n_s (mu_s - mu_p)^2 / (n_p sigma_p^2), for the clusters holding true
# neighbours (weighted by their count), for all clusters (row-weighted) and for the clusters the best static order
# (mu + 3 sigma) reads to recall 0.95. (b) Where the neighbours that set the cost at high recall sit: under the
# all-sub-centres order mu_s + 3 sigma_s, each (query, true neighbour) pair has a position (rows read before its
# sub-cell); the hardest 10% and 2% of pairs are compared with all pairs by the rank of their sub-cell among its
# parent's sub-cells (0 best, 1 worst) and by their parent's rank among clusters by mu_p + 3 sigma_p.
# IDEALISED, not the library's.  python3 variance.py <name> <seed> -> WORK/<name>/m5_s<seed>.csv
import csv, sys
import numpy as np
from common import WORK, PREP, K_ANS, log, test_sets

name, seed = sys.argv[1], int(sys.argv[2])
ts = test_sets(name); kinds = list(ts)
Ap = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")
ncp = Ap["nc"]; K1 = len(ncp)
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
out = []
for size in [31, 62, 125, 250, 500, 1000]:
    A = np.load(f"{WORK}/{name}/acc_nest_pc{size}_s{seed}.npz")
    nc, par = A["nc"], A["parent"]
    sub = np.load(f"{WORK}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    o = 0
    for kind in kinds:
        Q, T = ts[kind]; nq = len(Q)
        mu, sig = A["mu"][o:o + nq].astype(np.float64), A["sig"][o:o + nq].astype(np.float64)
        mup, sigp = Ap["mu"][o:o + nq].astype(np.float64), Ap["sig"][o:o + nq].astype(np.float64)
        o += nq
        btw = np.zeros((nq, K1))
        np.add.at(btw.T, par, (nc[None, :] * (mu - mup[:, par]) ** 2).T)
        share = btw / (ncp[None, :] * np.maximum(sigp, 1e-9) ** 2)        # nq x K1
        L = a1[T[:, :K_ANS]]
        Ncp = np.zeros((nq, K1)); np.add.at(Ncp, (np.repeat(np.arange(nq), K_ANS), L.ravel()), 1)
        kp = mup + 3 * sigp
        ordp = np.argsort(-kp, 1)
        rankp = np.argsort(ordp, 1)
        # clusters read to mean recall 0.95 by mu_p + 3 sigma_p (fixed count)
        rec = np.cumsum(np.take_along_axis(Ncp, ordp, 1), 1).mean(0) / K_ANS
        mread = int(np.argmax(rec >= 0.95)) + 1
        readm = rankp < mread
        w_all = np.broadcast_to(ncp, share.shape)
        d = dict(dataset=name, kind=kind, seed=seed, size=size,
                 share_answer_clusters=float((share * Ncp).sum() / Ncp.sum()),
                 share_all_clusters=float((share * w_all).sum() / w_all.sum()),
                 share_read_clusters=float((share * readm * w_all).sum() / (readm * w_all).sum()),
                 clusters_read_095=mread)
        # (b) positions of the true neighbours under the all-sub-centres order
        ks = mu + 3 * sig
        order = np.argsort(-ks, 1)
        before = np.zeros_like(ks); np.put_along_axis(before, order, np.cumsum(nc[order], 1) - nc[order], 1)
        Ls = sub[T[:, :K_ANS]]                                              # nq x 10 sub-cells
        pos = np.take_along_axis(before, Ls, 1)
        # rank of the neighbour's sub-cell within its parent
        within = np.zeros_like(pos)
        nsub = np.bincount(par, minlength=K1)
        for q in range(nq):
            for i in range(K_ANS):
                s = Ls[q, i]; p = par[s]
                sibs = np.flatnonzero(par == p) if nsub[p] < 4096 else None
                within[q, i] = ((ks[q, sibs] > ks[q, s]).sum() / max(1, len(sibs) - 1)) if len(sibs) > 1 else 0.0
        prank = np.take_along_axis(rankp, L, 1).astype(float)
        flat_pos = pos.ravel(); flat_w = within.ravel(); flat_p = prank.ravel()
        for tag, thr in (("all", -1), ("hard10", np.quantile(flat_pos, 0.9)), ("hard2", np.quantile(flat_pos, 0.98))):
            sel = flat_pos > thr if thr >= 0 else np.ones(len(flat_pos), bool)
            d.update({f"{tag}_within_rank_mean": float(flat_w[sel].mean()),
                      f"{tag}_within_top_quarter": float((flat_w[sel] <= 0.25).mean()),
                      f"{tag}_within_bottom_half": float((flat_w[sel] > 0.5).mean()),
                      f"{tag}_parent_rank_median": float(np.median(flat_p[sel])),
                      f"{tag}_parent_in_read_set": float((flat_p[sel] < mread).mean())})
        out.append(d)
        log(name, seed, size, kind, {k: round(v, 3) for k, v in d.items() if isinstance(v, float)})
keys = list(out[0])
with open(f"{WORK}/{name}/m5_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(out)
