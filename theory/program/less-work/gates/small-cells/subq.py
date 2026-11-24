# Measurement 4: how precise must a sub-centre be? The nested exact sub-centres (cell means) are coded as the parent's
# mean plus the offset o_s = m_s - m_parent, the offset product-quantised at b bits in total: a random rotation, then
# M = b/8 sub-vectors of n/M coordinates, each coded by one of 256 Euclidean k-means codewords trained on all the
# offsets of that partition (b = 8 to 256). Cells (all sub-centres scored) read in decreasing q.m_parent + q.o_hat_s
# (no spread), and in decreasing that + psi sigma_s with the exact sigma (best psi); b = inf is the exact sub-centre and
# b = 0 the parent's centre alone (sub-cells of a parent then tie, broken by sub-cell index: the whole cluster).
# IDEALISED READER, not the library's.  python3 subq.py <name> <seed> -> WORK/<name>/m4_s<seed>.csv
import csv, sys
import numpy as np
from common import WORK, PREP, RECALLS, PSIS, log, test_sets, curves, at, neighbour_counts

name, seed = sys.argv[1], int(sys.argv[2])
ts = test_sets(name); kinds = list(ts)
Ap = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")
Mp = Ap["m"]
BITS = [0, 8, 16, 32, 64, 128, 256, None]
out = []
rng = np.random.default_rng(31 + seed)


def ekm(X, K, iters=15):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        a = (X @ C.T - 0.5 * (C * C).sum(1)).argmax(1)
        M = np.zeros_like(C); np.add.at(M, a, X); c = np.bincount(a, minlength=K)
        M[c > 0] /= c[c > 0, None]; M[c == 0] = X[rng.choice(len(X), int((c == 0).sum()))]; C = M
    return C, (X @ C.T - 0.5 * (C * C).sum(1)).argmax(1)


for size in [31, 62, 125, 250, 500]:
    A = np.load(f"{WORK}/{name}/acc_nest_pc{size}_s{seed}.npz")
    nc, par, m = A["nc"], A["parent"], A["m"].astype(np.float32)
    sub = np.load(f"{WORK}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    O = m - Mp[par]
    n = O.shape[1]
    Rr = np.linalg.qr(np.random.default_rng(3).standard_normal((n, n)))[0].astype(np.float32)
    Or = O @ Rr
    for b in BITS:
        if b is None:
            Oh = O
        elif b == 0:
            Oh = np.zeros_like(O)
        else:
            M = b // 8
            if M > n:
                continue
            parts = np.array_split(np.arange(n), M)
            Ohr = np.zeros_like(Or)
            for p in parts:
                C, a = ekm(Or[:, p], min(256, len(O) // 2))
                Ohr[:, p] = C[a]
            Oh = Ohr @ Rr.T
        err = float(np.linalg.norm(O - Oh, axis=1).mean() / np.linalg.norm(O, axis=1).mean())
        Mh = Mp[par] + Oh
        o = 0
        for kind in kinds:
            Q, T = ts[kind]
            nq = len(Q)
            sig = A["sig"][o:o + nq]
            key0 = Q @ Mh.T - 1e-9 * np.arange(len(nc))[None, :]       # b = 0: parent order, cells of a parent together
            Nc = neighbour_counts(sub, T, len(nc))
            cmu = curves(key0, nc, Nc)
            for r in RECALLS:
                rw, cr = at(cmu[0], cmu[1], r)
                best = min((at(*curves(key0 + p * sig, nc, Nc)[:2], r)[0], p) for p in PSIS[1:8])
                out.append(dict(dataset=name, kind=kind, seed=seed, size=size, cells=len(nc), bits=("inf" if b is None else b),
                                rel_err=err, recall=r, rows_mu=rw, cells_mu=cr, rows_mupsi=best[0], psi=best[1]))
            o += nq
        log(name, seed, size, b, "rel err %.3f" % err, "rows@.95 mu", [x["rows_mu"] for x in out[-3:]][1])
keys = list(out[0])
with open(f"{WORK}/{name}/m4_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(out)
