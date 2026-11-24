# Anisotropic Gaussian pair model: X ~ N(0, diag(v)), Q_i = rho_i * X_i/sqrt(v_i) + sqrt(1-rho_i^2) Z_i  (so Q_i has unit variance).
# Partitions: P0 = k-means in the ambient metric; P1 = k-means after scaling canonical direction i by sqrt(SNR_i)/sqrt(v_i),
#   SNR_i = rho_i^2/(1-rho_i^2)   (the Gaussian information-bottleneck metric).
#   P2 = k-means in the "queries' second-moment metric" of partition claim P1.7 (here Sigma_qq = I, so rows scaled by 1: same as P0 when v = 1).
# Routers: R0 = q.m_c/|m_c| (as built, isotropic); R1 = Bayes-linear: sum_i [E(x_i|q) m_ci - m_ci^2/2]/Var(x_i|q) + ln n_c.
import math, sys
import numpy as np
from pair_sim import kmeans, assign, floor_share
rng = np.random.default_rng(5)

def run(v, rho, K, N=120000, nq=6000):
    D = len(v); sd = np.sqrt(v)
    X = (rng.standard_normal((N, D)) * sd).astype(np.float32)
    Y = (rng.standard_normal((nq, D)) * sd).astype(np.float32)              # held-out answers
    Q = (rho * (Y / sd) + np.sqrt(1 - rho ** 2) * rng.standard_normal((nq, D))).astype(np.float32)
    post_mean = Q * rho * sd                # E[x | q]
    post_var = v * (1 - rho ** 2)
    out = {}
    w_ib = (rho / np.sqrt(1 - rho ** 2)) / sd
    for pname, w in (("ambient k-means", np.ones(D)), ("IB-metric k-means", w_ib)):
        C, lab = kmeans((X * w).astype(np.float32), K)
        laby = assign((Y * w).astype(np.float32), C)
        sizes = np.bincount(lab, minlength=K).astype(float)
        M = np.zeros((K, D)); np.add.at(M, lab, X); M /= np.maximum(sizes, 1)[:, None]
        Mk = M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
        S0 = Q @ Mk.T
        S1 = (post_mean / post_var) @ M.T - 0.5 * ((M * M) / post_var).sum(1)[None, :] + np.log(np.maximum(sizes, 1))[None, :]
        for rname, S in (("as-built router q.m/|m|", S0), ("Bayes-linear router", S1)):
            own = S[np.arange(nq), laby]
            c = np.sort(((S >= own[:, None]) * sizes[None, :]).sum(1) / N)
            out[(pname, rname)] = [c[int(r * nq) - 1] for r in (0.5, 0.9, 0.95)]
    return out

D = 64
specs = {
 "A: 16 dirs rho .95, 48 dirs rho .30, unit data variance": (np.ones(D), np.r_[np.full(16, .95), np.full(48, .30)]),
 "B: as A, but the 48 low-rho dirs have 4x the data variance": (np.r_[np.ones(16), np.full(48, 4.0)], np.r_[np.full(16, .95), np.full(48, .30)]),
 "C: rho_i geometric from .97 to .20, unit variance": (np.ones(D), np.geomspace(.97, .20, D)),
 "D: isotropic rho .8 (control)": (np.ones(D), np.full(D, .8)),
}
for name, (v, rho) in specs.items():
    for K in (256, 1024):
        out = run(v, rho, K)
        print("%s ; K=%d ; Borell floor at rho_max: %s" % (name, K, " / ".join("%.4f" % floor_share(K, rho.max(), r)[0] for r in (0.5, 0.9, 0.95))))
        for key, val in out.items():
            print("    %-18s + %-25s share at recall .5/.9/.95: %s" % (key[0], key[1], " / ".join("%.4f" % x for x in val)))
        sys.stdout.flush()
