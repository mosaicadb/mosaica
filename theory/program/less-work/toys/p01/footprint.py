# Footprint in the Gaussian pair model [model]: a query q ~ N(0, I_D) has k = 10 answers x_j = rho q + sqrt(1-rho^2) z_j.
# Partition: k-means on N(0, I_D) rows, K cells. Count the distinct cells holding answers, and the cells the
# clairvoyant order (cells by decreasing N_c) needs for mean recall 0.9 and 0.95, and the mu-order's cells for the same.
# rho is taken from the one-parameter fit of the read law to chapter 6, section 6.11 (closed form), K = N/2000.
import math, sys, numpy as np
sys.path.insert(0, "..")
from pair_sim import kmeans, assign
rng = np.random.default_rng(3)
def run(D, K, rho, k=10, N=100000, nq=1500):
    X = rng.standard_normal((N, D)).astype(np.float32)
    C, lab = kmeans(X, K)
    sizes = np.bincount(lab, minlength=K) / N
    Q = rng.standard_normal((nq, D)).astype(np.float32)
    A = rho * Q[:, None, :] + math.sqrt(1 - rho * rho) * rng.standard_normal((nq, k, D)).astype(np.float32)
    cl = assign(A.reshape(-1, D), C).reshape(nq, k)
    S = Q @ (C / np.linalg.norm(C, axis=1, keepdims=True)).T
    foot = []; clair = np.zeros(k + 1); clair_rows = np.zeros(k + 1)
    order_rec = np.zeros(K)
    for i in range(nq):
        u, cnt = np.unique(cl[i], return_counts=True)
        foot.append(len(u))
        o = np.argsort(-cnt / sizes[u])            # clairvoyant: by realised N_c / n_c
        cum = np.cumsum(cnt[o]) / k
        clair[1:len(u) + 1] += cum; clair[len(u) + 1:] += 1.0
        rk = np.argsort(-S[i])                      # mu-order
        pos = np.empty(K, dtype=int); pos[rk] = np.arange(K)
        for c, n_ in zip(u, cnt):
            order_rec[pos[c]:] += n_ / k
    clair /= nq; order_rec /= nq
    def need(curve, r):
        j = int(np.searchsorted(curve, r)); 
        if j == 0: return 0.0
        return (j - 1) + (r - curve[j - 1]) / (curve[j] - curve[j - 1]) + 0.0
    return np.mean(foot), need(clair, 0.9), need(clair, 0.95), need(order_rec, 0.9) + 1, need(order_rec, 0.95) + 1
print("dataset rho K | D | mean distinct cells holding the 10 answers | clairvoyant cells for mean recall .9 / .95 | mu-order cells for .9 / .95")
meas = {"glove": (0.777, 592, "6.3 / 7.9 clusters' worth (12,664 / 15,741 rows)"), "yahoo": (0.896, 339, "3.6 / 4.9 (7,179 / 9,821 rows)"), "LAION text": (0.851, 500, "4.3 / 5.6 (8,504 / 11,105 rows)")}
for name, (rho, K, m) in meas.items():
    for D in (32, 128):
        f, c9, c95, o9, o95 = run(D, K, rho)
        print("%-10s rho=%.3f K=%d | D=%3d | %.2f | %.2f / %.2f | %.1f / %.1f   || measured clairvoyant: %s" % (name, rho, K, D, f, c9, c95, o9, o95, m))
        sys.stdout.flush()
