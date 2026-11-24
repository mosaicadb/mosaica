# Gaussian rate-distortion illustration [model]: rows x ~ N(0, diag(t)); queries have second moment diag(s) in the same basis.
# A K-cell partition at rate R = ln K nats, idealised as reverse water-filling.
#  ambient k-means: distortion d_i = min(theta, t_i), sum_i 0.5 ln(t_i/d_i) = R
#  query-metric k-means (P1.7 / small-SNR IB): water-fill on g_i = s_i t_i: d_i = min(theta'/s_i, t_i)
# Explained share of the score variance, averaged over queries: vartheta = sum_i s_i (t_i - d_i) / sum_i s_i t_i.
# Then the one-level tree law share = Phibar(z_T sqrt(vartheta) - z_r sqrt(1 - vartheta)), z_T = 4.26 (k/N = 1e-5), r = 0.95.
import math, numpy as np
def Phibar(x): return 0.5 * math.erfc(x / math.sqrt(2))
def waterfill(g, R):
    lo, hi = 1e-30, g.max()
    for _ in range(200):
        th = math.sqrt(lo * hi)
        rate = 0.5 * np.log(np.maximum(g / th, 1.0)).sum()
        if rate > R: lo = th
        else: hi = th
    return th
def run(t, s, K):
    R = math.log(K)
    th = waterfill(t, R); d_amb = np.minimum(th, t)
    g = s * t
    th2 = waterfill(g, R); d_q = np.minimum(th2 / s, t)
    tot = (s * t).sum()
    v_amb = (s * (t - d_amb)).sum() / tot; v_q = (s * (t - d_q)).sum() / tot
    sh = lambda v: Phibar(4.265 * math.sqrt(v) - 1.645 * math.sqrt(1 - v))
    return v_amb, v_q, sh(v_amb), sh(v_q)
n = 768; i = np.arange(1, n + 1)
cases = {
 "in-distribution, t ~ i^-1,   s = t":            (i ** -1.0, i ** -1.0),
 "in-distribution, t ~ i^-0.5, s = t":            (i ** -0.5, i ** -0.5),
 "in-distribution, t ~ i^-1.5, s = t":            (i ** -1.5, i ** -1.5),
 "isotropic queries, t ~ i^-1, s = 1":            (i ** -1.0, np.ones(n)),
 "OOD-like, t ~ i^-1, s concentrated on i=11..60": (i ** -1.0, np.where((i > 10) & (i <= 60), 1.0, 0.05)),
 "OOD-like, t ~ i^-1, s ~ reversed on first 100":  (i ** -1.0, np.r_[(np.arange(100, 0, -1.0)) ** -1.0 * 100, np.full(n - 100, 0.5)]),
}
for K in (1000, 16000):
    print("K = %d" % K)
    for name, (t, s) in cases.items():
        va, vq, sa, sq = run(t.astype(float), s.astype(float), K)
        print("  %-48s vartheta ambient %.3f, query metric %.3f ; share at recall .95: %.4f -> %.4f (x%.2f fewer rows)" % (name, va, vq, sa, sq, sa / sq))
