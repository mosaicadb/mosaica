"""Toy check for proposal 02, direction 3: the spectral ceiling on neighbour co-location.

For the symmetrised k-NN graph A of a corpus with degrees D, and ANY partition into K non-empty cells,
    sum_c assoc(C_c, C_c) / vol(C_c)  <=  sum of the K largest eigenvalues of D^(-1/2) A D^(-1/2)      (Ky Fan).
So the mean over cells of "share of a cell's neighbour links that stay inside the cell" is at most the mean of the top K
eigenvalues.  We compare k-means with that ceiling.  numpy only (dense eigensolver, small N).
"""
import numpy as np, time
rng = np.random.default_rng(5)

def unit(X): return X / np.linalg.norm(X, axis=1, keepdims=True)

def gen(kind, N):
    if kind == "sphere20":
        return unit(rng.standard_normal((N, 20)))
    if kind == "sphere6":
        return unit(rng.standard_normal((N, 6)))
    if kind == "signal8+private64":
        z = unit(rng.standard_normal((N, 8))); xi = rng.standard_normal((N, 64)) / 8.0
        return unit(np.hstack([np.sqrt(0.5) * z, np.sqrt(0.5) * xi]))

def skmeans(X, K, iters=25):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        lab = (X @ C.T).argmax(1)
        for c in range(K):
            m = X[lab == c]
            C[c] = unit(m.sum(0, keepdims=True))[0] if len(m) else X[rng.integers(len(X))]
    return (X @ C.T).argmax(1)

def main():
    N, k = 6000, 10
    for kind in ["sphere6", "sphere20", "signal8+private64"]:
        t0 = time.time()
        X = gen(kind, N)
        S = X @ X.T
        np.fill_diagonal(S, -2)
        nb = np.argpartition(-S, k, axis=1)[:, :k]
        B = np.zeros((N, N))
        B[np.arange(N)[:, None], nb] = 1.0
        A = 0.5 * (B + B.T)
        deg = A.sum(1)
        L = A / np.sqrt(deg)[:, None] / np.sqrt(deg)[None, :]
        ev = np.linalg.eigvalsh(L)[::-1]
        print("== %s: N = %d, k = %d ==" % (kind, N, k))
        for K in [6, 24, 96, 384]:
            best = None
            for rep in range(2):
                lab = skmeans(X, K)
                cnt = np.bincount(lab, minlength=K)
                if (cnt == 0).any():
                    continue
                H = np.zeros((N, K)); H[np.arange(N), lab] = 1.0
                assoc = np.einsum('ic,ic->c', A @ H, H)
                vol = H.T @ deg
                rho = assoc / vol
                coloc_dir = (lab[nb] == lab[:, None]).mean()     # share of a row's k nearest rows in its own cell
                r = (rho.mean(), assoc.sum() / vol.sum(), coloc_dir, cnt.max() / cnt.mean())
                if best is None or r[0] > best[0]:
                    best = r
            print(" K=%4d (nbar=%5.0f): k-means mean per-cell share %.3f, link-weighted share %.3f, rows' 10 nearest in own cell %.3f, largest/mean cell %.2f | spectral ceiling (mean of top K eigenvalues) %.3f | (k/nbar)^(2/d) for d = 6, 8, 20: %.2f %.2f %.2f"
                  % (K, N / K, best[0], best[1], best[2], best[3], ev[:K].mean(), (k * K / N) ** (2 / 6), (k * K / N) ** (2 / 8), (k * K / N) ** (2 / 20)))
        print("  elapsed %.0f s" % (time.time() - t0), flush=True)

main()
