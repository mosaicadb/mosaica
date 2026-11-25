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
import csv, os, sys
import numpy as np
from common import WORK, PREP, RECALLS, PSIS, K_ANS, log, corpus_mm, corpus_chunks, test_sets, curves, at, \
    neighbour_counts, argmax_chunked, kmeans

name, seed, size = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
mm = corpus_mm(name); N, n = mm.shape
ts = test_sets(name)
if len(sys.argv) > 4:
    ts = {k: ts[k] for k in sys.argv[4].split(",")}
kinds = list(ts)
KTAG = "" if len(sys.argv) <= 4 else "_" + sys.argv[4].replace(",", "+")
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
LIGHT = bool(os.environ.get("COMPOSE_LIGHT"))    # spreads (S2, S5) for add G_lim raw only: memory under 3 GB at LAION
ONLY_G = os.environ.get("COMPOSE_GS")          # control run: only these G (e.g. G = K1, one codebook a parent)
if ONLY_G:
    GS = [K1 if x == "K1" else int(x) for x in ONLY_G.split(",")]
    KTAG += "_G" + ONLY_G.replace(",", "-")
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


def composed_centre(s, cid):
    """the composed centre of each row's cell (rows given by their cell ids)"""
    if s["sys"] == "imi":
        Kh_ = s["Kh"]
        return np.concatenate([s["A"][cid // Kh_], s["B"][cid % Kh_]], 1) @ s["R"].T
    if s["sys"] == "add":
        c = cid // K2; j = cid % K2
        return Mp[c] + s["W"][s["grp"][c], j]
    c = cid // (s["K2a"] * s["K2b"]); jl = cid % (s["K2a"] * s["K2b"]); j = jl // s["K2b"]; l = jl % s["K2b"]
    v = s["V"][l] if s["sys"] == "rvq" else s["Vt"][j, l]
    return Mp[c] + s["W"][s["grp"][c], j] + v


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
    for basis in (("raw", "white") if G == G_LIM else ("raw",)):   # the whitened basis lost at every G at 500 rows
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
if K2 >= 4 and not ONLY_G:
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
if ONLY_G:
    Kh = 0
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
for it in range(0 if ONLY_G else 6):              # non-parametric OPQ
    Y = Xs @ R
    A = ekmeans(Y[:, :h], Kh, rng, 6); B = ekmeans(Y[:, h:], Kh, rng, 6)
    Yh = np.concatenate([A[nearest(Y[:, :h], A)], B[nearest(Y[:, h:], B)]], 1)
    u, _, vt = np.linalg.svd(Xs.T @ Yh)
    R = (u @ vt).astype(np.float32)
for rname, Rm in (() if ONLY_G else (("opq", R), ("pca", R_pca), ("rand", R_rand))):
    Y = Xs @ Rm
    A = ekmeans(Y[:, :h], Kh, rng); B = ekmeans(Y[:, h:], Kh, rng)
    systems.append(dict(sys="imi", cfg=f"{rname}_{Kh}x{Kh}", R=Rm, A=A, B=B, Kh=Kh, ncells=Kh * Kh, scored=2 * Kh,
                        bytes_row=2 * Kh * h / N))
log("imi fitted", Kh)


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


for s_ in systems:
    s_["spread"] = ((s_["sys"] == "add" and s_["G"] == G_LIM and (s_["basis"] == "raw" or not LIGHT))
                    or (s_["sys"] in ("rvq", "tree") and s_["G"] == G_LIM and not LIGHT)) \
        and not os.environ.get("COMPOSE_NOSPREAD")              # seeds 1, 2: rows and the ledger only
# rank-16 spreads per (group, code), from the sample: residual about the composed centre
SAMP_A1 = a1[samp]
for s_ in systems:
    if not s_["spread"]:
        continue
    cid = assign_sys(s_, Xs, SAMP_A1)
    cpp = s_["ncells"] // K1
    gc = s_["grp"][SAMP_A1] * cpp + cid % cpp                     # (group, code) of each sample row
    cen = composed_centre(s_, cid)
    Rres = Xs - cen
    ng = s_["G"] * cpp
    s_["r16"] = np.zeros((ng, 16, n), np.float32)                  # sqrt(lambda_i / m) u_i
    o_ = np.argsort(gc, kind="stable"); b_ = np.searchsorted(gc[o_], np.arange(ng + 1))
    for t in range(ng):
        blk = Rres[o_[b_[t]:b_[t + 1]]]
        if len(blk) < 2:
            continue
        _, S_, Vt = np.linalg.svd(blk, full_matrices=False)
        r = min(16, len(S_))
        s_["r16"][t, :r] = (S_[:r, None] / np.sqrt(len(blk))) * Vt[:r]
    log("rank-16 spreads", s_["sys"], s_["cfg"])

del Xs, Rs
for _v in ("Rres", "cen", "cid", "gc", "Y", "Yh", "R2", "Rg", "blk", "o_", "SAMP_A1", "samp", "gs", "j"):
    globals().pop(_v, None)                     # fitting temporaries (several 100 MB each at LAION)
import gc as _gc; _gc.collect()

# ---------------------------------------------------------------- corpus pass: membership, cell means; for the systems
# with spreads, the exact cell sums of q.x and (q.x)^2 and the pooled (group, code) sums of (q.(x - composed centre))^2
nQ = len(Q)
for s in systems:
    s["assign"] = np.empty(N, np.int64)
    s["msum"] = np.zeros((s["ncells"], n), np.float32)
    if s["spread"]:
        cpp = s["ncells"] // K1
        s["s1"] = np.zeros((s["ncells"], nQ), np.float32); s["s2"] = np.zeros((s["ncells"], nQ), np.float32)
        s["gsq"] = np.zeros((s["G"] * cpp, nQ), np.float32); s["gn"] = np.zeros(s["G"] * cpp)


def red(acc, idx, V):
    o = np.argsort(idx, kind="stable"); io = idx[o]
    st = np.concatenate([[0], np.flatnonzero(np.diff(io)) + 1])
    acc[io[st]] += np.add.reduceat(V[o], st, axis=0)


for st, X in corpus_chunks(name, 10000):
    c = a1[st:st + len(X)]
    SQ = None
    for s in systems:
        a = assign_sys(s, X, c)
        s["assign"][st:st + len(X)] = a
        red(s["msum"], a, X)
        if s["spread"]:
            if SQ is None:
                SQ = X @ Q.T
            red(s["s1"], a, SQ); red(s["s2"], a, SQ * SQ)
            cpp = s["ncells"] // K1
            gc = s["grp"][c] * cpp + a % cpp
            Rq = SQ - composed_centre(s, a) @ Q.T
            red(s["gsq"], gc, Rq * Rq); s["gn"] += np.bincount(gc, minlength=len(s["gn"]))
    if st % 200000 == 0:
        log("assign", st)

# ---------------------------------------------------------------- per-query parent statistics (for the ledger, S2, S5)
Ap = np.load(f"{WORK}/{name}/acc_flat_pc2000_s{seed}.npz")
kidx = {k: i for i, k in enumerate(Ap["kinds"])}
allk = list(Ap["kinds"]); offs = np.cumsum([0] + [len(test_sets(name)[k][0]) for k in allk])
sel = np.concatenate([np.arange(offs[kidx[k]], offs[kidx[k] + 1]) for k in kinds])
mup = Ap["mu"][sel].astype(np.float64); sigp = Ap["sig"][sel].astype(np.float64); ncp = Ap["nc"]
mbar = mup @ ncp / N
Vtot = ((sigp ** 2 + (mup - mbar[:, None]) ** 2) @ ncp) / N
th_c = (((mup - mbar[:, None]) ** 2) @ ncp) / N / Vtot
# free nested cells at the same size: exact share
try:
    An = np.load(f"{WORK}/{name}/acc_nest_pc{size}_s{seed}.npz")
    mun = An["mu"][sel].astype(np.float64)
    th_free = (((mun - mbar[:, None]) ** 2) @ An["nc"]) / N / Vtot
    th_free_within = ((((mun - mup[:, An["parent"]]) ** 2) @ An["nc"]) / ((sigp ** 2) @ ncp))
except FileNotFoundError:
    th_free = np.full(len(sel), np.nan); th_free_within = th_free

out, ledger, s2rows, s5rows = [], [], [], []
PSI_P = [0, 1, 2, 3, 4, 6, 8]


def best_psi_rows(base, sp, nc, Nc, r):
    best = (np.inf, None)
    for p in PSIS:
        rw = at(*curves(base + p * sp, nc, Nc)[:2], r)[0]
        if rw < best[0]:
            best = (rw, p)
    return best


def lazy(ks, kap, cpar, nc, Nc, nsub, grp_of_par):
    eff = np.minimum(ks, kap[:, cpar])
    order = np.lexsort((-ks, -eff), axis=1)
    rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    rec = np.concatenate([[0], np.cumsum(np.take_along_axis(Nc, order, 1), 1).mean(0) / K_ANS])
    return rows, rec, np.take_along_axis(eff, order, 1)


for s in systems:
    nc_full = np.bincount(s["assign"], minlength=s["ncells"]).astype(np.float64)
    keep = np.flatnonzero(nc_full > 0)
    nc = nc_full[keep]
    remap = -np.ones(s["ncells"], np.int64); remap[keep] = np.arange(len(keep))
    acell = remap[s["assign"]]
    Mc = s["msum"][keep] / nc[:, None].astype(np.float32)
    comp = score_sys(s, Q)[:, keep].astype(np.float32)
    exact = (Q @ Mc.T).astype(np.float32)
    is_par = s["sys"] != "imi"
    if is_par:
        cpp = s["ncells"] // K1
        cpar = keep // cpp
        gcode = s["grp"][cpar] * cpp + keep % cpp
    # ----- S1 ledger (per query, then averaged; and pooled)
    w = nc / N
    th_ex = (((exact - mbar[:, None]) ** 2) @ w) / Vtot
    em = exact @ w; cm = comp @ w
    cov = ((exact - em[:, None]) * (comp - cm[:, None])) @ w
    ve = ((exact - em[:, None]) ** 2) @ w; vc = ((comp - cm[:, None]) ** 2) @ w
    corr2 = cov ** 2 / (ve * vc)
    th_key = corr2 * th_ex
    if is_par:
        dpar = exact - mup[:, cpar]; dkey = comp - mup[:, cpar]
        slope = float(np.mean((dpar * dkey) @ w / ((dkey * dkey) @ w)))
        within_own = float(np.mean(((dpar ** 2) @ w) / ((sigp ** 2) @ ncp / N)))
    else:
        slope = within_own = np.nan
    # pooled over queries: centre each query's values, then pool
    ledger.append(dict(dataset=name, kinds="+".join(kinds), seed=seed, size=size, system=s["sys"], cfg=s["cfg"],
                       cells=len(keep), theta_c=th_c.mean(), theta_ex_free=np.nanmean(th_free),
                       theta_ex_sys=th_ex.mean(), theta_key_sys=th_key.mean(), theta_het=(th_ex - th_key).mean(),
                       slope=slope, within_share_own=within_own, within_share_free=np.nanmean(th_free_within),
                       lam=(th_key.mean() - th_c.mean()) / (np.nanmean(th_free) - th_c.mean()),
                       membership=(th_ex.mean() - th_c.mean()) / (np.nanmean(th_free) - th_c.mean()),
                       key_ratio=th_key.mean() / th_ex.mean()))
    # ----- spreads
    if s["spread"]:
        mu_e = s["s1"][keep].T / nc[None, :]; sig_iv = np.sqrt(np.maximum(s["s2"][keep].T / nc[None, :] - mu_e ** 2, 0))
        gn = np.maximum(s["gn"], 1)
        sig_iii = np.sqrt(s["gsq"].T / gn[None, :])[:, gcode]
        r16 = np.sqrt(((np.einsum("qn,gin->qgi", Q, s["r16"])) ** 2).sum(2))[:, gcode]
        thF = within_own
        sig_ii = (sigp[:, cpar] * np.sqrt(max(0.0, 1 - thF))).astype(np.float32)
        sig_iii = sig_iii.astype(np.float32); r16 = r16.astype(np.float32); sig_iv = sig_iv.astype(np.float32)
        del mu_e
    o = 0
    for kind in kinds:
        Qk, T = ts[kind]
        nq = len(Qk); qs = slice(o, o + nq)
        Nc = neighbour_counts(acell, T, len(keep))
        for oname, key in (("composed", comp[qs]), ("exact_mean_same_cells", exact[qs])):
            rows, rec, _ = curves(key, nc, Nc)
            for r in RECALLS:
                rw, cr = at(rows, rec, r)
                out.append(dict(dataset=name, kind=kind, seed=seed, size=size, system=s["sys"], cfg=s["cfg"],
                                cells=len(keep), mean_cell=N / len(keep), order=oname, recall=r, rows_read=rw,
                                cells_read=cr, scored=s["scored"], bytes_row=s["bytes_row"]))
        if s["spread"]:
            arms = [("composed", "0", comp[qs], 0 * comp[qs]), ("composed", "ii_parent_scaled", comp[qs], sig_ii[qs]),
                    ("composed", "iii_group_code_exact", comp[qs], sig_iii[qs]),
                    ("composed", "iii_group_code_rank16", comp[qs], r16[qs]),
                    ("composed", "iv_cell_exact", comp[qs], sig_iv[qs]),
                    ("exact_mean", "iv_cell_exact", exact[qs], sig_iv[qs])]
            for r in RECALLS:
                bestp = {}
                for kname, sname, kk, sp in arms:
                    rw, p = best_psi_rows(kk, sp, nc, Nc, r)
                    bestp[sname + kname] = p
                    s2rows.append(dict(dataset=name, kind=kind, seed=seed, size=size, system=s["sys"], cfg=s["cfg"],
                                       key=kname, spread=sname, recall=r, psi=p, rows_read=rw))
                # S5: lazy two-stage reader with key composed + psi * rank-16 spread
                p16 = bestp["iii_group_code_rank16composed"]
                ks = comp[qs] + p16 * r16[qs]
                full = at(*curves(ks, nc, Nc)[:2], r)[0]
                # flat parents' own order: clusters read to recall r by mu_p + psi sigma_p (best psi)
                L = a1[T[:, :K_ANS]]
                Ncp = np.zeros((nq, K1)); np.add.at(Ncp, (np.repeat(np.arange(nq), K_ANS), L.ravel()), 1)
                par_read = min(at(*curves(mup[qs] + pp * sigp[qs], ncp, Ncp)[:2], r)[1] for pp in PSIS)
                for pp in PSI_P:
                    kap = mup[qs] + pp * sigp[qs]
                    rows, rec, effs = lazy(ks, kap, cpar, nc, Nc, None, None)
                    rw, cr = at(rows, rec, r)
                    if np.isnan(rw):
                        continue
                    m = int(np.ceil(cr))
                    po = np.zeros(nq); gt = np.zeros(nq)
                    for q in range(nq):
                        opened = np.flatnonzero(kap[q] >= effs[q, max(m, 1) - 1])
                        po[q] = len(opened); gt[q] = len(np.unique(s["grp"][opened]))
                    s5rows.append(dict(dataset=name, kind=kind, seed=seed, size=size, system=s["sys"], cfg=s["cfg"],
                                       recall=r, psi=p16, psi_parent=pp, rows_read=rw, rows_all_keys=full,
                                       cells_read=cr, parents_scored=K1, parents_opened=po.mean(),
                                       parents_flat_order_reads=par_read, groups_touched=gt.mean(),
                                       cell_keys_formed=po.mean() * cpp, F=cpp))
        o += nq
    log(s["sys"], s["cfg"], "cells", len(keep), "lam %.2f" % ledger[-1]["lam"],
        "rows@0.9", [round(x["rows_read"]) for x in out[-6:] if x["recall"] == 0.9])
    for k_ in ("msum", "s1", "s2", "gsq"):
        s.pop(k_, None)


def dump(rows_, fn):
    if not rows_:
        return
    with open(fn, "w", newline="") as fh:
        w_ = csv.DictWriter(fh, list(rows_[0])); w_.writeheader(); w_.writerows(rows_)


dump(out, f"{WORK}/{name}/m3_{size}_s{seed}{KTAG}.csv")
dump(ledger, f"{WORK}/{name}/s1_{size}_s{seed}{KTAG}.csv")
dump(s2rows, f"{WORK}/{name}/s2_{size}_s{seed}{KTAG}.csv")
dump(s5rows, f"{WORK}/{name}/s5_{size}_s{seed}{KTAG}.csv")
log("written")
