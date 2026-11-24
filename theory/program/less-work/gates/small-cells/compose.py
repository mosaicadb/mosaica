# Measurement 3, composed centres. For one target cell size, fits on a 200,000-row sample and then assigns every row:
#   add      additive: cell (c, j) with centre m_c + w_{g(c), j}; c the 2,000-row parent (prep's partition), w a codebook
#            of K2 residual codewords shared by the parents of each of G groups (G = 1 shares across all clusters);
#            groups by spherical k-means on the parents' centres. Codebook by Euclidean k-means on the residuals
#            x - m_c, either in the original basis ('raw') or in the group's PCA-whitened basis ('white'; codewords then
#            recomputed as the members' mean residual in the original basis). Membership: nearest codeword in the
#            fitting basis. A query scores K1 parents and G*K2 codewords; a cell's score is the sum.
#   rvq      two-level residual (shared codebooks at both levels below the parent): centre m_c + w_j + v_l,
#            K2a x K2b = K2, both codebooks shared across all clusters (or G groups at level 1); greedy membership.
#   tree     as rvq but the second codebook depends on the first word (a residual tree, shared across clusters):
#            codewords scored K1 + K2a + K2a*K2b.
#   imi      inverted multi-index: two Euclidean k-means sub-quantisers (Ka = Kb = sqrt(N/size)) on the two halves of the
#            coordinates after a rotation: 'opq' (learnt, non-parametric OPQ, 6 rounds), 'pca' (PCA, eigenvalues
#            balanced between halves), 'rand' (random orthogonal). No parent. Codewords scored Ka + Kb.
# For every system: rows read to mean recall with cells in decreasing composed score (no spread), and in decreasing
# exact cell mean q.m_cell over the SAME cells (separates membership from score precision).
# IDEALISED READER (whole cells, exact scores inside a read cell, fixed count). Not the library's.
#   python3 compose.py <name> <seed> <size>  -> WORK/<name>/m3_<size>_s<seed>.csv
import csv, sys
import numpy as np
from common import WORK, PREP, RECALLS, K_ANS, log, corpus_mm, corpus_chunks, test_sets, curves, at, \
    neighbour_counts, argmax_chunked, kmeans

name, seed, size = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
mm = corpus_mm(name); N, n = mm.shape
ts = test_sets(name); kinds = list(ts)
Q = np.concatenate([ts[k][0] for k in kinds]).astype(np.float32)
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
Cp = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["C"]
Mp = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")["m"].astype(np.float32)   # parent means
K1 = len(Mp)
K2 = max(2, int(round(2000 / size)))
rng = np.random.default_rng(9000 + 31 * size + seed)
samp = np.sort(rng.choice(N, 200_000, replace=False))
Xs = np.asarray(mm[samp]); Rs = Xs - Mp[a1[samp]]
G_LIM = max(1, round(N / (0.5 * n * n)))
GS = sorted({1, 4, 16, G_LIM, 64} - {g for g in [64] if g > K1 // 4})
log(name, seed, "size", size, "K2", K2, "G list", GS, "G_lim", G_LIM)


def ekmeans(X, K, rng, iters=12):
    """Euclidean Lloyd k-means (the residual codebooks are not on the sphere)."""
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        a = nearest(X, C)
        M = np.zeros_like(C); np.add.at(M, a, X)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[~empty] /= cnt[~empty, None]
        M[empty] = X[rng.choice(len(X), int(empty.sum()))]
        C = M
    return C


def nearest(X, C, budget=20_000_000):
    h = 0.5 * (C * C).sum(1)
    step = max(256, budget // max(1, len(C)))
    return np.concatenate([(X[i:i + step] @ C.T - h).argmax(1) for i in range(0, len(X), step)])


def groups_of(G):
    if G == 1:
        return np.zeros(K1, np.int64)
    g = argmax_chunked(Cp, kmeans(Cp, G, np.random.default_rng(77 + G)))
    return g


systems = []   # each: dict(name, cfg, assign_fn(X, rows_idx) -> cell ids, cell score fn(Q) -> nQ x cells, ncells, scored, bytes)
# ---------------------------------------------------------------- additive (and rvq/tree) systems
for G in GS:
    grp = groups_of(G)
    gs = grp[a1[samp]]
    for basis in ("raw", "white"):
        W = np.zeros((G, K2, n), np.float32); T = [None] * G
        for g in range(G):
            Rg = Rs[gs == g]
            if len(Rg) < 4 * K2:
                Rg = Rs[rng.choice(len(Rs), 4 * K2 * 4, replace=False)]
            if basis == "raw":
                W[g] = ekmeans(Rg, K2, rng)
            else:
                ev, U = np.linalg.eigh(np.cov(Rg.T) + 1e-6 * np.eye(n))
                Tg = (U / np.sqrt(np.maximum(ev, 1e-9))).astype(np.float32)        # whitening map r -> r @ Tg
                Wz = ekmeans(Rg @ Tg, K2, rng)
                a = nearest(Rg @ Tg, Wz)
                Wr = np.zeros((K2, n), np.float32); np.add.at(Wr, a, Rg); c = np.bincount(a, minlength=K2)
                Wr[c > 0] /= c[c > 0, None]
                W[g] = Wr; T[g] = (Tg, Wz)
        systems.append(dict(sys="add", cfg=f"G{G}_{basis}", G=G, grp=grp, W=W, T=T, basis=basis,
                            ncells=K1 * K2, scored=K1 + G * K2, bytes_row=(K1 + G * K2) * n / N))
    log("add fitted G", G)
# rvq and tree with K2 = K2a * K2b
if K2 >= 4:
    K2a = 2 ** int(np.ceil(np.log2(K2) / 2)); K2b = K2 // K2a
    for G in (1, G_LIM):
        grp = groups_of(G); gs = grp[a1[samp]]
        W = np.zeros((G, K2a, n), np.float32)
        for g in range(G):
            Rg = Rs[gs == g]
            if len(Rg) < 4 * K2a:
                Rg = Rs[rng.choice(len(Rs), 16 * K2a, replace=False)]
            W[g] = ekmeans(Rg, K2a, rng)
        j = np.empty(len(Rs), np.int64)
        for g in range(G):
            sel = gs == g
            if sel.any():
                j[sel] = nearest(Rs[sel], W[g])
        R2 = Rs - W[gs, j]
        V = ekmeans(R2, K2b, rng)
        Vt = np.zeros((K2a, K2b, n), np.float32)
        for w in range(K2a):
            sel = j == w
            Vt[w] = ekmeans(R2[sel], K2b, rng) if sel.sum() >= 4 * K2b else V
        systems.append(dict(sys="rvq", cfg=f"G{G}_{K2a}x{K2b}", G=G, grp=grp, W=W, V=V, K2a=K2a, K2b=K2b,
                            ncells=K1 * K2a * K2b, scored=K1 + G * K2a + K2b, bytes_row=(K1 + G * K2a + K2b) * n / N))
        systems.append(dict(sys="tree", cfg=f"G{G}_{K2a}x{K2b}", G=G, grp=grp, W=W, Vt=Vt, K2a=K2a, K2b=K2b,
                            ncells=K1 * K2a * K2b, scored=K1 + G * K2a + K2a * K2b,
                            bytes_row=(K1 + G * K2a + K2a * K2b) * n / N))
    log("rvq/tree fitted")
# ---------------------------------------------------------------- inverted multi-index
Kh = int(round(np.sqrt(N / size)))
h = n // 2
ev, U = np.linalg.eigh(np.cov(Xs.T))
U = U[:, ::-1]; ev = ev[::-1]
lo, hi, sl, sh = [], [], 0.0, 0.0
for i in range(n):                               # PCA eigenvalue allocation: balance the products of eigenvalues
    if (sl <= sh and len(lo) < h) or len(hi) >= n - h:
        lo.append(i); sl += np.log(max(ev[i], 1e-12))
    else:
        hi.append(i); sh += np.log(max(ev[i], 1e-12))
R_pca = U[:, lo + hi].astype(np.float32)
R_rand = np.linalg.qr(np.random.default_rng(5).standard_normal((n, n)))[0].astype(np.float32)
R = R_pca.copy()
for it in range(6):                              # non-parametric OPQ
    Y = Xs @ R
    A = ekmeans(Y[:, :h], Kh, rng, 6); B = ekmeans(Y[:, h:], Kh, rng, 6)
    Yh = np.concatenate([A[nearest(Y[:, :h], A)], B[nearest(Y[:, h:], B)]], 1)
    u, _, vt = np.linalg.svd(Xs.T @ Yh)
    R = (u @ vt).astype(np.float32)
for rname, Rm in (("opq", R), ("pca", R_pca), ("rand", R_rand)):
    Y = Xs @ Rm
    A = ekmeans(Y[:, :h], Kh, rng); B = ekmeans(Y[:, h:], Kh, rng)
    systems.append(dict(sys="imi", cfg=f"{rname}_{Kh}x{Kh}", R=Rm, A=A, B=B, Kh=Kh, ncells=Kh * Kh, scored=2 * Kh,
                        bytes_row=2 * Kh * h / N))
log("imi fitted", Kh)
del Xs, Rs


def assign_sys(s, X, c):
    """cell ids of rows X with parents c"""
    if s["sys"] == "imi":
        Y = X @ s["R"]
        return nearest(Y[:, :h], s["A"]) * s["Kh"] + nearest(Y[:, h:], s["B"])
    R = X - Mp[c]
    g = s["grp"][c]
    out = np.empty(len(X), np.int64)
    if s["sys"] == "add":
        for gg in np.unique(g):
            sel = g == gg
            if s["basis"] == "raw":
                out[sel] = nearest(R[sel], s["W"][gg])
            else:
                Tg, Wz = s["T"][gg]
                out[sel] = nearest(R[sel] @ Tg, Wz)
        return c * K2 + out
    j = np.empty(len(X), np.int64)
    for gg in np.unique(g):
        sel = g == gg
        j[sel] = nearest(R[sel], s["W"][gg])
    R2 = R - s["W"][g, j]
    l = np.empty(len(X), np.int64)
    if s["sys"] == "rvq":
        l = nearest(R2, s["V"])
    else:
        for w in np.unique(j):
            sel = j == w
            l[sel] = nearest(R2[sel], s["Vt"][w])
    return (c * s["K2a"] + j) * s["K2b"] + l


def score_sys(s, Q):
    """composed score of every cell, nQ x ncells"""
    if s["sys"] == "imi":
        Y = Q @ s["R"]
        return ((Y[:, :h] @ s["A"].T)[:, :, None] + (Y[:, h:] @ s["B"].T)[:, None, :]).reshape(len(Q), -1)
    P = Q @ Mp.T                                                   # nQ x K1
    if s["sys"] == "add":
        Wq = np.einsum("qn,gkn->qgk", Q, s["W"])                    # nQ x G x K2
        return (P[:, :, None] + Wq[:, s["grp"], :]).reshape(len(Q), -1)
    Wq = np.einsum("qn,gkn->qgk", Q, s["W"])[:, s["grp"], :]        # nQ x K1 x K2a
    if s["sys"] == "rvq":
        Vq = Q @ s["V"].T                                           # nQ x K2b
        return (P[:, :, None, None] + Wq[:, :, :, None] + Vq[:, None, None, :]).reshape(len(Q), -1)
    Vq = np.einsum("qn,wkn->qwk", Q, s["Vt"])                       # nQ x K2a x K2b
    return (P[:, :, None, None] + Wq[:, :, :, None] + Vq[:, None, :, :]).reshape(len(Q), -1)


for s in systems:
    s["assign"] = np.empty(N, np.int64)
    s["msum"] = np.zeros((s["ncells"], n), np.float32)
for st, X in corpus_chunks(name, 10000):
    c = a1[st:st + len(X)]
    for s in systems:
        a = assign_sys(s, X, c)
        s["assign"][st:st + len(X)] = a
        o = np.argsort(a, kind="stable"); ao = a[o]
        stt = np.concatenate([[0], np.flatnonzero(np.diff(ao)) + 1])
        s["msum"][ao[stt]] += np.add.reduceat(X[o], stt, axis=0)
    if st % 200000 == 0:
        log("assign", st)

out = []
for s in systems:
    nc_full = np.bincount(s["assign"], minlength=s["ncells"]).astype(np.float64)
    keep = np.flatnonzero(nc_full > 0)
    nc = nc_full[keep]
    remap = -np.ones(s["ncells"], np.int64); remap[keep] = np.arange(len(keep))
    acell = remap[s["assign"]]
    Mc = s["msum"][keep] / nc[:, None].astype(np.float32)
    comp = score_sys(s, Q)[:, keep]
    exact = Q @ Mc.T
    o = 0
    for kind in kinds:
        Qk, T = ts[kind]
        Nc = neighbour_counts(acell, T, len(keep))
        for oname, key in (("composed", comp[o:o + len(Qk)]), ("exact_mean_same_cells", exact[o:o + len(Qk)])):
            rows, rec, _ = curves(key, nc, Nc)
            for r in RECALLS:
                rw, cr = at(rows, rec, r)
                out.append(dict(dataset=name, kind=kind, seed=seed, size=size, system=s["sys"], cfg=s["cfg"],
                                cells=len(keep), mean_cell=N / len(keep), order=oname, recall=r, rows_read=rw,
                                cells_read=cr, scored=s["scored"], bytes_row=s["bytes_row"]))
        o += len(Qk)
    log(s["sys"], s["cfg"], "cells", len(keep), "rows@0.95", [x["rows_read"] for x in out[-6:] if x["recall"] == 0.95])
    del s["msum"]
keys = list(out[0])
with open(f"{WORK}/{name}/m3_{size}_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(out)
log("written")
