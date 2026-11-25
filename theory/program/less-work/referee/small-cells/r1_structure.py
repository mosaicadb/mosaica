# Referee check R1: why do shared-codebook ("composed") cells read 2 to 5 times the rows of free cells when the variance
# ledger says they explain as much? Refits the gate's `add` system at G = G_lim (raw basis; a replication, not the
# gate's own draw) and sets it beside the gate's free nested cells of the same nominal size, with diagnostics the
# ledger does not have:
#   sizes      cells, coefficient of variation of the cell size, mean size of the cell of a random row and of an answer
#   rows       rows / cells to recall 0.9 by the key, by the exact mean of the same cells, by the leave-out exact mean,
#              and by the clairvoyant order
#   ledger     theta_c, theta_ex, theta_key (the gate's definitions)
#   tail       for every answer a in parent c: e_a = s_a - mu_c (its height over its parent's mean) and
#              c_a = key(cell of a) - mu_c (what the key shows of it). A linear regression of key on score inside a
#              parent, which is what joint normality gives, predicts c_a = beta_c e_a with
#              beta_c = Cov_rows(key - mu_c, s - mu_c) / sigma_c^2 (= the cells' share of the parent's variance when the
#              key is the exact mean). TSR = sum_a c_a / sum_a beta_c e_a is 1 under that model.
#   law of Z   Z = the key standardised over rows per query; the 10th percentile of Z over answers (the cut for recall
#              0.9), the rows above that cut (measured, and for a normal Z), and the share of rows with Z above 2, 3, 4.
# IDEALISED READER, as the gate's.   python3 r1_structure.py <name> <kind> <size>
import sys
import numpy as np
from scipy.stats import norm
from rcommon import *

name, kind, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
seed = 0
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N, n = mm.shape
Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32); nq = len(Q)
tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
T = tr["ids"][:, :K_ANS]; SC = tr["scores"][:, :K_ANS].astype(np.float64)
P = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz"); a1 = P["assign"]; Cp = P["C"]
Ap = np.load(f"{GATE}/{name}/acc_flat_pc2000_s{seed}.npz"); ks = kind_slice(name, kind)
Mp = Ap["m"].astype(np.float32); mup = Ap["mu"][ks].astype(np.float64); sigp = Ap["sig"][ks].astype(np.float64)
ncp = Ap["nc"]; K1 = len(Mp)
mbar = mup @ ncp / N
Vtot = ((sigp ** 2 + (mup - mbar[:, None]) ** 2) @ ncp) / N
th_c = ((((mup - mbar[:, None]) ** 2) @ ncp) / N / Vtot).mean()
zs_ans = ((SC - mbar[:, None]) / np.sqrt(Vtot)[:, None])
log(name, kind, size, "N", N, "K1", K1, "theta_c %.3f" % th_c, "mean standardised answer score %.2f" % zs_ans.mean())
print(f"# {name} {kind} size {size}: parents theta_c {th_c:.3f}; answers' standardised score: mean {zs_ans.mean():.2f},"
      f" 10th percentile {np.percentile(zs_ans, 10):.2f}; a normal score with k/N = {K_ANS / N:.2e} has z_T = {norm.isf(K_ANS / N):.2f}")


def diag(label, assign, nc, par, key, exact):
    S = len(nc); w = nc / N
    order = np.argsort(par, kind="stable"); st = np.concatenate([[0], np.flatnonzero(np.diff(par[order])) + 1])
    assert len(st) == K1
    Nc = neighbour_counts(assign, T, S)
    L = assign[T]; parL = par[L]
    mupL = np.take_along_axis(mup, parL, 1); e = SC - mupL
    out = dict(system=label, cells=S, size_cv=float(nc.std() / nc.mean()), size_of_random_rows_cell=float((nc ** 2).sum() / N),
               size_of_answers_cell=float(nc[L].mean()), answer_cells_per_query=float((Nc > 0).sum(1).mean()))
    th_ex = (((exact - mbar[:, None]) ** 2) @ w) / Vtot
    em = exact @ w; km = key @ w
    cov = ((exact - em[:, None]) * (key - km[:, None])) @ w
    ve = ((exact - em[:, None]) ** 2) @ w; vk = ((key - km[:, None]) ** 2) @ w
    out["theta_ex"] = float(th_ex.mean()); out["theta_key"] = float((cov ** 2 / (ve * vk) * th_ex).mean())
    for r in (0.9, 0.95):
        rw, cl = rows_at(key, nc, Nc, r); out[f"rows_key_{r}"] = rw; out[f"cells_key_{r}"] = cl
        out[f"rows_exact_{r}"] = rows_at(exact, nc, Nc, r)[0]
    lo = leaveout_mu(exact.astype(np.float32), nc, assign, T, SC)
    out["rows_leaveout_exact_0.9"] = rows_at(lo, nc, Nc, 0.9)[0]
    cr, cc = rows_at(clair_key(Nc, nc, exact), nc, Nc, 0.9); out["rows_clairvoyant_0.9"] = cr; out["cells_clairvoyant_0.9"] = cc
    # tail slope ratio
    dk = key - mup[:, par]; dx = exact - mup[:, par]
    den = ncp[None, :] * sigp ** 2
    for nm, kk in (("key", key), ("exact", exact), ("leaveout_exact", lo.astype(np.float64))):
        d = kk - mup[:, par]
        beta = np.add.reduceat((nc[None, :] * (key - mup[:, par] if nm == "key" else dx) * dx)[:, order], st, axis=1) / den
        c = np.take_along_axis(d, L, 1)
        bL = np.take_along_axis(beta, parL, 1)
        out[f"TSR_{nm}"] = float(c.sum() / (bL * e).sum())
        out[f"capture_{nm}"] = float(c.sum() / e.sum())
        out[f"beta_at_answers_{nm}"] = float((bL * e).sum() / e.sum())
        # law of the standardised key
        m_ = kk @ w; s_ = np.sqrt(((kk - m_[:, None]) ** 2) @ w)
        Z = (kk - m_[:, None]) / s_[:, None]
        ZL = np.take_along_axis(Z, L, 1)
        th10 = float(np.percentile(ZL, 10))
        out[f"Z_answers_mean_{nm}"] = float(ZL.mean()); out[f"Z_answers_p10_{nm}"] = th10
        out[f"rows_above_p10_{nm}"] = float(N * ((Z > th10) @ w).mean()); out[f"rows_above_p10_if_normal_{nm}"] = float(N * norm.sf(th10))
        for z0 in (2, 3, 4):
            out[f"share_rows_Z>{z0}_{nm}"] = float(((Z > z0) @ w).mean())
        out[f"excess_kurtosis_{nm}"] = float(((Z ** 4) @ w).mean() - 3)
        del Z
    out["Z_answers_mean_if_normal"] = float(np.sqrt(out["theta_key"]) * zs_ans.mean())
    # the ledger restricted to each query's P best parents (by mu_c): the share of those parents' within-parent score
    # variance that the cells' exact means explain, and that the best linear function of the key's offset explains
    A_ = np.add.reduceat((nc[None, :] * dx * dx)[:, order], st, axis=1)
    B_ = np.add.reduceat((nc[None, :] * dk * dk)[:, order], st, axis=1)
    C_ = np.add.reduceat((nc[None, :] * dk * dx)[:, order], st, axis=1)
    rank = np.argsort(-mup, axis=1)
    for Ptop in (1, 2, 5, 10, 20, 50, K1):
        ix = rank[:, :Ptop]
        a_, b_, c_, d_ = (np.take_along_axis(M_, ix, 1).sum(1) for M_ in (A_, B_, C_, den))
        out[f"within_share_exact_top{Ptop}"] = float(np.nanmean(a_ / d_))
        out[f"within_share_key_top{Ptop}"] = float(np.nanmean(c_ ** 2 / np.where(b_ * d_ > 0, b_ * d_, np.nan)))
    # the same over the parents that hold the query's answers, weighted by answers
    out["within_share_exact_answer_parents"] = float(np.nanmean(np.take_along_axis(A_ / den, parL, 1)))
    out["within_share_key_answer_parents"] = float(np.nanmean(np.take_along_axis(C_ ** 2 / np.where(B_ * den > 0, B_ * den, np.nan), parL, 1)))
    out["answers_parent_rank_median"] = float(np.median(np.take_along_axis(np.argsort(rank, 1), parL, 1)))
    return out


res = []
# ---- free nested cells (the gate's)
An = np.load(f"{GATE}/{name}/acc_nest_pc{size}_s{seed}.npz")
sub = np.load(f"{GATE}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
mun = An["mu"][ks].astype(np.float64)
res.append(diag("free nested, key = exact mean", sub, An["nc"], An["parent"].astype(np.int64), mun, mun))
log("free done")
del mun, An

# ---- composed: add, G = G_lim, raw (as compose.py)
K2 = max(2, int(round(2000 / size)))
G = max(1, round(N / (0.5 * n * n)))
rng = np.random.default_rng(9000 + 31 * size + seed)
samp = np.sort(rng.choice(N, 200_000, replace=False))
Xs = np.asarray(mm[samp]); Rs = Xs - Mp[a1[samp]]; del Xs
grp = np.zeros(K1, np.int64) if G == 1 else argmax_chunked(Cp, kmeans(Cp, G, np.random.default_rng(77 + G)))
gs = grp[a1[samp]]
W = np.zeros((G, K2, n), np.float32)
for g in range(G):
    W[g] = ekmeans(Rs[gs == g], K2, rng)
del Rs
log("codebooks fitted: G", G, "K2", K2)
assign = np.empty(N, np.int64); msum = np.zeros((K1 * K2, n), np.float64)
for s0, X in corpus_chunks(name):
    c = a1[s0:s0 + len(X)]; R = X - Mp[c]; g = grp[c]
    j = np.empty(len(X), np.int64)
    for gg in np.unique(g):
        sel = g == gg
        j[sel] = nearest(R[sel], W[gg])
    a = c * K2 + j
    assign[s0:s0 + len(X)] = a
    o = np.argsort(a, kind="stable"); ao = a[o]; st = np.concatenate([[0], np.flatnonzero(np.diff(ao)) + 1])
    msum[ao[st]] += np.add.reduceat(X[o].astype(np.float64), st, axis=0)
ncf = np.bincount(assign, minlength=K1 * K2).astype(np.float64)
keep = np.flatnonzero(ncf > 0); remap = -np.ones(K1 * K2, np.int64); remap[keep] = np.arange(len(keep))
acell = remap[assign]; nc = ncf[keep]; par = keep // K2
Mc = (msum[keep] / nc[:, None]).astype(np.float32); del msum
exact = (Q @ Mc.T).astype(np.float64)
Wq = np.einsum("qn,gkn->qgk", Q, W)
comp = (mup[:, :, None] + Wq[:, grp, :]).reshape(nq, -1)[:, keep]
log("composed assigned")
res.append(diag(f"composed add G{G} raw, key = composed", acell, nc, par, comp, exact))
res.append(diag(f"composed add G{G} raw, key = exact mean of the same cells", acell, nc, par, exact, exact))
log("composed done")

import json
json.dump(res, open(f"{OUT}/r1_{name}_{kind}_{size}.json", "w"), indent=1)
keys = [k for k in res[0] if k != "system"]
print("| quantity | " + " | ".join(r["system"] for r in res) + " |")
print("|---|" + "---|" * len(res))
for k in keys:
    print(f"| {k} | " + " | ".join(("%.4g" % r[k]) if k in r else "" for r in res) + " |")
