"""The moment ladder and the radial law, in a model.

K clusters of n_c rows. Row score = mu_c + sigma_c * rho_i * xi_i, with rho_i a per-row scale (the radial factor,
E rho^2 = 1 within a cluster) and xi_i standard normal. cv = 0 is model M3 with a normal shape.
Every order is told the true tau_k (the k-th best score), so only the index differs.

Orders compared, by rows read to a recall (whole clusters, exact search inside, except the row-level read):
  zeta        : the 2-moment order (Cantelli's bound is monotone in it)
  cms(2p)     : the sharp moment bound on the count above tau_k from the cluster's own first 2p exact moments
                (Gauss-Radau rule of the empirical law with a node at tau_k); 2p = 2 is the zeta order,
                2p -> infinity is the clairvoyant order
  radial      : the count the radial law predicts, sum_i Phibar((tau - mu_c)/(sigma_c rho_i)), which uses each row's
                scale but not its score
  clairvoyant : by the realised count over the cluster size
  rows(radial): rows read one at a time in decreasing Phibar((tau - mu_c)/(sigma_c rho_i)) (a prefix of each cluster
                sorted by scale)
numpy only.
"""
import math
import sys
import numpy as np

rng = np.random.default_rng(20261124)


def phibar(z):
    from math import erfc
    return 0.5 * np.vectorize(erfc)(z / math.sqrt(2))


def cms_index(Z, zt, p):
    """Z: (K, n) standardised scores per cluster, zt: (K,) standardised threshold. Sharp sup of the empirical
    mass at or above zt given the first 2p moments, per cluster."""
    K, n = Z.shape
    w = 1.0 / n
    P_prev = np.zeros((K, n))
    P_cur = np.ones((K, n))
    alpha = np.zeros((K, p))
    b = np.zeros((K, p + 1))
    basis = [P_cur]
    for k in range(p):
        alpha[:, k] = w * np.sum(Z * P_cur * P_cur, axis=1)
        V = (Z - alpha[:, k:k + 1]) * P_cur - b[:, k:k + 1] * P_prev
        for Pj in basis:  # re-orthogonalise
            V -= (w * np.sum(V * Pj, axis=1))[:, None] * Pj
        b[:, k + 1] = np.sqrt(w * np.sum(V * V, axis=1))
        P_prev, P_cur = P_cur, V / b[:, k + 1][:, None]
        basis.append(P_cur)
    J = np.zeros((K, p + 1, p + 1))
    for k in range(p):
        J[:, k, k] = alpha[:, k]
    for k in range(1, p + 1):
        J[:, k - 1, k] = J[:, k, k - 1] = b[:, k]
    A = J[:, :p, :p] - zt[:, None, None] * np.eye(p)[None]
    rhs = np.zeros((K, p, 1))
    rhs[:, -1, 0] = b[:, p] ** 2
    delta = np.linalg.solve(A, rhs)[:, -1, 0]
    J[:, p, p] = zt + delta
    ev, Vec = np.linalg.eigh(J)
    wts = Vec[:, 0, :] ** 2
    tol = 1e-7 * np.maximum(1.0, np.abs(zt))[:, None]
    return np.sum(np.where(ev >= zt[:, None] - tol, wts, 0.0), axis=1)


def rows_to_recall(order, counts, sizes, k, targets):
    got = np.cumsum(counts[order])
    rows = np.cumsum(sizes[order])
    return [rows[np.searchsorted(got, t * k - 1e-9)] for t in targets]


def run(K, n, k, sb, cv, cv_sigma, Q, PS, targets, label):
    res = {}
    def add(name, vals):
        res.setdefault(name, []).append(vals)
    for _ in range(Q):
        mu = sb * rng.standard_normal(K)
        sig = np.exp(cv_sigma * rng.standard_normal(K))
        if cv > 0:
            s2 = math.log(1 + cv * cv)
            rho = np.exp(-s2 + math.sqrt(s2) * rng.standard_normal((K, n)))
            rho /= np.sqrt(np.mean(rho ** 2, axis=1, keepdims=True))
        else:
            rho = np.ones((K, n))
        S = mu[:, None] + sig[:, None] * rho * rng.standard_normal((K, n))
        tau = np.partition(S.ravel(), -k)[-k]
        counts = (S >= tau).sum(axis=1).astype(float)
        sizes = np.full(K, n, float)
        m = S.mean(axis=1)
        sd = S.std(axis=1)
        Z = (S - m[:, None]) / sd[:, None]
        zt = (tau - m) / sd
        add("zeta (2 moments)", rows_to_recall(np.argsort(zt), counts, sizes, k, targets))
        for p in PS:
            idx = cms_index(Z, zt, p)
            add(f"cms, {2*p} moments", rows_to_recall(np.argsort(-idx, kind="stable"), counts, sizes, k, targets))
        pr = phibar((tau - mu)[:, None] / (sig[:, None] * rho))
        add("radial law (row scales, no scores)", rows_to_recall(np.argsort(-pr.mean(axis=1)), counts, sizes, k, targets))
        add("clairvoyant", rows_to_recall(np.argsort(-counts / sizes, kind="stable"), counts, sizes, k, targets))
        # row-level read by the radial index
        flat = np.argsort(-pr.ravel())
        hit = np.cumsum((S.ravel() >= tau)[flat])
        add("rows by radial index (prefix of each cluster)", [np.searchsorted(hit, t * k - 1e-9) + 1 for t in targets])
        ptrue = phibar((tau - mu) / sig)
        add("zeta with the true mu, sigma", rows_to_recall(np.argsort(-ptrue), counts, sizes, k, targets))
    print(f"\n--- {label}: K={K}, n_c={n}, k={k}, between-cluster sd {sb}, radial cv {cv}, sd of ln sigma_c {cv_sigma}, {Q} queries")
    base = np.mean(res["zeta (2 moments)"], axis=0)
    print("   order".ljust(52) + "".join(f"rows@{t:.2f}".rjust(12) for t in targets) + "   zeta's rows over this order's")
    for name, v in res.items():
        mean = np.mean(v, axis=0)
        print("   " + name.ljust(49) + "".join(f"{x:12.0f}" for x in mean) + "   " + " ".join(f"{b/x:5.2f}" for b, x in zip(base, mean)))
    sys.stdout.flush()


targets = (0.8, 0.9, 0.95)
PS = (2, 3, 4, 6)
# an OOD-like setting: the centre scores spread 1.75 within-cluster spreads (0.035 against 0.020, chapter 1 section 1.8)
run(1000, 1000, 10, 1.75, 0.0, 0.2, 40, PS, targets, "normal shape (M3), OOD-like spread of centres")
run(1000, 1000, 10, 1.75, 0.15, 0.2, 40, PS, targets, "radial mixture cv 0.15, OOD-like")
run(1000, 1000, 10, 1.75, 0.30, 0.2, 40, PS, targets, "radial mixture cv 0.30, OOD-like")
# an in-distribution-like setting: centres spread 4 within-cluster spreads
run(1000, 1000, 10, 4.0, 0.0, 0.2, 40, PS, targets, "normal shape (M3), in-distribution-like spread of centres")
run(1000, 1000, 10, 4.0, 0.30, 0.2, 40, PS, targets, "radial mixture cv 0.30, in-distribution-like")
