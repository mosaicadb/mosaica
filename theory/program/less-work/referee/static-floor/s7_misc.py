"""s7. Small checks of the remaining statements.

(a) Lemma 5.1 (proposal 01): the point x = (q + lam* m_c)/|q + lam* m_c| lies in cell c and has the stated score.
(b) Lemma 3.2 (proposal 02): sum_t Pr[T = t] |E[xi | T = t]|^2 <= 2 sigma^2 I(T; xi) <= 2 sigma^2 ln K, on cells built
    to explain as much as they can (argmax over K random directions; k-means), by Monte Carlo.
(c) Proposal 02, Conjecture 2.1: the exponents u, v and the N-exponent against finite differences of
    ln Phi = (n/2) ln(1 - cos^2 theta_K cos^2 theta_N); and the identity with the water level of Model 1.2.
(d) Model 1.2 against Chechik, Globerson, Tishby and Weiss (2005), equation (14), as read at the source:
    I(T;X) = 1/2 sum ln((beta - 1)(1 - l_i)/l_i), I(T;Y) = I(T;X) - 1/2 sum ln(beta (1 - l_i)), l_i = 1 - rho_i^2.
(e) The two weightings: reverse water-filling for mean-square error in the metric w_i = rho_i^2/(1 - rho_i^2)
    (proposal 01, Sketch 2.2) gives the rates of the Gaussian bottleneck (proposal 02, Model 1.2), at
    theta = lambda/(1 - lambda).
(f) Proposition 2.1 (proposal 01) on random finite examples: the two alternating steps never decrease L.
"""
import numpy as np
from sf_lib import J, floor_share

rng = np.random.default_rng(1)

print("(a) Lemma 5.1")
bad = 0; worst = 1.0
for trial in range(2000):
    n = rng.integers(3, 40); K = rng.integers(2, 30)
    M = rng.standard_normal((K, n)); M /= np.linalg.norm(M, axis=1, keepdims=True)
    q = rng.standard_normal(n); q /= np.linalg.norm(q)
    c = rng.integers(K)
    others = [j for j in range(K) if j != c]
    lam = max(0.0, max((q @ M[j] - q @ M[c]) / (1 - M[j] @ M[c]) for j in others))
    x = q + lam * M[c]; x /= np.linalg.norm(x)
    in_cell = all(x @ M[c] >= x @ M[j] - 1e-12 for j in others)
    val = (1 + lam * (q @ M[c])) / np.sqrt(1 + 2 * lam * (q @ M[c]) + lam * lam)
    bad += (not in_cell) or abs(val - q @ x) > 1e-10
    worst = min(worst, q @ x)
print("  2,000 random instances: failures %d; smallest q.x found %.3f" % (bad, worst))
qm, lam = 0.3, 0.5
print("  the proposal's figure: lam* = 0.5, q.m = 0.3 gives %.3f (stated: at least 0.92)" % ((1 + lam * qm) / np.sqrt(1 + 2 * lam * qm + lam * lam)))

print("(b) Lemma 3.2: explained energy over 2 sigma^2 ln K (must be <= 1)")
for D in (8, 32, 128):
    for K in (4, 64, 1024):
        xi = rng.standard_normal((200000, D))
        W = rng.standard_normal((K, D)); W /= np.linalg.norm(W, axis=1, keepdims=True)
        lab = (xi @ W.T).argmax(1)
        S = np.zeros((K, D)); np.add.at(S, lab, xi); cnt = np.bincount(lab, minlength=K)
        # unbiased-ish: subtract the sampling part D/n_t of |mean|^2
        m2 = (S ** 2).sum(1) / np.maximum(cnt, 1) ** 2 - D / np.maximum(cnt, 1)
        expl = float(np.sum(cnt / len(xi) * m2))
        ent = -np.sum((cnt[cnt > 0] / len(xi)) * np.log(cnt[cnt > 0] / len(xi)))
        print("  D=%3d K=%4d: explained %.3f, 2 I(T;xi) = 2 H(T) = %.3f, 2 ln K = %.3f, ratio to 2 H(T) %.3f" % (
            D, K, expl, 2 * ent, 2 * np.log(K), expl / (2 * ent)))

print("(c) two-radius exponents against finite differences")
def lnPhi(n, lnK, lnNk):
    cK2 = 1 - np.exp(-2 * lnK / n); cN2 = 1 - np.exp(-2 * lnNk / n)
    return 0.5 * n * np.log(1 - cK2 * cN2)
for n, K, Nk in ((20, 500, 1e5), (30, 5000, 1e6), (20, 1e6 / 2000, 1e8)):
    lnK, lnNk = np.log(K), np.log(Nk)
    sK2 = np.exp(-2 * lnK / n); sN2 = np.exp(-2 * lnNk / n); sKN2 = 1 - (1 - sK2) * (1 - sN2)
    u = sK2 * (1 - sN2) / sKN2; v = sK2 * sN2 / sKN2; eN = sN2 * (1 - sK2) / sKN2
    h = 1e-5
    u_fd = -(lnPhi(n, lnK + h, lnNk) - lnPhi(n, lnK - h, lnNk)) / (2 * h)
    eN_fd = -(lnPhi(n, lnK, lnNk + h) - lnPhi(n, lnK, lnNk - h)) / (2 * h)
    # rows = N Phi at fixed nbar: d ln rows / d ln N = 1 - eN - u
    rho2 = 1 - sN2; R = lnK / n
    lam = rho2 * np.exp(-2 * R) / (1 - rho2 + rho2 * np.exp(-2 * R))
    print("  n=%d K=%g N/k=%g: u %.4f (fd %.4f, water level %.4f)  N-exponent %.4f (fd %.4f)  v %.4f (1 - eN - u = %.4f)" % (
        n, K, Nk, u, u_fd, lam, eN, eN_fd, v, 1 - eN - u))

print("(d) Model 1.2 against Chechik et al. (14)")
rhos = np.array([0.95, 0.9, 0.7, 0.5, 0.3]); a = rhos ** 2
for lam in (0.6, 0.3, 0.1):
    act = a > lam
    Ri = np.where(act, 0.5 * np.log(np.where(act, a * (1 - lam) / (lam * (1 - a)), 1.0)), 0.0)
    IB = np.sum(-0.5 * np.log(1 - a * (1 - np.exp(-2 * Ri))))
    beta = 1 / lam; l = 1 - a
    ITX = 0.5 * np.sum(np.log((beta - 1) * (1 - l[act]) / l[act])); ITY = ITX - 0.5 * np.sum(np.log(beta * (1 - l[act])))
    print("  lambda=%.1f: rate %.4f = I(T;X) %.4f;  IB %.4f = I(T;Y) %.4f;  active %d" % (lam, Ri.sum(), ITX, IB, ITY, act.sum()))

print("(e) reverse water-filling in the metric rho^2/(1 - rho^2) against the bottleneck rates")
w = a / (1 - a)
for lam in (0.6, 0.3, 0.1):
    theta = lam / (1 - lam)
    R_mse = 0.5 * np.log(np.maximum(w / theta, 1.0))
    act = a > lam
    R_ib = np.where(act, 0.5 * np.log(np.where(act, a * (1 - lam) / (lam * (1 - a)), 1.0)), 0.0)
    print("  lambda=%.1f: max |R_mse - R_ib| = %.2e" % (lam, np.abs(R_mse - R_ib).max()))

print("(f) Proposition 2.1 on finite examples: alternating steps and L")
viol = 0
for trial in range(300):
    nx, nq, K = 12, 10, 3
    Pxq = rng.random((nx, nq)) ** 3; Pxq /= Pxq.sum()          # law of (answer, query)
    prow = rng.random(nx); prow /= prow.sum()                  # law of the rows
    pq = Pxq.sum(0); lam = rng.uniform(0.3, 3.0)
    lab = rng.integers(K, size=nx)
    def Lval(lab, R):
        rec = sum(Pxq[lab == c][:, R[c]].sum() for c in range(K))
        sh = sum(prow[lab == c].sum() * pq[R[c]].sum() for c in range(K))
        return rec - lam * sh
    R = [rng.random(nq) < 0.5 for _ in range(K)]
    prev = Lval(lab, R)
    for it in range(8):
        R = [Pxq[lab == c].sum(0) > lam * prow[lab == c].sum() * pq for c in range(K)]       # condition 1
        v1 = Lval(lab, R); viol += v1 < prev - 1e-12; prev = v1
        score = np.stack([Pxq[:, R[c]].sum(1) - lam * prow * pq[R[c]].sum() for c in range(K)])   # condition 2
        lab = score.argmax(0)
        v2 = Lval(lab, R); viol += v2 < prev - 1e-12; prev = v2
print("  300 random instances, 8 rounds each: decreases of L: %d" % viol)
