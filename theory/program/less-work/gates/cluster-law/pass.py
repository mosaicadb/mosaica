# One pass over a partition, cluster by cluster, scoring every row of a cluster against every query (test and
# training sets together). For each (query, cluster) pair it standardises the rows' scores five ways and keeps
# histograms, tail counts, per-pair statistics, the cluster's 10 best scores, key-shell statistics, and the
# law-driven row gaps; for every true top-10 neighbour it keeps its standardised score and gap.
# IDEALISED: exact scores, exact mu_c, sigma_c(q) and per-variant per-pair mean and spread. Not the library's reader.
#
# Variants of the per-row standardisation z = ((s - loc_i)/nu_i - M)/SD, with M, SD the pair's mean and sd of
# (s - loc)/nu over the cluster's rows:
#   gauss    loc = mu_c,                     nu = 1                      (the cluster's own normal standardisation)
#   key      loc = (q.mhat) a_i,             nu = sqrt(1 - a_i^2)        (proposal 06's radial model; from the key)
#   res      loc = mu_c,                     nu = |x_i - m_c|            (residual norm; nearly a function of the key)
#   qmetric  loc = mu_c,                     nu = sqrt(r' Sigma_Q r)     (proposal 01's upsilon; a stored scalar a row)
#   p16      loc = mu_c + q.P16 r_i,         nu = |(I - P16) r_i|        (upper reference: 16 coordinates of the row)
# with a_i = x_i . mhat_c the key, r_i = x_i - m_c, P16 the cluster's top-16 principal directions and Sigma_Q the
# training queries' second moment of the query kind.
#   python3 pass.py <name> <pc> <seed>   ->  WORK/<name>/pass_pc<pc>_s<seed>.npz
import sys
import numpy as np
from common import (PREP, GA, WORK, K_ANS, STRATA_EDGES, ZLO, ZW, ZNB, GGRID, GLO, GW, GNB, log, meta, part_path,
                    query_sets, gauss_tau, ranks_of)

name, pc, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
W = f"{WORK}/{name}"
qs = query_sets(name)
names = list(qs)
kinds = list(meta(name)["kinds"])
Qall = np.concatenate([qs[k][0] for k in names]).astype(np.float32)
nQ, n = Qall.shape
nsets = len(names)
sid = np.concatenate([np.full(len(qs[k][0]), i) for i, k in enumerate(names)])
kid = np.concatenate([np.full(len(qs[k][0]), kinds.index(qs[k][2])) for k in names])
selfid = np.concatenate([qs[k][4] if qs[k][4] is not None else np.full(len(qs[k][0]), -1) for k in names])

P = np.load(part_path(name, pc, seed))
C = P["C"].astype(np.float32); assign = P["assign"].astype(np.int64)
K = len(C); N = len(assign)
A = np.load(f"{GA}/{name}/acc_pc{pc}_s{seed}.npz")
mu0, sig0, nc = A["mu"].astype(np.float64), A["sig"].astype(np.float64), A["nc"]
assert mu0.shape == (nQ, K)
rk, _ = ranks_of(mu0 + 3 * sig0)
st = np.digitize(rk, STRATA_EDGES).astype(np.int32)           # 0..5
cs = (sid[:, None] * 6 + st).astype(np.int64)
tau1 = gauss_tau(mu0, sig0, nc, 1).astype(np.float32)
# Sigma_Q per kind from that kind's training queries
SQ = {}
for k in names:
    if qs[k][3] == "train":
        Qt = qs[k][0].astype(np.float64)
        SQ[qs[k][2]] = (Qt.T @ Qt / len(Qt)).astype(np.float32)
SQs = np.stack([SQ[k] for k in kinds])

# true top-10 neighbours of every query, grouped by cluster
nb_q, nb_j, nb_row = [], [], []
o = 0
for k in names:
    T = qs[k][1][:, :K_ANS].astype(np.int64)
    nb_q.append(np.repeat(np.arange(o, o + len(T)), K_ANS)); nb_j.append(np.tile(np.arange(K_ANS), len(T)))
    nb_row.append(T.ravel()); o += len(T)
nb_q = np.concatenate(nb_q); nb_j = np.concatenate(nb_j); nb_row = np.concatenate(nb_row)
nb_c = assign[nb_row]
nb_ord = np.argsort(nb_c, kind="stable")
nb_start = np.searchsorted(nb_c[nb_ord], np.arange(K + 1))
NNB = len(nb_q)

log("setup done", nQ, K, NNB)
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
perm = np.argsort(assign, kind="stable")
cstart = np.searchsorted(assign[perm], np.arange(K + 1))
VN = 5
TH = [2, 3, 4, 5, 6]
hist = np.zeros((VN, nsets * 6 * ZNB), np.int64)
pair_exc = np.zeros((VN, len(TH), nQ, K), np.uint16)
MU = np.zeros((nQ, K), np.float32); SDc = np.zeros((nQ, K), np.float32)
Mv = np.zeros((VN, nQ, K), np.float32); SDv = np.zeros((VN, nQ, K), np.float32)
top10 = np.full((nQ, K, 10), -np.inf, np.float32)
shell_mu = np.zeros((nQ, K, 8), np.float32); shell_sd = np.zeros((nQ, K, 8), np.float32)
gcount = np.zeros((3, nQ, K, len(GGRID)), np.uint16)
ghist = np.zeros((3, nQ * GNB), np.int64)
gmin = np.zeros((3, nQ, K), np.float32)
sdratio = np.zeros((nQ, K), np.float32)
nb_z = np.full((VN, NNB), np.nan, np.float32); nb_g = np.full((3, NNB), np.nan, np.float32)
# static, per row (quantile of its scale within its cluster, ascending: high = outer = large scale) and per cluster
SCALES = ["key", "res", "p16"] + [f"qmetric_{k}" for k in kinds]
qscale = {s: np.zeros(N, np.float32) for s in SCALES}
key_a = np.zeros(N, np.float32)
q16 = {s: np.zeros((K, 16), np.float32) for s in SCALES}          # 16 quantile-bin means of nu / rms(nu)
keybin = np.zeros((K, 16, 2), np.float32)                          # (a_j, nu_j) means over 16 equal-count key bins
shell_rms = {s: np.zeros((K, 8), np.float32) for s in SCALES}     # rms scale per 8 equal-count shells / cluster rms
logsd = {s: np.zeros(K, np.float32) for s in SCALES}
mnorm = np.zeros(K, np.float32)
ar_q = np.arange(nQ)


def quantile_of(v):
    r = np.empty(len(v), np.int64); r[np.argsort(v, kind="stable")] = np.arange(len(v))
    return (r + 0.5) / len(v)


def bin_means(v, order, nb):
    parts = np.array_split(order, nb)
    return np.array([v[p].mean() if len(p) else np.nan for p in parts])


for c in range(K):
    idx = perm[cstart[c]:cstart[c + 1]]
    nc_ = len(idx)
    Xc = np.asarray(X[idx], dtype=np.float32)
    S = Qall @ Xc.T                                                    # nQ x n_c
    sl = np.nonzero(np.isin(selfid, idx))[0]                           # pseudo-queries that are rows of this cluster
    if len(sl):
        li = np.searchsorted(idx, selfid[sl])
        S[sl, li] = (S[sl].sum(1) - S[sl, li]) / max(nc_ - 1, 1)       # a corpus-row query does not count itself
    mu = S.mean(1); sd = S.std(1) + 1e-12
    MU[:, c] = mu; SDc[:, c] = sd
    # ---- static per cluster
    m = Xc.mean(0); mnorm[c] = np.linalg.norm(m)
    a = Xc @ C[c]; key_a[idx] = a
    nu_key = np.sqrt(np.maximum(1 - a.astype(np.float64) ** 2, 1e-8)).astype(np.float32)
    R = Xc - m
    nu_res = np.sqrt((R * R).sum(1)) + 1e-8
    if nc_ > 17:
        ev, V = np.linalg.eigh((R.T @ R).astype(np.float64))
        V = V[:, -16:].astype(np.float32)
    else:
        V = np.zeros((n, 16), np.float32)
    coef = R @ V
    nu16 = np.sqrt(np.maximum((nu_res ** 2) - (coef * coef).sum(1), 1e-10))
    ups = np.stack([np.sqrt(np.maximum(((R @ SQs[k]) * R).sum(1), 1e-12)) for k in range(len(kinds))])
    scl = {"key": nu_key, "res": nu_res, "p16": nu16}
    for k, kd in enumerate(kinds):
        scl[f"qmetric_{kd}"] = ups[k]
    for s_, v in scl.items():
        qscale[s_][idx] = quantile_of(v)
        rms = np.sqrt((v.astype(np.float64) ** 2).mean())
        o_ = np.argsort(v, kind="stable")
        q16[s_][c] = bin_means(v / rms, o_, 16)
        shell_rms[s_][c] = [np.sqrt((v[p].astype(np.float64) ** 2).mean()) / rms if len(p) else 0
                            for p in np.array_split(o_, 8)]
        logsd[s_][c] = np.log(v).std()
    ko = np.argsort(a, kind="stable")
    keybin[c, :, 0] = bin_means(a, ko, 16); keybin[c, :, 1] = bin_means(nu_key, ko, 16)
    # ---- top 10 and key-shell statistics (8 equal-count shells by key, ascending: shell 0 = outermost)
    if nc_ >= 10:
        t = np.partition(S, nc_ - 10, axis=1)[:, -10:]
    else:
        t = np.concatenate([S, np.full((nQ, 10 - nc_), -np.inf, np.float32)], 1)
    top10[:, c] = -np.sort(-t, axis=1)
    for j, p in enumerate(np.array_split(ko, 8)):
        if len(p):
            shell_mu[:, c, j] = S[:, p].mean(1); shell_sd[:, c, j] = S[:, p].std(1)
    # 03's statistic 2: sd of s - (q.mhat) a over the outer key quartile over that of the inner quartile
    E = S - (Qall @ C[c])[:, None] * a[None, :]
    qk = qscale["key"][idx]
    if nc_ >= 8:
        sdratio[:, c] = E[:, qk >= 0.75].std(1) / (E[:, qk <= 0.25].std(1) + 1e-12)
    # ---- the five standardisations
    qC = Qall @ C[c]
    nbs = nb_ord[nb_start[c]:nb_start[c + 1]]
    nb_li = np.searchsorted(idx, nb_row[nbs]); nb_qq = nb_q[nbs]
    locs = {"gauss": (mu[:, None], None), "key": (qC[:, None] * a[None, :], nu_key),
            "res": (mu[:, None], nu_res), "qmetric": (mu[:, None], ups[kid]),
            "p16": (mu[:, None] + (Qall @ V) @ coef.T, nu16)}
    csc = cs[:, c]
    for vi, (vn, (loc, nu)) in enumerate(locs.items()):
        if nu is None:
            Y = S - loc
        else:
            Y = (S - loc) / nu
        Mq = Y.mean(1); SDq = Y.std(1) + 1e-12
        Mv[vi, :, c] = Mq; SDv[vi, :, c] = SDq
        Z = (Y - Mq[:, None]) / SDq[:, None]
        b = np.clip(((Z - ZLO) / ZW).astype(np.int64), 0, ZNB - 1)
        hist[vi] += np.bincount((csc[:, None] * ZNB + b).ravel(), minlength=nsets * 6 * ZNB)
        for ti, t_ in enumerate(TH):
            pair_exc[vi, ti, :, c] = (Z >= t_).sum(1)
        nb_z[vi, nbs] = Z[nb_qq, nb_li]
        if vn in ("key", "qmetric", "p16"):
            gi = ["key", "qmetric", "p16"].index(vn)
            G = ((tau1[:, None] - loc) / (nu if nu is not None else 1) - Mq[:, None]) / SDq[:, None]
            for k_, g_ in enumerate(GGRID):
                gcount[gi, :, c, k_] = (G <= g_).sum(1)
            gb = np.clip(((G - GLO) / GW).astype(np.int64), 0, GNB - 1)
            ghist[gi] += np.bincount((ar_q[:, None] * GNB + gb).ravel(), minlength=nQ * GNB)
            gmin[gi, :, c] = G.min(1)
            nb_g[gi, nbs] = G[nb_qq, nb_li]
            del G, gb
        del Y, Z, b
    if c % 50 == 0 or c < 3:
        dm = np.abs(mu - mu0[:, c]).max(); ds = np.abs(sd - sig0[:, c]).max()
        log(name, pc, seed, "cluster", c, "/", K, "n_c", nc_, "check |mu - gateA| %.2e |sd - gateA| %.2e" % (dm, ds))

np.savez_compressed(f"{W}/pass_pc{pc}_s{seed}.npz", names=np.array(names), kinds=np.array(kinds), sid=sid, kid=kid, nc=nc,
         hist=hist.reshape(VN, nsets, 6, ZNB), pair_exc=pair_exc, MU=MU, SD=SDc, Mv=Mv, SDv=SDv, top10=top10,
         shell_mu=shell_mu, shell_sd=shell_sd, gcount=gcount, ghist=ghist.reshape(3, nQ, GNB), gmin=gmin,
         sdratio=sdratio, nb_q=nb_q, nb_j=nb_j, nb_row=nb_row, nb_z=nb_z, nb_g=nb_g, tau1=tau1, rank=rk.astype(np.int32),
         key_a=key_a, mnorm=mnorm, keybin=keybin,
         **{f"qscale_{s}": v for s, v in qscale.items()}, **{f"q16_{s}": v for s, v in q16.items()},
         **{f"shellrms_{s}": v for s, v in shell_rms.items()}, **{f"logsd_{s}": v for s, v in logsd.items()})
log("done", name, pc, seed)
