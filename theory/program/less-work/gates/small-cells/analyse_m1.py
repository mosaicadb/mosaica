# Measurement 1, the prize curve: rows read to a mean recall by the best static order (mu + psi sigma, exact sigma, best
# psi on the grid), by mu alone, and by the clairvoyant order (cells by true neighbours per row), for flat cells and for
# nested cells (sub-cells of the 2,000-row clusters) under three routing policies:
#   nest_all   every sub-centre scored (centres = K1 + S);
#   nest_lazy  best-first: parents keyed kappa_p = mu_p + psi_p sigma_p; a parent's sub-centres are scored when its key
#              is the best in the queue; sub-cells keyed mu_s + psi sigma_s. Equivalent to reading sub-cells in
#              decreasing min(key_s, kappa_parent) (ties by key_s); centres = K1 + sub-cells of opened parents;
#   nest_bestP sub-centres of the P best parents (by mu_p + 3 sigma_p) scored, those sub-cells read in key order, nothing
#              else read (centres = K1 + their sub-cells).
# IDEALISED READER: whole cells, exact mu and sigma from every row, exact scores inside a read cell, the same number of
# cells for every query (gate A's fixed count), linear interpolation to the mean recall. Not the library's reader.
#   python3 analyse_m1.py <name> <seed> [flat|nest|both] -> WORK/<name>/m1_<part>_s<seed>.csv
import csv, os, sys
import numpy as np
from common import (WORK, PREP, SIZES, RECALLS, PSIS, K_ANS, log, test_sets, curves, at, at_series,
                    neighbour_counts, clair_key)

name, seed = sys.argv[1], int(sys.argv[2])
part = sys.argv[3] if len(sys.argv) > 3 else "both"
ts = test_sets(name)
kinds = list(ts)
out = []
PSI_P = [0, 1, 2, 3, 4, 6, 8, 12]
P_GRID = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128]


def rec_row(**kw):
    out.append(kw)


def static_block(arr, size, kind, mu, sig, nc, Nc, centres, extra=None):
    """mu, best mu+psi sigma, clairvoyant. Returns best psi per recall and the curves of the best key."""
    K = len(nc)
    cur = {p: curves(mu + p * sig, nc, Nc) for p in PSIS}
    best = {}
    for r in RECALLS:
        cands = [(at(cur[p][0], cur[p][1], r)[0], p) for p in PSIS]
        cands = [c for c in cands if not np.isnan(c[0])]
        best[r] = min(cands)[1]
    cl = curves(clair_key(Nc, nc, mu + 3 * sig), nc, Nc)
    for r in RECALLS:
        for oname, c, psi in (("mu", cur[0], 0), ("mupsi", cur[best[r]], best[r]), ("clairvoyant", cl, "")):
            rw, cr = at(c[0], c[1], r)
            rec_row(dataset=name, kind=kind, arrangement=arr, size=size, seed=seed, K=K, order=oname, recall=r,
                    psi=psi, psi_parent="", P="", rows_read=rw, cells_read=cr, centres_scored=centres)
    return best


for size in (SIZES if part in ("flat", "both") else [2000]):
    A = np.load(f"{WORK}/{name}/acc_flat_pc{size}_s{seed}.npz")
    nc = A["nc"]; K = len(nc)
    assign = np.load(f"{PREP}/{name}/part_pc{size}_s{seed}.npz" if size >= 1000 else
                     f"{WORK}/{name}/flat_pc{size}_s{seed}.npz")["assign"]
    o = 0
    for kind in kinds:
        Q, T = ts[kind]
        mu, sig = A["mu"][o:o + len(Q)], A["sig"][o:o + len(Q)]
        Nc = neighbour_counts(assign, T, K)
        static_block("flat", size, kind, mu, sig, nc, Nc, K)
        o += len(Q)
    log(name, seed, "flat", size, "K", K)

# parents: the 2,000-row partition
Ap = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")
ncp = Ap["nc"]; K1 = len(ncp)
for size in ([s for s in SIZES if s < 2000] if part in ("nest", "both") else []):
    A = np.load(f"{WORK}/{name}/acc_nest_pc{size}_s{seed}.npz")
    nc = A["nc"]; S = len(nc); par = A["parent"]
    sub = np.load(f"{WORK}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    nsub = np.bincount(par, minlength=K1).astype(np.float64)      # sub-cells per parent
    o = 0
    for kind in kinds:
        Q, T = ts[kind]
        nq = len(Q)
        mu, sig = A["mu"][o:o + nq], A["sig"][o:o + nq]
        mup, sigp = Ap["mu"][o:o + nq], Ap["sig"][o:o + nq]
        o += nq
        Nc = neighbour_counts(sub, T, S)
        best = static_block("nest_all", size, kind, mu, sig, nc, Nc, K1 + S)
        for r in RECALLS:
            ks = mu + best[r] * sig
            # lazy best-first
            for pp in PSI_P:
                kap = mup + pp * sigp                                     # nq x K1
                kpar = kap[:, par]                                         # nq x S
                eff = np.minimum(ks, kpar)
                order = np.lexsort((-ks, -eff), axis=1)
                rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
                rec = np.concatenate([[0], np.cumsum(np.take_along_axis(Nc, order, 1), 1).mean(0) / K_ANS])
                # parents opened after m reads: parents with kappa >= eff of the m-th read sub-cell
                effs = np.take_along_axis(eff, order, 1)
                cen = np.zeros(S + 1); cen[0] = 0
                acc = np.zeros(S)
                for q in range(nq):
                    ordp = np.argsort(-kap[q]); cs = np.cumsum(nsub[ordp])
                    nopen = np.searchsorted(-kap[q][ordp], -effs[q], side="right")   # kappa >= eff
                    acc += cs[np.maximum(nopen, 1) - 1]
                cen[1:] = acc / nq
                rw, cr = at(rows, rec, r)
                ce = at_series(cen, rec, r)
                rec_row(dataset=name, kind=kind, arrangement="nest_lazy", size=size, seed=seed, K=S, order="mupsi",
                        recall=r, psi=best[r], psi_parent=pp, P="", rows_read=rw, cells_read=cr,
                        centres_scored=K1 + ce)
            # best P parents
            kap = mup + 3 * sigp
            rankp = np.argsort(np.argsort(-kap, 1), 1)                     # rank of each parent per query
            for P in P_GRID:
                if P > K1:
                    break
                inc = rankp[:, par] < P                                    # nq x S
                key = np.where(inc, ks, -1e9)
                order = np.argsort(-key, 1, kind="stable")
                ncm = np.where(inc, nc[None, :], 0.0)
                Nm = np.where(inc, Nc, 0)
                rows = np.concatenate([[0], np.cumsum(np.take_along_axis(ncm, order, 1), 1).mean(0)])
                rec = np.concatenate([[0], np.cumsum(np.take_along_axis(Nm, order, 1), 1).mean(0) / K_ANS])
                rw, cr = at(rows, rec, r)
                rec_row(dataset=name, kind=kind, arrangement="nest_bestP", size=size, seed=seed, K=S, order="mupsi",
                        recall=r, psi=best[r], psi_parent=3, P=P, rows_read=rw, cells_read=cr,
                        centres_scored=K1 + inc.sum(1).mean())
    log(name, seed, "nested", size, "S", S)

keys = list(out[0])
with open(f"{WORK}/{name}/m1_{part}_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(out)
log("written", len(out))
