# Shell law toy [model]. Scores: s = mu_c + sqrt(1-theta) * v * g, mu_c ~ N(0, theta), g ~ N(0,1),
# v = a row's scale, lognormal with sd s of ln v, normalised E v^2 = 1 (a scale mixture; total score variance 1).
# tau: P(s >= tau) = kappa. Units of reading: (a) whole clusters; (b) J equal-mass shells of v per cluster; (c) rows (J -> inf).
# For each, the optimal static set at recall r is the Neyman-Pearson set by density p = P(s >= tau | unit); cost = mass read.
import math, numpy as np
def Phibar(x): return 0.5 * np.vectorize(math.erfc)(x / math.sqrt(2.0))
def np_cost(mass, hit, r):
    # mass, hit: arrays over units (prior mass, joint mass of unit and target). Fractional knapsack at recall r.
    d = hit / mass
    o = np.argsort(-d)
    ch = np.cumsum(hit[o]); cm = np.cumsum(mass[o])
    target = r * hit.sum()
    i = np.searchsorted(ch, target)
    prev_h = ch[i - 1] if i > 0 else 0.0; prev_m = cm[i - 1] if i > 0 else 0.0
    return prev_m + (target - prev_h) / d[o[i]]
def run(theta, s, kappa, r, J):
    mu = np.linspace(-6, 6, 1201) * math.sqrt(theta)
    wmu = np.exp(-0.5 * (mu / math.sqrt(theta)) ** 2); wmu /= wmu.sum()
    gq = np.linspace(-6, 6, 961); wq = np.exp(-0.5 * gq ** 2); wq /= wq.sum()
    lnv = s * gq - s * s          # E v^2 = 1
    v = np.exp(lnv)
    def tailprob(tau):  # P(s >= tau | mu, v) matrix
        return Phibar((tau - mu[:, None]) / (math.sqrt(1 - theta) * v[None, :]))
    lo, hi = 0.0, 12.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if (wmu[:, None] * wq[None, :] * tailprob(mid)).sum() > kappa: lo = mid
        else: hi = mid
    tau = 0.5 * (lo + hi)
    P = tailprob(tau)
    mass = wmu[:, None] * wq[None, :]
    hit = mass * P
    c_rows = np_cost(mass.ravel(), hit.ravel(), r)
    c_clu = np_cost(mass.sum(1), hit.sum(1), r)
    # J equal-mass shells in v
    cq = np.cumsum(wq); idx = np.minimum((cq * J - 1e-12).astype(int), J - 1)
    mS = np.zeros((len(mu), J)); hS = np.zeros((len(mu), J))
    for j in range(J):
        m = idx == j
        mS[:, j] = mass[:, m].sum(1); hS[:, j] = hit[:, m].sum(1)
    c_sh = np_cost(mS.ravel(), hS.ravel(), r)
    return tau, c_clu, c_sh, c_rows
kappa = 1e-5
print("share of rows read at recall r by the optimal static set; units = clusters / 8 shells per cluster / single rows; kappa = 1e-5")
for theta in (0.45,):
    for s in (0.0, 0.05, 0.08, 0.12, 0.17, 0.21, 0.30):
        for r in (0.9, 0.95):
            tau, a, b, c = run(theta, s, kappa, r, 8)
            tau, a2, b2, c2 = run(theta, s, kappa, r, 2)
            print("theta=%.2f s=%.2f r=%.2f tau=%.2f : clusters %.4f | 2 shells %.4f (x%.2f) | 8 shells %.4f (x%.2f) | rows %.4f (x%.2f)" % (theta, s, r, tau, a, b2, a / b2, b, a / b, c, a / c))
