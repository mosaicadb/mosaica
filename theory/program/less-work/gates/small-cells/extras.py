# Tests S3 and S4 of proposals/08-small-cells-TESTS.md on the nested cells (IDEALISED READER, not the library's).
# S3  leave-out keys: for a query, a cell holding a of its true ten gets mu' and sigma' computed without those rows
#     (from the exact truth scores); rows to recall with mu', mu' + psi sigma' against the unmodified keys; the shift
#     (mu - mu') in units of the sd over cells of mu_cell - mu_parent (row-weighted), for answer cells.
# S4a noise injection: mu_cell + noise, var rho_e * Var_cells(mu_cell - mu_parent), fresh per (query, cell); keys
#     shrunk mu_p + (mu_cell + noise - mu_p)/(1 + rho_e) and unshrunk; rows to recall 0.9 and share of the log gain
#     kept, ln(rows_parents / rows) / ln(rows_parents / rows_exact); rows_parents = sub-cells in their parent's mu order.
# S4b(iii) offsets s - m_c coded by a scalar quantiser at 1, 2, 4 bits a coordinate on the top 16 and 32 principal
#     coordinates of the pooled offsets (the rest dropped): rho_e = E(q.e)^2 / Var(q.(s - m_c)) and rows (key mu only).
#   python3 extras.py <name> <seed> -> WORK/<name>/s3_s<seed>.csv, s4_s<seed>.csv
import csv, sys
import numpy as np
from common import WORK, PREP, RECALLS, PSIS, K_ANS, log, test_sets, curves, at, neighbour_counts

name, seed = sys.argv[1], int(sys.argv[2])
ts = test_sets(name); kinds = list(ts)
Ap = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")
Mp = Ap["m"]
s3, s4 = [], []
rng = np.random.default_rng(404 + seed)


def best(key, sp, nc, Nc, r):
    return min((at(*curves(key + p * sp, nc, Nc)[:2], r)[0], p) for p in PSIS)


def sq(x, bits):
    sd = x.std(0) + 1e-12
    if bits == 1:
        return np.where(x >= 0, 1, -1) * np.abs(x).mean(0)
    L = 2 ** bits; lo = -2.5 * sd; step = 5 * sd / L
    i = np.clip(np.floor((x - lo) / step), 0, L - 1)
    return lo + (i + 0.5) * step


for size in [31, 62, 125, 500]:
    A = np.load(f"{WORK}/{name}/acc_nest_pc{size}_s{seed}.npz")
    nc, par, m = A["nc"], A["parent"], A["m"]
    sub = np.load(f"{WORK}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    O = (m - Mp[par]).astype(np.float64)
    o = 0
    for kind in kinds:
        Q, T = ts[kind]; nq = len(Q)
        sc = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["scores"][:, :K_ANS].astype(np.float32)
        mu, sig = A["mu"][o:o + nq], A["sig"][o:o + nq]
        mup = Ap["mu"][o:o + nq]
        o += nq
        Nc = neighbour_counts(sub, T, len(nc))
        w = (nc / nc.sum()).astype(np.float32)
        dcell = mu - mup[:, par]
        vb = (dcell ** 2) @ w                                              # per query Var_cells(mu_cell - mu_p)
        # ---- S3
        L = sub[T[:, :K_ANS]]
        S1 = np.zeros_like(mu); S2 = np.zeros_like(mu); qi = np.repeat(np.arange(nq), K_ANS)
        np.add.at(S1, (qi, L.ravel()), sc.ravel()); np.add.at(S2, (qi, L.ravel()), (sc ** 2).ravel())
        a = Nc
        n_ = nc[None, :] - a
        safe = n_ > 0
        mu2 = np.where(safe, (nc[None, :] * mu - S1) / np.maximum(n_, 1), mu - 1.0)   # a cell of answers only: gone
        m2 = np.where(safe, (nc[None, :] * (sig ** 2 + mu ** 2) - S2) / np.maximum(n_, 1), 0)
        sig2 = np.sqrt(np.maximum(m2 - mu2 ** 2, 0))
        held = a > 0
        shift = ((mu - mu2)[held & safe] / np.sqrt(vb)[np.nonzero(held & safe)[0]])
        for r in (0.9, 0.95):
            e_mu = at(*curves(mu, nc, Nc)[:2], r)[0]; l_mu = at(*curves(mu2, nc, Nc)[:2], r)[0]
            e_ps = best(mu, sig, nc, Nc, r); l_ps = best(mu2, sig2, nc, Nc, r)
            s3.append(dict(dataset=name, kind=kind, seed=seed, size=size, recall=r, rows_exact_mu=e_mu,
                           rows_leaveout_mu=l_mu, ratio_mu=l_mu / e_mu, rows_exact_mupsi=e_ps[0],
                           rows_leaveout_mupsi=l_ps[0], ratio_mupsi=l_ps[0] / e_ps[0],
                           shift_mean=float(shift.mean()), shift_median=float(np.median(shift)),
                           cells_all_answers=int((held & ~safe).sum())))
        if size not in (31, 125):
            continue
        # ---- S4a
        rp = at(*curves(mup[:, par] - 1e-9 * np.arange(len(nc))[None, :], nc, Nc)[:2], 0.9)[0]
        rx = at(*curves(mu, nc, Nc)[:2], 0.9)[0]
        for rho in (0.1, 0.25, 0.5, 1, 2, 4):
            z = rng.standard_normal(mu.shape, dtype=np.float32) * np.sqrt(rho * vb)[:, None]
            for shr in (True, False):
                key = mup[:, par] + (dcell + z) / (1 + rho) if shr else mu + z
                rw = at(*curves(key, nc, Nc)[:2], 0.9)[0]
                s4.append(dict(dataset=name, kind=kind, seed=seed, size=size, arm="noise", param=rho,
                               shrunk=shr, bits_cell="", rho_e=rho, rows=rw, rows_parents=rp, rows_exact=rx,
                               share_kept=np.log(rp / rw) / np.log(rp / rx), predicted=1 / (1 + rho)))
        # ---- S4b (iii)
        ev, U = np.linalg.eigh(np.cov(O.T)); U = U[:, ::-1]
        for p_ in (16, 32):
            Z = O @ U[:, :p_]
            for bits in (1, 2, 4):
                Oh = sq(Z, bits) @ U[:, :p_].T
                E = (O - Oh) @ Q.T                                         # cells x nq: q.e
                rho_e = float(((E.T ** 2) @ w).mean() / vb.mean())
                key = mup[:, par] + (Q @ Oh.T)
                rw = at(*curves(key, nc, Nc)[:2], 0.9)[0]
                s4.append(dict(dataset=name, kind=kind, seed=seed, size=size, arm=f"scalar_top{p_}", param=bits,
                               shrunk="", bits_cell=bits * p_, rho_e=rho_e, rows=rw, rows_parents=rp, rows_exact=rx,
                               share_kept=np.log(rp / rw) / np.log(rp / rx), predicted=1 / (1 + rho_e)))
    log(name, seed, size, "done")
for rows_, fn in ((s3, "s3"), (s4, "s4")):
    with open(f"{WORK}/{name}/{fn}_s{seed}.csv", "w", newline="") as fh:
        w_ = csv.DictWriter(fh, list(rows_[0])); w_.writeheader(); w_.writerows(rows_)
