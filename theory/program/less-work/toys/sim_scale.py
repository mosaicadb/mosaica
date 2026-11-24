"""Toy for proposal 03, direction 'the row's scale is free' (heteroscedastic tree model).

Model: K clusters of F rows.  Score of row i of cluster c:  s = A_c + sqrt(1-theta) * kappa_i * g_i,
A_c ~ N(0, theta), g_i ~ N(0,1), kappa_i a per-row scale with E kappa^2 = 1 and coefficient of variation cv
(lognormal).  Targets: the k best rows.  Everything is told tau_k (as the leaf floors of 6.20 are).
Rules, each tuned to mean recall r over queries:
  hom  : read whole clusters with A_c >= theta_hom                         (the homoscedastic leaf rule)
  het  : read row i iff (tau - A_c) / (sqrt(1-theta) kappa_i) <= z*       (the row rule; kappa_i known for free)
  obs  : as het, but with kappa_i replaced by a noisy observation kappa_i * chi_i, chi_i = |g'|/sqrt(neff)
  mixed: clusters in the order of A_c up to the hom rule's count at recall r_hi, then the het cut inside them
Also prints the tail of the standardised within-cluster score: -d ln P / dz between 3 and 6 spreads.
"""
import sys
import numpy as np

rng = np.random.default_rng(0)
K, F, k, r = 500, 2000, 10, 0.9
NQ = int(sys.argv[1]) if len(sys.argv) > 1 else 60
NEFF = 30


def run(theta, cv):
    sl = np.sqrt(np.log(1 + cv * cv)) if cv > 0 else 0.0
    rec_h, rows_h = [], []
    Z_all, in_top, Zo_all = [], [], []
    A_all, top_cl = [], []
    for qi in range(NQ):
        A = rng.standard_normal(K) * np.sqrt(theta)
        kap = np.exp(rng.standard_normal((K, F)) * sl - sl * sl) if cv > 0 else np.ones((K, F))   # E kappa^2 = 1
        g = rng.standard_normal((K, F))
        s = A[:, None] + np.sqrt(1 - theta) * kap * g
        flat = s.ravel()
        idx = np.argpartition(-flat, k)[:k]
        tau = flat[idx].min()
        top = np.zeros(K * F, bool); top[idx] = True
        # het index
        z = (tau - A[:, None]) / (np.sqrt(1 - theta) * kap)
        chi = np.sqrt(rng.chisquare(NEFF, size=(K, F)) / NEFF)
        zo = (tau - A[:, None]) / (np.sqrt(1 - theta) * kap * chi)
        # keep only the candidates that can matter (z small) to bound memory
        keep = (z.ravel() < 9) | (zo.ravel() < 9)
        Z_all.append(z.ravel()[keep]); Zo_all.append(zo.ravel()[keep]); in_top.append(top[keep])
        A_all.append(A); top_cl.append(np.bincount(idx // F, minlength=K))
    A_all = np.array(A_all); top_cl = np.array(top_cl)
    # hom rule: threshold on (tau - A) is the same as on A when tau is told per query: use zeta_c = tau - A_c
    # mean recall as a function of a common threshold on A_c - tau_q  (tau differs by query, so threshold zeta)
    taus = np.array([0.0] * NQ)  # placeholder, zeta computed below
    # recompute zeta per query from the kept arrays is not possible; store zeta_c directly
    return Z_all, Zo_all, in_top, A_all, top_cl


def tune(vals_list, top_list, r, total):
    """smallest common threshold on vals (read if val <= thr) with mean recall >= r; returns thr, mean rows."""
    allv = np.concatenate(vals_list); allt = np.concatenate(top_list)
    order = np.argsort(allv)
    cum = np.cumsum(allt[order]) / total
    j = np.searchsorted(cum, r)
    thr = allv[order][j]
    return thr, (j + 1) / len(vals_list)


print(f"K={K} F={F} k={k} recall={r} queries={NQ}")
print("theta   cv | rows hom  rows het  rows obs | hom/het  hom/obs | tail hazard 3..6 sd (normal 4.7, Laplace 1.41)")
for theta in (0.30, 0.45, 0.60):
    for cv in (0.0, 0.15, 0.30, 0.45):
        sl = np.sqrt(np.log(1 + cv * cv)) if cv > 0 else 0.0
        zc_list, tc_list, zr_list, zo_list, tr_list = [], [], [], [], []
        for qi in range(NQ):
            A = rng.standard_normal(K) * np.sqrt(theta)
            kap = np.exp(rng.standard_normal((K, F)) * sl - sl * sl) if cv > 0 else np.ones((K, F))
            g = rng.standard_normal((K, F))
            s = A[:, None] + np.sqrt(1 - theta) * kap * g
            flat = s.ravel()
            idx = np.argpartition(-flat, k)[:k]
            tau = flat[idx].min()
            zeta = (tau - A) / np.sqrt(1 - theta)                    # cluster index (common spread)
            zc_list.append(zeta); tc_list.append(np.bincount(idx // F, minlength=K).astype(float))
            z = zeta[:, None] / kap
            chi = np.sqrt(rng.chisquare(NEFF, size=(K, F)) / NEFF)
            zo = z / chi
            keep = ((z < 8) | (zo < 8)).ravel()
            top = np.zeros(K * F, bool); top[idx] = True
            zr_list.append(z.ravel()[keep]); zo_list.append(zo.ravel()[keep]); tr_list.append(top[keep])
        total = NQ * k
        thr_h, cl_h = tune(zc_list, tc_list, r, total)
        rows_h = cl_h * F
        thr_r, rows_r = tune(zr_list, tr_list, r, total)
        thr_o, rows_o = tune(zo_list, tr_list, r, total)
        # tail of the standardised within-cluster score kappa*g
        m = 4_000_000
        kk = np.exp(rng.standard_normal(m) * sl - sl * sl) if cv > 0 else np.ones(m)
        x = kk * rng.standard_normal(m)
        p3, p6 = (x > 3).mean(), max((x > 6).mean(), 1e-12)
        haz = (np.log(p3) - np.log(p6)) / 3 if (x > 6).sum() > 5 else float('nan')
        print(f"{theta:.2f}  {cv:.2f} | {rows_h:8.0f} {rows_r:8.0f} {rows_o:8.0f} |  {rows_h/rows_r:5.2f}   {rows_h/rows_o:5.2f}  | {haz:.2f}"
              f"   (z* het={thr_r:.2f}, zeta* hom={thr_h:.2f})")
