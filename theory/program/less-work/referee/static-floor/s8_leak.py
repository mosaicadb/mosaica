"""s8. The hypothesis "the partition and the router's data do not depend on the answer's row", tested by breaking it.

Theorem 1.3 is for a partition of the space fixed before the answer is drawn.  A k-means partition is fitted on the
corpus, and the answer is a row of the corpus.  Here the same partition and key are scored twice:
  held-out   the planted answer is a fresh draw, not among the fitted rows (the theorem's hypothesis holds);
  in-fit     the planted answer is one of the fitted rows (as in an index), so its cell's centre contains it.
The share of rows is counted on the realised cells.  The leak grows as the rows per cell fall and as D rises.  rho = 0.8,
key q.m_c, the same budget of rows for every query (a static rule).
"""
import numpy as np
from sf_lib import floor_share

rng = np.random.default_rng(23)


def assign(X, C):
    lab = np.empty(len(X), dtype=np.int64); cn = (C * C).sum(1)
    for s0 in range(0, len(X), 8000):
        lab[s0:s0 + 8000] = (2 * X[s0:s0 + 8000] @ C.T - cn).argmax(1)
    return lab


def kmeans(X, K, iters=10):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        lab = assign(X, C)
        S = np.zeros_like(C); np.add.at(S, lab, X); n = np.bincount(lab, minlength=K)
        C = np.where(n[:, None] > 0, S / np.maximum(n, 1)[:, None], X[rng.integers(len(X), size=K)])
    return C, assign(X, C)


rho, nq = 0.8, 4000
print("D | rows a cell | K | share at recall 0.9 / 0.95: held-out answers; in-fit answers | floor of Theorem 1.3 | in-fit over floor")
for D, N, K in ((64, 60000, 64), (64, 60000, 512), (64, 60000, 3000), (64, 40000, 8000), (256, 60000, 64), (256, 60000, 512),
                (256, 60000, 3000)):
    X = rng.standard_normal((N, D)).astype(np.float32)
    C, lab = kmeans(X, K)
    sizes = np.bincount(lab, minlength=K) / N
    res = {}
    for kind in ("held-out", "in-fit"):
        if kind == "held-out":
            Xa = rng.standard_normal((nq, D)).astype(np.float32); own = assign(Xa, C)
        else:
            idx = rng.choice(N, nq, replace=False); Xa = X[idx]; own = lab[idx]
        Q = rho * Xa + np.sqrt(1 - rho * rho) * rng.standard_normal((nq, D)).astype(np.float32)
        S = Q @ C.T
        cost = np.sort(((S >= S[np.arange(nq), own][:, None]) * sizes[None, :]).sum(1))
        res[kind] = [cost[int(np.ceil(r * nq)) - 1] for r in (0.9, 0.95)]
    fl = [floor_share(K, rho, r) for r in (0.9, 0.95)]
    print("  %3d | %6.1f | %5d | %.4f / %.4f ; %.4f / %.4f | %.4f / %.4f | %.2f / %.2f" % (
        D, N / K, K, res["held-out"][0], res["held-out"][1], res["in-fit"][0], res["in-fit"][1], fl[0], fl[1],
        res["in-fit"][0] / fl[0], res["in-fit"][1] / fl[1]))
