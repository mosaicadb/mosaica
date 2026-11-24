"""Toy check for proposal 02, direction 1 (information-bottleneck read law).

Planted Gaussian model.  Rows x ~ N(0, diag(var)) in R^n.  A query is q = planted-neighbour channel of one row x*:
in whitened coordinates q_i = alpha_i * xw_i + sqrt(1 - alpha_i^2) g_i.  The index is a K-cell k-means partition of
the rows in a chosen metric; a query probes cells in decreasing key and we record the share of rows read when the
planted row's cell is reached.  Reported: the share at which a fraction r of queries have found the planted row.

Compared with
  (a) the Gaussian information-bottleneck exponent  E*(K) = sum_i -1/2 ln(1 - alpha_i^2 (1 - e^{-2 R_i})),
      rates R_i by reverse water-filling with sum R_i = ln K;
  (b) the small-rate law K^{-alpha^2} for the isotropic case.
numpy only.
"""
import numpy as np, sys, time

rng = np.random.default_rng(7)


def kmeans(X, K, iters=10):
    N = X.shape[0]
    C = X[rng.choice(N, K, replace=False)].copy()
    for _ in range(iters):
        lab = assign(X, C)
        for j in range(0, K):
            pass
        sums = np.zeros_like(C)
        np.add.at(sums, lab, X)
        cnt = np.bincount(lab, minlength=K).astype(X.dtype)
        nz = cnt > 0
        C[nz] = sums[nz] / cnt[nz, None]
        C[~nz] = X[rng.choice(N, int((~nz).sum()), replace=False)]
    lab = assign(X, C)
    return C, lab


def assign(X, C, chunk=20000):
    cn = (C * C).sum(1)
    lab = np.empty(X.shape[0], dtype=np.int64)
    for s in range(0, X.shape[0], chunk):
        d = cn[None, :] - 2.0 * X[s:s + chunk] @ C.T
        lab[s:s + chunk] = d.argmin(1)
    return lab


def gib_exponent(alpha2, lnK):
    """Gaussian information bottleneck: max sum_i -1/2 ln(1 - a_i (1 - exp(-2 R_i))) s.t. sum R_i = lnK (nats).
    Solved numerically by bisection on the multiplier; returns (E, rates)."""
    a = np.asarray(alpha2, float)

    def rates(lam):
        # stationarity: d/dR [-1/2 ln(1 - a(1-e^{-2R}))] = a e^{-2R} / (1 - a + a e^{-2R}) = lam
        # => e^{-2R} = lam (1-a) / (a (1-lam))
        with np.errstate(divide='ignore', invalid='ignore'):
            e = lam * (1 - a) / (a * (1 - lam))
        R = np.where((e < 1) & (a > 0), -0.5 * np.log(np.maximum(e, 1e-300)), 0.0)
        return R

    lo, hi = 1e-12, 1 - 1e-12
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if rates(mid).sum() > lnK:
            lo = mid
        else:
            hi = mid
    R = rates(hi)
    E = (-0.5 * np.log(1 - a * (1 - np.exp(-2 * R)))).sum()
    return E, R, hi


def floor_share(r, I):
    """Smallest share Phi allowed by the weak converse  d_b(r || Phi) <= I  (nats), Phi <= r."""
    def db(p):
        return r * np.log(r / p) + (1 - r) * np.log((1 - r) / (1 - p))
    lo, hi = 1e-300, r
    for _ in range(300):
        mid = np.sqrt(lo * hi)
        if db(mid) > I:
            lo = mid
        else:
            hi = mid
    return hi


def nsf(z):
    from math import erfc, sqrt
    return 0.5 * erfc(z / sqrt(2))


def run(n, var, alpha, N, Ks, nq, metric_w, key_w, label, quad=False):
    """metric_w: per-coordinate weights applied to whitened rows before k-means (the partition's metric).
    key_w: per-coordinate weights of the probing key  sum_i key_w_i * qw_i * mw_i  (whitened coordinates)."""
    var = np.asarray(var, np.float32)
    alpha = np.asarray(alpha, np.float32)
    Xw = rng.standard_normal((N, n), dtype=np.float32)          # whitened rows
    idx = rng.choice(N, nq, replace=False)
    Qw = alpha[None, :] * Xw[idx] + np.sqrt(1 - alpha ** 2)[None, :] * rng.standard_normal((nq, n), dtype=np.float32)
    out = []
    for K in Ks:
        Z = Xw * metric_w[None, :].astype(np.float32)
        C, lab = kmeans(Z, K)
        # cell means in whitened coordinates
        Mw = np.zeros((K, n), np.float32)
        np.add.at(Mw, lab, Xw)
        cnt = np.bincount(lab, minlength=K)
        Mw /= np.maximum(cnt, 1)[:, None]
        keys = (Qw * key_w[None, :].astype(np.float32)) @ Mw.T          # nq x K
        if quad:   # Gaussian likelihood-ratio key for cells of equal spread: subtract sum_i a_i^2 m_i^2 / (2 (1 - a_i^2))
            keys = keys - 0.5 * ((alpha ** 2 / (1 - alpha ** 2))[None, :] * Mw ** 2).sum(1)[None, :]
        order = np.argsort(-keys, axis=1)
        sizes = cnt[order]                                             # nq x K
        cum = np.cumsum(sizes, axis=1)
        pos = (order == lab[idx][:, None]).argmax(1)
        share = cum[np.arange(nq), pos] / N                            # share read when planted cell is reached
        # explained share per coordinate (whitened): between-cell variance
        expl = (cnt[:, None] * Mw ** 2).sum(0) / N
        res = dict(K=K, med=np.median(share), q90=np.quantile(share, 0.9), mean=share.mean(), expl=expl, mlog=float(np.mean(-np.log(share))))
        out.append(res)
    return out


def main():
    t0 = time.time()
    N = 200_000
    nq = 4000
    Ks = [16, 64, 256, 1024]

    print("== A. isotropic planted model: n = 32, alpha = 0.7 (alpha^2 = 0.49), N = %d ==" % N)
    n = 32
    a = np.full(n, 0.7)
    res = run(n, np.ones(n), a, N, Ks, nq, np.ones(n), np.ones(n), "iso")
    print(" K   share@0.5  share@0.9 | tail law Phibar(a sqrt(n th)) at 0.5, 0.9 | explained th  (RD ceiling 1-K^(-2/n)) | E*(K) nats | converse floor at 0.5, 0.9 | mean ln(1/share)")
    for r in res:
        K = r['K']
        E, R, lam = gib_exponent(a ** 2, np.log(K))
        th = r['expl'].mean()
        z = 0.7 * np.sqrt(n * th)
        z9 = z - 1.2816 * np.sqrt(1 - 0.49)
        print("%5d   %.4f     %.4f    |  %.4f   %.4f                         | %.3f  (%.3f)                      | %.3f      | %.5f  %.5f           | %.3f"
              % (K, r['med'], r['q90'], nsf(z), nsf(z9), th, 1 - K ** (-2.0 / n), E, floor_share(0.5, E), floor_share(0.9, E), r['mlog']))

    print()
    print("== B. anisotropic channel: 8 coordinates with alpha = 0.9 and variance 1, 24 with alpha = 0.2 and variance 9 ==")
    n = 32
    var = np.r_[np.ones(8), 9 * np.ones(24)]
    a = np.r_[np.full(8, 0.9), np.full(24, 0.2)]
    sd = np.sqrt(var)
    # (i) plain k-means on the raw rows: metric weight = sd (raw coordinates); key = raw centre score q.m.
    #     raw q_i = sd_i * qw_i, raw m_i = sd_i * mw_i  => key weight var_i
    res_plain = run(n, var, a, N, Ks, nq, sd, var, "plain")
    # (ii) plain partition, likelihood-ratio key: weight alpha_i/(1-alpha_i^2) on whitened coordinates
    lr = a / (1 - a ** 2)
    res_plain_lr = run(n, var, a, N, Ks, nq, sd, lr, "plain+LRkey")
    # (iii) IB metric: k-means on the informative whitened coordinates only (rate to coordinates above the water level)
    w_ib = np.r_[np.ones(8), np.zeros(24)]
    res_ib = run(n, var, a, N, Ks, nq, w_ib, lr, "IB", quad=True)
    print(" K    plain k-means, centre score   plain k-means, LR key      IB-metric k-means, LR key     E*(K) nats, converse floor at 0.5 / 0.9   (shares at recall 0.5 / 0.9)")
    for r1, r2, r3 in zip(res_plain, res_plain_lr, res_ib):
        K = r1['K']
        E, R, lam = gib_exponent(a ** 2, np.log(K))
        print("%5d   %.4f / %.4f              %.4f / %.4f            %.4f / %.4f               %.3f   %.5f / %.5f   rates: %.2f nats on each informative coord, %.2f on each other"
              % (K, r1['med'], r1['q90'], r2['med'], r2['q90'], r3['med'], r3['q90'], E, floor_share(0.5, E), floor_share(0.9, E), R[0], R[-1]))
    for r1, r3 in zip(res_plain, res_ib):
        print("   K=%d explained share (informative coords, other coords): plain %.3f, %.3f ; IB %.3f, %.3f"
              % (r1['K'], r1['expl'][:8].mean(), r1['expl'][8:].mean(), r3['expl'][:8].mean(), r3['expl'][8:].mean()))
    print()
    print("== C. milder channel: alpha_i^2 falls geometrically from 0.8 to 0.02 over 32 coordinates while the variance rises from 1 to 4 ==")
    a2 = 0.8 * (0.02 / 0.8) ** (np.arange(n) / (n - 1.0))
    a = np.sqrt(a2)
    var = 4.0 ** (np.arange(n) / (n - 1.0))
    sd = np.sqrt(var)
    lr = a / (1 - a ** 2)
    res_plain = run(n, var, a, N, Ks, nq, sd, var, "plain")
    print(" K    plain k-means, centre score | k-means on whitened rows weighted by alpha_i, LR key | same, coordinates above the water level only | E*(K), converse floor at 0.5 / 0.9")
    for i, K in enumerate(Ks):
        E, R, lam = gib_exponent(a ** 2, np.log(K))
        r2 = run(n, var, a, N, [K], nq, a, lr, "alpha-weighted", quad=True)[0]
        w = (R > 0).astype(float) * a
        r3 = run(n, var, a, N, [K], nq, w, lr, "water", quad=True)[0]
        r1 = res_plain[i]
        print("%5d   %.4f / %.4f              %.4f / %.4f                                    %.4f / %.4f  (%d coords)                     %.3f  %.5f / %.5f"
              % (K, r1['med'], r1['q90'], r2['med'], r2['q90'], r3['med'], r3['q90'], int((R > 0).sum()), E, floor_share(0.5, E), floor_share(0.9, E)))
    print("elapsed %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
