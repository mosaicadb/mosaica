"""Toy check for proposal 02, direction 2: which geometry gives the measured read law rows ~ nbar^u N^v, u + v ~ 1?

Three synthetic corpora of unit vectors, nested random subsamples N0/16, N0/4, N0, spherical k-means with
nbar = N/K rows a cluster, held-out in-distribution queries, k = 10.  Clusters are read in decreasing mu_c + psi*sigma_c
with the exact sigma_c(q), the same number of clusters for every query (as in replay A of chapter 6, section 6.11);
"rows" is the mean number of rows read at which mean recall reaches the target.
numpy only.
"""
import numpy as np, time, sys

rng = np.random.default_rng(11)


def unit(X):
    return X / np.linalg.norm(X, axis=1, keepdims=True)


def gen(kind, N):
    if kind == "sphere20":            # uniform on S^19: one scale, intrinsic dimension 19
        return unit(rng.standard_normal((N, 20))).astype(np.float32)
    if kind == "signal8+private64":   # signal uniform on S^7, private isotropic noise in 64 further dimensions
        z = unit(rng.standard_normal((N, 8)))
        xi = rng.standard_normal((N, 64)) / 8.0
        return unit(np.hstack([np.sqrt(0.5) * z, np.sqrt(0.5) * xi])).astype(np.float32)
    if kind == "pieces+private":      # 64 pieces, each a 4-dimensional cap about its own centre, plus private noise
        P = 64
        cen = unit(rng.standard_normal((P, 16)))
        bases = rng.standard_normal((P, 4, 16))
        lab = rng.integers(0, P, N)
        coef = rng.standard_normal((N, 4)) * 0.35
        sig = cen[lab] + np.einsum('nk,nkd->nd', coef, bases[lab]) / 4.0
        sig = unit(sig)
        xi = rng.standard_normal((N, 64)) / 8.0
        return unit(np.hstack([np.sqrt(0.6) * sig, np.sqrt(0.4) * xi])).astype(np.float32)
    raise ValueError(kind)


def cap(c, d):
    """P(U >= c), U one coordinate of a uniform unit vector in R^d."""
    u = np.linspace(-1, 1, 200001)
    w = (1 - u * u) ** ((d - 3) / 2.0)
    cdf = np.cumsum(w)
    cdf /= cdf[-1]
    return 1.0 - np.interp(c, u, cdf)


def nsf(z):
    from math import erfc, sqrt
    return 0.5 * erfc(z / sqrt(2))


def assign(X, C, chunk=16384):
    lab = np.empty(X.shape[0], dtype=np.int64)
    for s in range(0, X.shape[0], chunk):
        lab[s:s + chunk] = (X[s:s + chunk] @ C.T).argmax(1)
    return lab


def skmeans(X, K, iters=8):
    N = X.shape[0]
    C = X[rng.choice(N, K, replace=False)].copy()
    for _ in range(iters):
        lab = assign(X, C)
        S = np.zeros_like(C)
        np.add.at(S, lab, X)
        cnt = np.bincount(lab, minlength=K)
        dead = cnt == 0
        S[dead] = X[rng.choice(N, int(dead.sum()), replace=False)]
        C = unit(S).astype(np.float32)
    lab = assign(X, C)
    return lab


def evaluate(X, Q, S, top, lab, K, psi, targets):
    """S: nq x N exact scores; top: nq x k indices of the true neighbours."""
    N = X.shape[0]
    nq, k = top.shape
    order = np.argsort(lab, kind='stable')
    cnt = np.bincount(lab, minlength=K)
    keep = cnt > 0
    starts = np.r_[0, np.cumsum(cnt)[:-1]]
    Ss = S[:, order]
    st = starts[keep]
    s1 = np.add.reduceat(Ss, st, axis=1)
    s2 = np.add.reduceat(Ss * Ss, st, axis=1)
    c = cnt[keep].astype(np.float64)
    mu = s1 / c
    var = np.maximum(s2 / c - mu * mu, 0)
    sig = np.sqrt(var)
    # profile: share of score variance the centres explain, per query
    tot_mean = S.mean(1, keepdims=True)
    tot_var = S.var(1)
    f = ((c[None, :] * (mu - tot_mean) ** 2).sum(1) / N) / tot_var
    tau = np.take_along_axis(S, top[:, -1:], axis=1)[:, 0]
    zT = (tau - tot_mean[:, 0]) / np.sqrt(tot_var)
    # map cluster ids to compact ids
    cid = -np.ones(K, dtype=np.int64)
    cid[keep] = np.arange(keep.sum())
    nb_c = cid[lab[top]]                                    # nq x k compact cluster of each neighbour
    out = {}
    for p in psi:
        key = mu + p * sig
        rk = np.argsort(-key, axis=1)
        rank_of = np.empty_like(rk)
        rank_of[np.arange(nq)[:, None], rk] = np.arange(rk.shape[1])[None, :]
        nb_rank = np.take_along_axis(rank_of, nb_c, axis=1)  # rank of each neighbour's cluster
        cum = np.cumsum(c[rk], axis=1)                       # rows read after m clusters
        Kc = rk.shape[1]
        rec = np.array([(nb_rank < m).mean() for m in range(1, Kc + 1)])
        rows = cum.mean(0)
        res = []
        for t in targets:
            j = int(np.searchsorted(rec, t))
            if j >= Kc:
                res.append((np.nan, np.nan))
                continue
            if j == 0:
                res.append((rows[0], 1.0))
                continue
            # linear interpolation in clusters
            w = (t - rec[j - 1]) / max(rec[j] - rec[j - 1], 1e-12)
            res.append((rows[j - 1] + w * (rows[j] - rows[j - 1]), j + w))
        out[p] = res
        if p == 0.0:
            # standardised centre score of a neighbour's cluster (regression to the mean)
            mu_sd = np.sqrt((c[None, :] * (mu - tot_mean) ** 2).sum(1) / N)
            nb_mu = np.take_along_axis(mu, nb_c, axis=1)
            out['nb_centre_z'] = float(((nb_mu - tot_mean) / mu_sd[:, None]).mean())
    out['f'] = float(f.mean())
    out['zT'] = float(zT.mean())
    # geometry of the two radii
    M = np.zeros((K, X.shape[1]), np.float64)
    np.add.at(M, lab, X)
    M = M[keep] / c[:, None]
    mnorm = np.linalg.norm(M, axis=1)
    out['a'] = float(1 - (c * mnorm ** 2).sum() / N)          # mean residual energy rad^2 = 1 - |m|^2, row-weighted
    nb_s = np.take_along_axis(S, top, axis=1)
    out['tau_mean'] = float(nb_s.mean())
    out['b'] = float(1 - (nb_s ** 2).mean())                   # sin^2 of the neighbour angle
    out['dscore'] = float((1.0 / tot_var).mean())
    return out


def main():
    N0 = int(sys.argv[1]) if len(sys.argv) > 1 else 256_000
    nq = 400
    k = 10
    targets = [0.9, 0.95]
    psis = [0.0, 3.0]
    nbars = [125, 500, 2000]
    for kind in ["sphere20", "signal8+private64", "pieces+private"]:
        t0 = time.time()
        Xall = gen(kind, N0 + nq)
        Q = Xall[N0:]
        Xall = Xall[:N0]
        perm = rng.permutation(N0)
        print("== %s ==" % kind)
        recs = []
        for div in [16, 4, 1]:
            N = N0 // div
            X = Xall[perm[:N]]
            S = Q @ X.T
            top = np.argsort(-S, axis=1)[:, :k]
            for nbar in nbars:
                K = N // nbar
                if K < 16:
                    continue
                lab = skmeans(X, K)
                r = evaluate(X, Q, S, top, lab, K, psis, targets)
                recs.append((N, nbar, K, r))
                a, b = r['a'], r['b']
                h = a + b - a * b
                dd = 20 if kind == "sphere20" else r['dscore']
                cR, ck = np.sqrt(1 - a), np.sqrt(1 - b)
                pr = [N * cap(ck * cR - z * np.sqrt(a * b) / np.sqrt(dd - 1), dd) for z in (1.2816, 1.6449)]
                pT = [N * nsf(r['zT'] * np.sqrt(r['f']) - z * np.sqrt(1 - r['f'])) for z in (1.2816, 1.6449)]
                print("      two radii: a=rad^2=%.3f b=1-tau^2=%.3f d=%.1f | first order u=a(1-b)/h=%.2f v=ab/h=%.2f | predicted rows, centre order: cap law @0.9 %.0f @0.95 %.0f ; model T (6.8) @0.9 %.0f @0.95 %.0f"
                      % (a, b, dd, a * (1 - b) / h, a * b / h, pr[0], pr[1], pT[0], pT[1]), flush=True)
                print("N=%7d nbar=%5d K=%5d  f=%.3f zT=%.2f nbr-centre-z=%.2f | centre order rows@0.9 %.0f (%.1f cl) @0.95 %.0f | mu+3sigma rows@0.9 %.0f (%.1f cl) @0.95 %.0f (%.1f cl)"
                      % (N, nbar, K, r['f'], r['zT'], r['nb_centre_z'], r[0.0][0][0], r[0.0][0][1], r[0.0][1][0],
                         r[3.0][0][0], r[3.0][0][1], r[3.0][1][0], r[3.0][1][1]), flush=True)
        # fits
        for p in psis:
            for ti, t in enumerate(targets):
                A = np.array([[1.0, np.log(nb), np.log(N)] for (N, nb, K, r) in recs if np.isfinite(r[p][ti][0])])
                y = np.array([np.log(r[p][ti][0]) for (N, nb, K, r) in recs if np.isfinite(r[p][ti][0])])
                coef, *_ = np.linalg.lstsq(A, y, rcond=None)
                resid = y - A @ coef
                print("  fit psi=%.0f recall %.2f: u = %.2f, v = %.2f, u+v = %.2f  (max |resid| factor %.2f)"
                      % (p, t, coef[1], coef[2], coef[1] + coef[2], np.exp(np.abs(resid).max())))
        # share at fixed K as N grows (same K appears at (N/16,125), (N/4,500), (N,2000))
        byK = {}
        for (N, nb, K, r) in recs:
            byK.setdefault(K, []).append((N, r[3.0][1][0] / N, r['f'], r['zT'], r['nb_centre_z']))
        for K, lst in sorted(byK.items()):
            if len(lst) >= 2:
                lst.sort()
                e = np.log(lst[-1][1] / lst[0][1]) / np.log(lst[-1][0] / lst[0][0])
                print("  fixed K=%d: share read at recall 0.95 (mu+3sigma) %s ; exponent of the share in N %.3f ; f %s ; zT %s ; nbr-centre-z %s"
                      % (K, " ".join("%.4f" % x[1] for x in lst), e, " ".join("%.3f" % x[2] for x in lst),
                         " ".join("%.2f" % x[3] for x in lst), " ".join("%.2f" % x[4] for x in lst)))
        print("  elapsed %.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
