# Candidate objectives for building a partition, ranked by rows read (idealised reader; counts, not times).
#   python3 cand.py <name> <pc> <seeds>     e.g. cand.py yahoo 2000 0,1,2   -> W9/<name>/cand_pc<pc>.csv
# Every candidate has K = round(N / pc) cells fitted on prep's 200,000-row sample with prep's seeding, 12 Lloyd
# passes, then every row assigned by the candidate's own rule; the reader's key is the cell's exact mean score
# mu_c = q.m_c (m_c the mean of the cell's rows) and, second, mu_c + psi sigma_c with the exact spread and the best
# psi of gate A's grid (optimistic, as in gate A).
#   base    prep's spherical k-means (reproduces part_pc<pc>_s<seed>.npz)
#   qmet    Euclidean k-means on rows mapped by Sigma_qq^(1/2) (the queries' metric; in distribution Sigma_qq = the
#           rows' second moment; LAION text: the training captions' second moment)
#   ib      Euclidean k-means on rows mapped by Sigma_{Q|X}^(-1/2) Sigma_QX Sigma_X^(-1) (the Gaussian bottleneck's
#           map, referee-static-floor section 7), moments from (query, answer) pairs, ridge 1 % of the mean eigenvalue
#   aniso   Lloyd for the score-aware loss eta (1 - x.c)^2 + |c|^2 - (x.c)^2 (Guo et al. 2020, T = 0.2)
#   smooth  spherical k-means on rows replaced by the normalised sum of the row and its 10 nearest rows (an
#           approximate neighbour graph, see knn_graph); the row is assigned by its smoothed vector
#   route   base's cells, the key q.v_c + b_c with (v_c, b_c) fitted by softmax regression on build pairs
#           (the Gibbs router of proposal 09, section 4; the fit of Vecchiato et al. 2024 on k answers)
# Build-time functionals of proposal 09 on gate A's 5,000 corpus rows used as queries (exact neighbours).
import csv, os, sys, json
import numpy as np
import scipy.sparse as sp
from scipy.optimize import minimize
from p09lib import *

name, pc = sys.argv[1], int(sys.argv[2])
seeds = [int(x) for x in sys.argv[3].split(",")]
CANDS = (os.environ.get("P09_CANDS") or "base,qmet,ib,aniso,smooth,route").split(",")
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6]
os.makedirs(f"{W9}/{name}", exist_ok=True)
meta = json.load(open(f"{PREP}/{name}/meta.json")); kinds = list(meta["kinds"])
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N, n = mm.shape


def gather(ids):
    u, inv = np.unique(ids, return_inverse=True)
    return np.asarray(mm[u])[inv]


def knn_graph():
    """Approximate 10 nearest rows of every row: each row searches the three clusters of prep's 2,000-row partition
    (seed 0) whose centres it scores highest. Self excluded."""
    f = f"{W9}/{name}/knn10.npz"
    if os.path.exists(f):
        return np.load(f)["nbr"]
    P = np.load(f"{PREP}/{name}/part_pc2000_s0.npz"); C = P["C"]; a = P["assign"]; K = len(C)
    top = np.empty((N, 3), np.int32)
    for s, X in corpus_chunks(name):
        S = X @ C.T
        top[s:s + len(X)] = np.argpartition(-S, 3, axis=1)[:, :3]
    bs = np.full((N, 10), -np.inf, np.float32); bi = np.zeros((N, 10), np.int32)
    order = np.argsort(a, kind="stable"); bounds = np.searchsorted(a[order], np.arange(K + 1))
    for c in range(K):
        cand = np.sort(order[bounds[c]:bounds[c + 1]]); Xc = np.asarray(mm[cand])
        qs = np.flatnonzero((top == c).any(1))
        for q0 in range(0, len(qs), 4000):
            qi = qs[q0:q0 + 4000]; S = np.asarray(mm[qi]) @ Xc.T
            S[qi[:, None] == cand[None, :]] = -np.inf
            kk = min(10, S.shape[1] - 1)
            p = np.argpartition(-S, kk, axis=1)[:, :kk]
            allS = np.concatenate([bs[qi], np.take_along_axis(S, p, 1)], 1)
            allI = np.concatenate([bi[qi], cand[p].astype(np.int32)], 1)
            o = np.argsort(-allS, 1)[:, :10]
            bs[qi] = np.take_along_axis(allS, o, 1); bi[qi] = np.take_along_axis(allI, o, 1)
        if c % 50 == 0:
            log("knn graph: cluster", c, "of", K)
    np.savez(f, nbr=bi, sc=bs)
    return bi


nbr = knn_graph()
sn = np.load(f"{GA}/{name}/sample_nn.npz")
log("graph ready; agreement with exact neighbours on gate A's 5,000 rows:",
    round(float(np.mean([len(set(nbr[r]) & set(sn['nn'][j])) / 10 for j, r in enumerate(sn['rows'][:1000])])), 3))


LAMS = [float(x) for x in (os.environ.get("P09_LAMBDAS") or "1").split(",")]   # weight of the neighbours' sum


def nbsum(idx):
    X = np.asarray(mm[idx]).astype(np.float32) if not isinstance(idx, slice) else np.asarray(mm[idx])
    return X, gather(nbr[idx].ravel()).reshape(len(X), 10, n).sum(1)


def smooth(idx, lam=1.0, pre=None):
    X, G = pre if pre is not None else nbsum(idx)
    Y = X + lam * G
    return Y / np.linalg.norm(Y, axis=1, keepdims=True)


# ---------------------------------------------------------------- second moments and maps
pmf = f"{W9}/{name}/parent_means_s0.npz"
if not os.path.exists(pmf):
    r = cell_means(name, {"parent": np.load(f"{PREP}/{name}/part_pc2000_s0.npz")["assign"]})
    np.savez(pmf, M=r["parent"][0], nc=r["parent"][1], xbar=r["xbar"], T=r["T"])
PM = np.load(pmf); T = PM["T"]; xbar = PM["xbar"]; Tc = T - np.outer(xbar, xbar)


def msqrt(A, inv=False, ridge=0.0):
    ev, U = np.linalg.eigh((A + A.T) / 2)
    ev = np.maximum(ev, 0) + ridge
    return (U * (ev ** (-0.5 if inv else 0.5))) @ U.T


maps = {}
rngp = np.random.default_rng(99)
ps = np.sort(rngp.choice(N, 100_000, replace=False))
Xp = np.asarray(mm[ps]).astype(np.float64) - xbar
Xn = gather(nbr[ps].ravel()).reshape(len(ps), 10, n).mean(1).astype(np.float64) - xbar     # mean of the 10 neighbours
Cqx = (Xp.T @ Xn) / len(ps); Cqx = (Cqx + Cqx.T) / 2                                       # E (q - xbar)(x - xbar)'
del Xp, Xn


def ib_map(Sq, Sqx, Sx):
    """rows x -> Sigma_{Q|X}^(-1/2) Sigma_QX Sigma_X^(-1) x, ridge 1 % of the mean eigenvalue on both inverses"""
    Sxi = np.linalg.inv(Sx + 0.01 * np.trace(Sx) / n * np.eye(n))
    Sres = Sq - Sqx @ Sxi @ Sqx.T
    return msqrt(Sres, inv=True, ridge=0.01 * np.trace(Sres) / n) @ Sqx @ Sxi


for kind in kinds:
    if name == "laion" and kind == "text":
        Qt = np.load(f"{PREP}/{name}/qtrain_text.npy").astype(np.float64); tt = np.load(f"{PREP}/{name}/truth_qtrain_text.npz")["ids"][:, :10]
        qb = Qt.mean(0); Sq = (Qt.T @ Qt) / len(Qt) - np.outer(qb, qb)
        Xa = gather(tt.ravel()).reshape(len(Qt), 10, n).mean(1).astype(np.float64) - xbar
        Sqx = ((Qt - qb).T @ Xa) / len(Qt)
        maps[kind] = dict(qmet=msqrt((Qt.T @ Qt) / len(Qt)), ib=ib_map(Sq, Sqx, Tc))
        del Qt, Xa
    else:
        maps[kind] = dict(qmet=msqrt(T), ib=ib_map(Tc, Cqx, Tc))

# ---------------------------------------------------------------- query sets
tests = {}
for kind in kinds:
    t = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    tests[kind] = (np.load(f"{PREP}/{name}/q_{kind}.npy"), t["ids"][:, :10], t["scores"][:, :10])
Qtest = np.concatenate([tests[k][0] for k in kinds]).astype(np.float32); toff = np.cumsum([0] + [len(tests[k][0]) for k in kinds])
Qb = corpus_rows(name, sn["rows"])
ETA = (n - 1) * 0.2 ** 2 / (1 - 0.2 ** 2)


def aniso_assign(X, C):
    P = X @ C.T
    return (ETA * (1 - P) ** 2 + (C * C).sum(1)[None, :] - P ** 2).argmin(1)


def aniso_fit(S, C, iters=12):
    C = C.copy()
    for _ in range(iters):
        a = np.concatenate([aniso_assign(S[i:i + 20000], C) for i in range(0, len(S), 20000)])
        o = np.argsort(a, kind="stable"); b = np.searchsorted(a[o], np.arange(len(C) + 1))
        for c in range(len(C)):
            Xc = S[o[b[c]:b[c + 1]]].astype(np.float64)
            if len(Xc) == 0:
                continue
            C[c] = ETA * np.linalg.solve(len(Xc) * np.eye(n) + (ETA - 1) * (Xc.T @ Xc), Xc.sum(0))
    return C


def fit_route(M, nc, assign, rng, beta=40.0, nqt=30000, iters=40, ridge=1e-3, pairs=None):
    """softmax regression of routing vectors on build pairs (rows as queries, their graph neighbours as answers;
    or the (queries, answer ids) given in `pairs`)"""
    if pairs is None:
        qi = np.sort(rng.choice(N, nqt, replace=False)); Q = np.asarray(mm[qi]).astype(np.float64)
        lab = assign[nbr[qi]]                                              # nqt x 10
    else:
        Q = pairs[0].astype(np.float64); lab = assign[pairs[1]]; nqt = len(Q)
    K = len(nc); leta = np.log(nc / nc.sum())
    Cnt = sp.csr_matrix((np.full(lab.size, 0.1), (np.repeat(np.arange(nqt), 10), lab.ravel())), shape=(nqt, K))
    M0 = M.astype(np.float64)

    def f(p):
        V = p[:K * n].reshape(K, n); b = p[K * n:]
        Z = beta * (Q @ V.T) + b + leta
        Z -= Z.max(1, keepdims=True); P = np.exp(Z); P /= P.sum(1, keepdims=True)
        L = -(Cnt.multiply(np.log(np.maximum(P, 1e-300)))).sum() / nqt + ridge * beta ** 2 * ((V - M0) ** 2).sum()
        D = (P - Cnt.toarray()) / nqt
        gV = beta * (D.T @ Q) + 2 * ridge * beta ** 2 * (V - M0); gb = D.sum(0)
        return L, np.concatenate([gV.ravel(), gb])

    p0 = np.concatenate([M0.ravel(), np.zeros(K)])
    r = minimize(f, p0, jac=True, method="L-BFGS-B", options=dict(maxiter=iters))
    V = r.x[:K * n].reshape(K, n); b = r.x[K * n:]
    return V.astype(np.float32), (b + leta) / beta, f(p0)[0], r.fun


out = []
for seed in seeds:
    rng = np.random.default_rng(1000 * pc + seed)
    K = max(1, round(N / pc))
    si = rng.choice(N, min(N, 200_000), replace=False)                  # prep draws the sample unsorted
    sub = corpus_rows(name, si)
    C0 = skmeans_prep = None
    Cb = sub[rng.choice(len(sub), K, replace=False)].copy()             # prep's kmeans, verbatim
    for _ in range(12):
        a = np.concatenate([(sub[i:i + 50_000] @ Cb.T).argmax(1) for i in range(0, len(sub), 50_000)])
        Mm = np.zeros_like(Cb); np.add.at(Mm, a, sub)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        Mm[empty] = sub[rng.choice(len(sub), int(empty.sum()))]
        Cb = Mm / np.linalg.norm(Mm, axis=1, keepdims=True)
    rules = {}
    if "base" in CANDS or "route" in CANDS:
        rules["base"] = ("ip", None, Cb)
    r2 = np.random.default_rng(31 * pc + seed)
    for kind in kinds:
        for mname in ("qmet", "ib"):
            if mname in CANDS:
                A = maps[kind][mname].astype(np.float32)
                tag = mname if len(kinds) == 1 else f"{mname}_{kind}"
                if name == "laion" and kind == "image" and mname == "ib":
                    tag = "ib_image"
                rules[tag] = ("euc", A, ekmeans(sub @ A.T, K, r2))
    if "aniso" in CANDS:
        rules["aniso"] = ("aniso", None, aniso_fit(sub, Cb))
    if "smooth" in CANDS:
        pres = [nbsum(np.sort(si[i:i + 20000])) for i in range(0, len(si), 20000)]
        for lam in LAMS:
            ss = np.concatenate([smooth(None, lam, p) for p in pres])
            rules["smooth" if lam == 1 else f"smooth{lam:g}"] = ("smooth", lam, skmeans(ss, K, r2)); del ss
        del pres
    log("seed", seed, "fitted", list(rules))
    asg = {t: np.empty(N, np.int32) for t in rules}
    acc = {t: [np.zeros((K, n)), np.zeros((K, len(Qtest)), np.float32), np.zeros((K, len(Qtest)), np.float32)] for t in rules}
    for s, X in corpus_chunks(name):
        m = len(X); ar = np.arange(m); S = X @ Qtest.T; S2 = S * S
        pre = nbsum(slice(s, s + m)) if any(v[0] == "smooth" for v in rules.values()) else None
        for t, (kindr, A, C) in rules.items():
            if kindr == "ip":
                a = (X @ C.T).argmax(1)
            elif kindr == "euc":
                a = nearest(X @ A.T, C)
            elif kindr == "aniso":
                a = aniso_assign(X, C)
            else:
                a = (smooth(None, A, pre) @ C.T).argmax(1)
            asg[t][s:s + m] = a
            Asp = sp.csr_matrix((np.ones(m, np.float32), (a, ar)), shape=(K, m))
            acc[t][0] += Asp @ X; acc[t][1] += Asp @ S; acc[t][2] += Asp @ S2
    if "base" in rules and pc in (1000, 2000, 4000, 8000):
        ref = np.load(f"{PREP}/{name}/part_pc{pc}_s{seed}.npz")["assign"]
        log("base reproduces prep's partition:", float((np.bincount(asg["base"], minlength=K)[np.bincount(asg["base"], minlength=K) > 0].sum() == N)),
            "rows in cells of the same size as prep's:", float(np.mean(np.bincount(asg["base"], minlength=K)[asg["base"]] == np.bincount(ref)[ref])))
    todo = [t for t in rules if t in CANDS or t.split("_")[0] in CANDS or t.startswith("smooth")]
    if "route" in CANDS:
        todo.append("route")
    for t in todo:
        tb = "base" if t == "route" else t
        a = asg[tb]; ncf = np.bincount(a, minlength=K).astype(np.float64); keep = ncf > 0
        remap = -np.ones(K, np.int64); remap[keep] = np.arange(keep.sum()); a2 = remap[a]; nc = ncf[keep]
        M = (acc[tb][0][keep] / nc[:, None]).astype(np.float32)
        mu = (acc[tb][1][keep] / nc[:, None]).T.astype(np.float64)
        sig = np.sqrt(np.maximum((acc[tb][2][keep] / nc[:, None]).T - mu ** 2, 0))
        eta = nc / N
        row = dict(dataset=name, pc=pc, seed=seed, cand=t, K=len(nc), iso=eta @ (M.astype(np.float64) ** 2).sum(1),
                   size_cv=nc.std() / nc.mean(), nn_own=float((a[nbr[::7]] == a[::7, None]).mean()))
        V = bV = None
        if t == "route":
            V, bV, l0, l1 = fit_route(M, nc, a2, np.random.default_rng(5 + seed))
            row["route_loss0"] = l0; row["route_loss1"] = l1
            if name == "laion":            # the same cells, the router fitted on 15,000 training captions (OOD pairs)
                tq = np.load(f"{PREP}/{name}/qtrain_text.npy")[5000:20000]
                tid = np.load(f"{PREP}/{name}/truth_qtrain_text.npz")["ids"][5000:20000, :10]
                Vt, bt, l0t, l1t = fit_route(M, nc, a2, None, pairs=(tq, tid))
                row["routetext_loss0"] = l0t; row["routetext_loss1"] = l1t
                Q, ids, sc = tests["text"]
                evt = evaluate(None, nc, a2, None, ids, sc, Ypre=(Q @ Vt.T).astype(np.float64) + bt[None, :], betas=BETAS[:1])
                for r in (0.9, 0.95, 0.99):
                    row[f"text_rows{int(r * 100)}_routetext"] = rows_at(evt, r)
                del tq, tid
        for k, kind in enumerate(kinds):
            Q, ids, sc = tests[kind]; sl = slice(toff[k], toff[k + 1])
            if t == "route":
                Y = (Q @ V.T).astype(np.float64) + bV[None, :]
                ev = evaluate(None, nc, a2, None, ids, sc, Ypre=Y, betas=BETAS[:1])
                row[f"{kind}_rows90_mu"] = rows_at(ev, 0.9); row[f"{kind}_rows95_mu"] = rows_at(ev, 0.95)
                row[f"{kind}_rows99_mu"] = rows_at(ev, 0.99)
                continue
            row[f"{kind}_theta"] = float(theta(M, nc, Q, T, xbar)[0].mean())
            best = {}
            for psi in PSIS:
                ev = evaluate(None, nc, a2, None, ids, sc, Ypre=mu[sl] + psi * sig[sl], betas=BETAS[:1])
                for r in (0.9, 0.95, 0.99):
                    v = rows_at(ev, r)
                    if psi == 0:
                        row[f"{kind}_rows{int(r * 100)}_mu"] = v
                    best[r] = min(best.get(r, np.inf), v)
            for r in (0.9, 0.95, 0.99):
                row[f"{kind}_rows{int(r * 100)}_mupsi"] = best[r]
        if t == "route":
            ev = evaluate(V, nc, a2, Qb, sn["nn"], sn["sc"], bias=bV)
        else:
            ev = evaluate(M, nc, a2, Qb, sn["nn"], sn["sc"], self_rows=sn["rows"])
        R, _ = rate(ev)
        row.update(build_NM90=N * np.quantile(ev["U"], 0.9), build_NM95=N * np.quantile(ev["U"], 0.95),
                   build_Xi90=np.quantile(R, 0.1), build_Xi95=np.quantile(R, 0.05), build_ElnU=np.log(ev["U"]).mean(),
                   build_rows90=rows_at(ev, 0.9), build_rows95=rows_at(ev, 0.95))
        out.append(row)
        log(seed, t, {k: (round(v, 4) if isinstance(v, float) and v < 10 else (round(v) if isinstance(v, float) else v))
                      for k, v in row.items() if k not in ("dataset", "pc", "seed", "cand")})
    cols = []
    for r_ in out:
        cols += [c for c in r_ if c not in cols]
    with open(f"{W9}/{name}/cand_pc{pc}{os.environ.get('P09_TAG', '')}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(out)
