# Arm F: plain flat k-means cells of 250, 500, 1,000 and 2,000 rows, keys mu_c + psi sigma_c with leave-out
# statistics (each cell holding some of a query's true ten has its mean and spread recomputed without them), read
# (i) with every centre scored, (ii) under a stored level over the centres, built here: the cells' centres (their
# unit mean rows) clustered by prep's spherical k-means into K_top groups (K_top = round(sqrt K) and round(K / 16));
# every group centre scored, groups ranked by their own mu_g + psi_g sigma_g (the group's rows' mean score and spread,
# from the cells' leave-out sums), and only the cells of the best G groups scored and read.
# IDEALISED READER (whole cells, exact scores inside a read cell, the same number of cells for every query, linear
# interpolation to mean recall@10). Every setting is written; the bill (bill.py) picks per recall.
#   python3 arm_flat.py <name> <seed>   -> out/F_<name>_s<seed>.csv
import csv, os, sys
import numpy as np
from fvn_common import *

name, seed = sys.argv[1], int(sys.argv[2])
outf = f"{OUT}/F_{name}_s{seed}.csv"
if os.path.exists(outf):
    log("exists", outf); sys.exit(0)
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6]
PSI_G = [0, 1, 2, 3, 4, 6]
GGRID = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192]
rows_out = []


def emit(kind, size, K, level, G, psi_g, psi, cur, centres):
    for r in RECALLS:
        rw, cl, _ = at_all(cur, r)
        if rw == rw:
            rows_out.append(dict(dataset=name, kind=kind, seed=seed, arm="F", size=size, K=K, level=level, G=G, psi_g=psi_g,
                                 psi=psi, recall=r, rows=rw, cells=cl, centres=centres))


for kind in kinds(name):
    ks = kind_slice(name, kind)
    T, SC = truth(name, kind)
    for size in FLAT_SIZES:
        A = np.load(acc_path(name, f"flat_pc{size}", seed))
        nc = A["nc"]; K = len(nc)
        assign = np.load(flat_part_path(name, size, seed))["assign"]
        mu2, sig2, n_, Nc = leaveout_stats(A["mu"][ks], A["sig"][ks], nc, assign, T, SC)
        # (i) every centre scored
        best = {}
        orders = {}
        for psi in PSIS:
            order = np.argsort(-(mu2 + np.float32(psi) * sig2), axis=1, kind="stable").astype(np.int32)
            cur = read_curve(order, None, nc, Nc)
            emit(kind, size, K, "none", K, -1, psi, cur, K)
            for r in RECALLS:
                rw = at(cur["rows"], cur["rec"], r)[0]
                if rw == rw and rw < best.get(r, (np.inf,))[0]:
                    best[r] = (rw, psi)
            orders[psi] = order
        cand = set()
        for r, (_, p) in best.items():
            i = PSIS.index(p); cand.update(PSIS[max(0, i - 1):i + 2])
        orders = {p: o for p, o in orders.items() if p in cand}
        log(name, seed, kind, size, "no level:", {r: (round(v[0]), v[1]) for r, v in best.items()}, "cand", sorted(cand))
        # (ii) a stored level over the centres
        Cv = A["m"] / np.linalg.norm(A["m"], axis=1, keepdims=True)
        for K_top in sorted({int(round(np.sqrt(K))), int(round(K / 16))}):
            if K_top < 4:
                continue
            grp = np.unique(argmax_chunked(Cv, kmeans(Cv, K_top, np.random.default_rng(1000 * K_top + seed), 12)), return_inverse=True)[1]
            Kt = int(grp.max()) + 1
            gsize = np.bincount(grp, minlength=Kt)
            H = np.zeros((K, Kt), np.float64); H[np.arange(K), grp] = 1
            ng = n_.astype(np.float64) @ H
            mug = (n_ * mu2).astype(np.float64) @ H / np.maximum(ng, 1)
            sgg = np.sqrt(np.maximum((n_ * (sig2.astype(np.float64) ** 2 + mu2.astype(np.float64) ** 2)) @ H / np.maximum(ng, 1) - mug ** 2, 0))
            for psi_g in PSI_G:
                grank = np.argsort(np.argsort(-(mug + psi_g * sgg), 1, kind="stable"), 1).astype(np.int32)
                for G in [g for g in GGRID if g < Kt]:
                    gok = grank < G
                    elig = gok[:, grp]
                    centres = Kt + float((gok * gsize[None, :]).sum(1).mean())
                    for psi, order in orders.items():
                        emit(kind, size, K, Kt, G, psi_g, psi, read_curve(order, elig, nc, Nc), centres)
            log(name, seed, kind, size, "level", Kt, "done")
        del A, mu2, sig2, n_, Nc, orders
tmp = outf + ".tmp"
with open(tmp, "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows_out[0])); w.writeheader(); w.writerows(rows_out)
os.replace(tmp, outf)
log("wrote", outf, len(rows_out))
