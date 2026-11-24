# The pair model of proposal 01 (§0, Law 1.2) simulated at a dataset's fitted rho and its K: what share of the
# clairvoyant gap and what footprint chance placement alone predicts. Rows standard normal in R^D, cells by 12 Lloyd
# passes, key q.m_hat_c; each query has ten answers rho*Q + sqrt(1 - rho^2)*Z_j, independent given Q (as p01's
# footprint.py; here twenty, for the split-half test). Same fixed-count reader and clairvoyant order as analyse.py.  [model]
#   python3 model_sim.py rho K [K ...]   -> prints one line per (D, K)
import sys
import numpy as np


def curves(key, nc, Nc):  # as analyse.py
    order = np.argsort(-key, axis=1, kind="stable")
    rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    rec = np.concatenate([[0], np.cumsum(np.take_along_axis(Nc, order, 1), 1).mean(0) / 10])
    return rows, rec


def at(rows, rec, r):  # as analyse.py
    m = int(np.argmax(rec >= r - 1e-12))
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows[m - 1] + f * (rows[m] - rows[m - 1]), m - 1 + f


rho = float(sys.argv[1]); Ks = [int(k) for k in sys.argv[2:]]
rng = np.random.default_rng(5)
for D in (32, 128):
    for K in Ks:
        Nsim = 100 * K
        X = rng.standard_normal((Nsim, D)).astype(np.float32)
        C = X[rng.choice(Nsim, K, replace=False)].copy()
        def assign(Y):
            return np.concatenate([((Y[i:i + 20000] @ C.T) - 0.5 * (C ** 2).sum(1)).argmax(1)
                                   for i in range(0, len(Y), 20000)])
        for _ in range(12):
            a = assign(X)
            M = np.zeros_like(C); np.add.at(M, a, X); cnt = np.bincount(a, minlength=K)
            C = np.where(cnt[:, None] > 0, M / np.maximum(cnt, 1)[:, None], X[rng.choice(Nsim, K)])
        a = assign(X); nc = np.bincount(a, minlength=K).astype(float)
        Q = rng.standard_normal((2000, D)).astype(np.float32)
        Ans = rho * Q[:, None, :] + np.sqrt(1 - rho ** 2) * rng.standard_normal((2000, 20, D)).astype(np.float32)
        L20 = assign(Ans.reshape(-1, D)).reshape(2000, 20)
        H = []
        for h in (0, 1):
            M = np.zeros((2000, K)); np.add.at(M, (np.repeat(np.arange(2000), 10), L20[:, h::2].ravel()), 1)
            H.append(M)
        Nc = H[0]; L = L20[:, 0::2]
        key = Q @ (C / np.linalg.norm(C, axis=1, keepdims=True)).T
        r_mu = curves(key, nc, Nc); r_cl = curves(Nc / nc * 1e3 + key * 1e-3, nc, Nc)
        r_sp = curves(H[1] / nc * 1e3 + key * 1e-3, nc, Nc)
        fp = np.mean([len(np.unique(l)) for l in L]); mx = np.mean([np.bincount(l).max() for l in L])
        cov = np.mean([(np.isin(l[1::2], l[0::2]).mean() + np.isin(l[0::2], l[1::2]).mean()) / 2 for l in L20])
        out = [f"D {D} K {K} rho {rho:.3f} footprint {fp:.2f} most-in-one {mx:.2f} split-coverage {cov:.3f}"]
        for r in (0.9, 0.95, 0.99):
            m = at(r_mu[0], r_mu[1], r); c = at(r_cl[0], r_cl[1], r); sp = at(r_sp[0], r_sp[1], r)
            out.append(f"r {r}: mu {m[0] / Nsim:.4f} ({m[1]:.1f} cl) clair {c[0] / Nsim:.4f} ({c[1]:.2f} cl)"
                       f" gap {m[0] / c[0]:.2f} split/mu {sp[0] / m[0]:.2f}")
        print(" | ".join(out), flush=True)
