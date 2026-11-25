# Proposal 09 (what predicts rows): shared helpers. IDEALISED READER, as gates A and small-cells: whole cells, the
# exact per-cell mean score mu_c = q.m_c (m_c the mean of the cell's rows), exact search inside a read cell, the same
# number of cells for every query, linear interpolation to a mean recall@10.  Definitions of `curves`/`at` are those
# of gates/small-cells/common.py, so counts join onto that gate's tables.
# Pin: taskset -c 3, OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1.  Scratch: /home/user/liminal-data/work/p09.
import os, time
import numpy as np
import scipy.sparse as sp

PREP = "/home/user/liminal-data/prep"
GA = "/home/user/liminal-data/work/gateA"
SC = "/home/user/liminal-data/work/small-cells"
W9 = "/home/user/liminal-data/work/p09"
K_ANS = 10
T0 = time.time()
BETAS = np.arange(0, 244, 4, dtype=np.float64)       # tilts, in units of 1/score (61 values)


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def corpus_chunks(name, chunk=20000):
    path = f"{PREP}/{name}/corpus.npy"
    mm = np.load(path, mmap_mode="r"); N, n = mm.shape; off = mm.offset; del mm
    with open(path, "rb") as f:
        for s in range(0, N, chunk):
            e = min(N, s + chunk)
            f.seek(off + 4 * n * s)
            yield s, np.fromfile(f, dtype=np.float32, count=(e - s) * n).reshape(e - s, n)


def corpus_rows(name, idx):
    mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    o = np.argsort(idx); out = np.empty((len(idx), mm.shape[1]), np.float32)
    out[o] = np.asarray(mm[np.asarray(idx)[o]])
    return out


def cell_means(name, assigns):
    """One pass. assigns: {tag: int array (N,)} -> {tag: (M float32 (K, n), nc float64 (K,))}; also 'xbar', 'T'."""
    acc = {}
    for t, a in assigns.items():
        acc[t] = None
    xs = None; T = None
    for s, X in corpus_chunks(name):
        m, n = X.shape
        if xs is None:
            xs = np.zeros(n); T = np.zeros((n, n))
            for t, a in assigns.items():
                acc[t] = np.zeros((int(a.max()) + 1, n))
        xs += X.sum(0, dtype=np.float64); T += (X.T @ X).astype(np.float64)
        ar = np.arange(m)
        for t, a in assigns.items():
            A = sp.csr_matrix((np.ones(m, np.float32), (a[s:s + m], ar)), shape=(acc[t].shape[0], m))
            acc[t] += A @ X
    out = {}
    for t, a in assigns.items():
        nc = np.bincount(a, minlength=acc[t].shape[0]).astype(np.float64)
        out[t] = ((acc[t] / np.maximum(nc, 1)[:, None]).astype(np.float32), nc)
    N = len(next(iter(assigns.values())))
    out["xbar"] = xs / N; out["T"] = T / N
    return out


def at(rows, rec, r):
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan
    if m == 0:
        return 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows[m - 1] + f * (rows[m] - rows[m - 1])


def evaluate(M, nc, assign, Q, ids, sc, self_rows=None, leaveout=False, bias=None, block=250, betas=BETAS,
             Ypre=None):
    """Per (query, answer) pair, under the key y_c(q) = q.M_c (+ bias_c):
         a     the answer cell's key;  s  the answer's score;  U  the mass of cells whose key is >= a (out-ranking
         mass, the answer's own cell included);  rk  their number;  ncell  the answer cell's rows
       per query: ybar, ysd (mass-weighted mean and sd of the keys over cells), Lam[q, b] = ln sum_c eta_c exp(beta_b y_c)
       and the fixed-count curve (mean rows, mean recall after m cells).
       self_rows: corpus row index of each query when queries are corpus rows; the row is then removed from its own
       cell's mean (and is not one of its own answers).  leaveout: every answer row is removed from its cell's mean
       for that query (the small-cells gate's leave-out keys); a cell emptied by this gets key -inf.
       Ypre: the keys themselves (nq x K), for a key that is not q.M_c; self_rows and leaveout must then be off."""
    K = len(nc); N = nc.sum(); eta = nc / N; leta = np.log(np.maximum(eta, 1e-300)).astype(np.float32)
    nq = len(ids); ids = ids[:, :K_ANS]; sc = sc[:, :K_ANS].astype(np.float64)
    L = assign[ids]
    out = dict(a=np.zeros((nq, K_ANS)), s=sc.copy(), U=np.zeros((nq, K_ANS)), rk=np.zeros((nq, K_ANS)),
               ncell=nc[L], ybar=np.zeros(nq), ysd=np.zeros(nq), Lam=np.zeros((nq, len(betas))),
               ymax=np.zeros(nq))
    rows_c = np.zeros(K + 1); rec_c = np.zeros(K + 1)
    for b0 in range(0, nq, block):
        sl = slice(b0, min(nq, b0 + block)); nb = sl.stop - sl.start
        Y = (Q[sl] @ M.T).astype(np.float64) if Ypre is None else Ypre[sl].astype(np.float64)
        if bias is not None:
            Y += bias[None, :]
        Lb = L[sl]; ar = np.arange(nb)
        neff = np.broadcast_to(nc, (nb, K)).copy() if (self_rows is not None or leaveout) else None
        if self_rows is not None:
            c0 = assign[self_rows[sl]]
            tot = Y[ar, c0] * nc[c0] - 1.0                      # q.q = 1 for unit rows
            neff[ar, c0] -= 1
            Y[ar, c0] = np.where(neff[ar, c0] > 0, tot / np.maximum(neff[ar, c0], 1), -np.inf)
        if leaveout:
            S1 = np.zeros((nb, K)); A1 = np.zeros((nb, K))
            np.add.at(S1, (np.repeat(ar, K_ANS), Lb.ravel()), sc[sl].ravel())
            np.add.at(A1, (np.repeat(ar, K_ANS), Lb.ravel()), 1.0)
            hit = A1 > 0
            n2 = neff - A1
            Y = np.where(hit, np.where(n2 > 0, (Y * neff - S1) / np.maximum(n2, 1), -np.inf), Y)
            del S1, A1, n2
        fin = np.isfinite(Y)
        Yf = np.where(fin, Y, 0.0)
        out["ybar"][sl] = Yf @ eta
        out["ysd"][sl] = np.sqrt(np.maximum((Yf ** 2) @ eta - out["ybar"][sl] ** 2, 0))
        ymax = np.where(fin, Y, -np.inf).max(1); out["ymax"][sl] = ymax
        Yc = (np.where(fin, Y, -1e9) - ymax[:, None]).astype(np.float32)
        for j, be in enumerate(betas):
            out["Lam"][sl, j] = np.log(np.exp(np.float32(be) * Yc) @ eta.astype(np.float32)) + be * ymax
        order = np.argsort(-Y, axis=1, kind="stable")
        cm = np.cumsum(eta[order], 1)
        inv = np.empty_like(order); np.put_along_axis(inv, order, np.broadcast_to(np.arange(K), (nb, K)), 1)
        pos = np.take_along_axis(inv, Lb, 1)
        out["a"][sl] = np.take_along_axis(Y, Lb, 1)
        out["U"][sl] = np.take_along_axis(cm, pos, 1)
        out["rk"][sl] = pos + 1
        found = np.zeros((nb, K)); np.add.at(found, (np.repeat(ar, K_ANS), pos.ravel()), 1.0)
        rows_c[1:] += np.cumsum(nc[order], 1).sum(0); rec_c[1:] += np.cumsum(found, 1).sum(0) / K_ANS
        del Y, Yc, order, cm, inv, found
    out["rows_curve"] = rows_c / nq; out["rec_curve"] = rec_c / nq
    return out


def rows_at(ev, r):
    return at(ev["rows_curve"], ev["rec_curve"], r)


def rate(ev, betas=BETAS):
    """Cramer rate of the answer cell's key in the query's field of keys: sup_beta [beta a - Lam_q(beta)] on the grid.
       ln U <= -rate (Markov), for every pair."""
    a = ev["a"]                                               # nq x 10
    v = betas[None, None, :] * a[:, :, None] - ev["Lam"][:, None, :]
    v = np.where(np.isfinite(v), v, -np.inf)
    j = v.argmax(2)
    return v.max(2), betas[j]


def ce(ev, betas=BETAS):
    """Mean over pairs of Lam_q(beta) - beta a, for each beta on the grid (the Gibbs router's log loss against eta)."""
    a = np.where(np.isfinite(ev["a"]), ev["a"], np.nan)
    return np.nanmean(ev["Lam"][:, None, :] - betas[None, None, :] * a[:, :, None], axis=(0, 1))


def theta(M, nc, Q, T, xbar):
    """Share of the variance of q.x over the rows explained by the cells, per query (cells' exact means)."""
    eta = nc / nc.sum()
    Y = (Q @ M.T).astype(np.float64)
    mb = Y @ eta
    between = (Y ** 2) @ eta - mb ** 2
    tot = np.einsum("qi,ij,qj->q", Q.astype(np.float64), T, Q.astype(np.float64)) - (Q @ xbar) ** 2
    return between / tot, between, tot


# ------------------------------------------------------------------ the shared-codebook cells of the small-cells gate
def ekmeans(X, K, rng, iters=12):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        a = nearest(X, C)
        Mm = np.zeros_like(C); np.add.at(Mm, a, X)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        Mm[~empty] /= cnt[~empty, None]
        Mm[empty] = X[rng.choice(len(X), int(empty.sum()))]
        C = Mm
    return C


def nearest(X, C, budget=20_000_000):
    h = 0.5 * (C * C).sum(1)
    step = max(256, budget // max(1, len(C)))
    return np.concatenate([(X[i:i + step] @ C.T - h).argmax(1) for i in range(0, len(X), step)])


def skmeans(S, K, rng, iters=12):
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = np.concatenate([(S[i:i + 20000] @ C.T).argmax(1) for i in range(0, len(S), 20000)])
        Mm = np.zeros_like(C); np.add.at(Mm, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        Mm[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = Mm / np.linalg.norm(Mm, axis=1, keepdims=True)
    return C


def build_add(name, seed, size, G, Mp):
    """compose.py's `add` system, raw basis: cells (c, j) = rows of 2,000-row parent c nearest (Euclidean, residual
       about the parent's mean Mp[c]) to codeword j of the K2-word codebook shared by the parents of c's group.
       Same procedure and sample size as compose.py; the random draws differ (compose.py fits several G in sequence)."""
    P = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz"); a1 = P["assign"]; Cp = P["C"]
    mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N, n = mm.shape
    K1 = len(Mp); K2 = max(2, int(round(2000 / size)))
    rng = np.random.default_rng(9000 + 31 * size + seed)
    samp = np.sort(rng.choice(N, 200_000, replace=False))
    Xs = np.asarray(mm[samp]); Rs = Xs - Mp[a1[samp]]
    if G == 1:
        grp = np.zeros(K1, np.int64)
    elif G >= K1:
        grp = np.arange(K1)
    else:
        grp = (Cp @ skmeans(Cp, G, np.random.default_rng(77 + G)).T).argmax(1)
    gs = grp[a1[samp]]
    W = np.zeros((grp.max() + 1, K2, n), np.float32)
    for g in range(grp.max() + 1):
        Rg = Rs[gs == g]
        if len(Rg) < 4 * K2:
            Rg = Rs[rng.choice(len(Rs), 16 * K2, replace=False)]
        W[g] = ekmeans(Rg, K2, rng)
    out = np.empty(N, np.int64)
    for s, X in corpus_chunks(name):
        c = a1[s:s + len(X)]; R = X - Mp[c]; g = grp[c]; j = np.empty(len(X), np.int64)
        for gg in np.unique(g):
            sel = g == gg
            j[sel] = nearest(R[sel], W[gg])
        out[s:s + len(X)] = c * K2 + j
    keep, comp = np.unique(out, return_inverse=True)
    return comp.astype(np.int32), (keep // K2).astype(np.int32), dict(grp=grp, W=W, K2=K2)
