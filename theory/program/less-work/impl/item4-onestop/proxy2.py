# Follow-up 2 (fewer sigmas), offline: cheaper stand-ins for the library's sigma_c(q), from the index's own order state
# (order_*.bin: each cluster's 16 int8 directions, their scales and variances, its RMS radius), against the library's
# sigma exported by export.py (stats.npz of the same fit). P = the pooled within-cluster covariance's top 16 directions
# (as order::Pooled, here by an exact eigendecomposition); a = P'q (16 products a query, once). Stand-ins:
#   P0 (today's stream): rad_c sqrt(q'Cq / tr C)
#   P1 (diagonal):       sqrt(sum_j B_c,jj a_j^2 + rest'_c (|q|^2 - |a|^2))
#   P2 (full 16 x 16):   sqrt(a' B_c a + rest'_c (|q|^2 - |a|^2))
# with B_c = P' S_c P, S_c the library's cluster model (U L U' + rest (I - U U')), rest'_c its variance per dimension
# outside P. P1 costs 16 multiply-adds a cluster (16 stored values), P2 136 (136 values); sigma itself reads 16 n bytes.
# Writes the stand-ins per test query for design_screen2.py.
#   python3 proxy2.py <name> <index>  ->  WORK/<name>/<index>/proxy2_<kind>.npz
import sys
import numpy as np
from common4 import WORK, IDX, PREP, log, query_sets

name, iname = sys.argv[1], sys.argv[2]
E = f"{IDX}/{iname}/encoded"
rad = np.fromfile(f"{E}/order_rad.bin", np.float64); K = len(rad)
lam = np.fromfile(f"{E}/order_lam.bin", np.float32).reshape(K, -1).astype(np.float64); r = lam.shape[1]
dsc = np.fromfile(f"{E}/order_dsc.bin", np.float32).reshape(K, r).astype(np.float64)
d8 = np.fromfile(f"{E}/order_dirs.bin", np.int8)
n = d8.size // (K * r)
U = d8.reshape(K, r, n).astype(np.float64) * dsc[:, :, None]          # library's directions (int8 x scale)
D = np.load(f"{WORK}/{name}/{iname}/stats.npz")
names = [str(x) for x in D["names"]]; nc = D["nc"].astype(np.float64)
n0 = int((np.abs(U).sum((0, 1)) > 0).sum())                           # spanned dimensions (approximately the library's n0)
rest = np.maximum(rad ** 2 - lam.sum(1), 0) / (n0 - r)
w = nc / nc.sum()
Mlow = np.einsum("c,cjn,cj,cjm->nm", w, U, lam - rest[:, None], U, optimize=True)
C = Mlow + (w * rest).sum() * np.eye(n)
ev, evec = np.linalg.eigh(Mlow)
P = evec[:, np.argsort(-ev)[:r]]                                      # n x 16
PU = np.einsum("nj,ckn->cjk", P, U)                                   # K x 16(P) x 16(U)
B = np.einsum("cjk,ck,cik->cji", PU, lam, PU) + rest[:, None, None] * (np.eye(r)[None] - np.einsum("cjk,cik->cji", PU, PU))
trB = np.einsum("cjj->c", B)
rest2 = np.maximum(rad ** 2 - trB, 0) / (n0 - r)
trC = np.trace(C)
log(name, "K", K, "n", n, "n0", n0)
for kind, d in query_sets(name).items():
    m = D["sid"] == names.index(f"test_{kind}")
    SD = D["SD_L"][m]
    Q = d["test"][0]
    Qp = np.zeros((len(Q), n)); Qp[:, :Q.shape[1]] = Q
    qq = (Qp ** 2).sum(1)
    a = Qp @ P
    rem = np.maximum(qq - (a ** 2).sum(1), 0)
    P0 = rad[None] * np.sqrt(np.einsum("qn,nm,qm->q", Qp, C, Qp) / trC)[:, None]
    P1 = np.sqrt(np.maximum(np.einsum("qj,cj->qc", a ** 2, np.einsum("cjj->cj", B)) + rest2[None] * rem[:, None], 0))
    P2 = np.sqrt(np.maximum(np.einsum("qj,cji,qi->qc", a, B, a, optimize=True) + rest2[None] * rem[:, None], 0))
    ME = D["MU_L"][m]
    top = np.zeros(SD.shape, bool); np.put_along_axis(top, np.argsort(-(ME + 3 * SD), 1)[:, :30], True, 1)
    for lab, X in (("P0", P0), ("P1", P1), ("P2", P2)):
        lr = np.log(SD / np.maximum(X, 1e-12))
        c = lr - lr.mean(1, keepdims=True)
        log(kind, lab, "log(sigma/proxy) mean %.3f, sd within query %.3f (top30 %.3f), per-query offset sd %.3f"
            % (lr.mean(), c.std(), c[top].std(), lr.mean(1).std()))
    np.savez(f"{WORK}/{name}/{iname}/proxy2_{kind}.npz", P0=P0, P1=P1, P2=P2)
