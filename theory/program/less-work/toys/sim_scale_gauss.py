"""Row-scale rule when the cluster is exactly Gaussian in neff dimensions (no heavy tail at all):
score = A_c + sqrt(1-theta) * g_1, the row's scale is |g|/sqrt(neff), known for free from the key.
hom: whole clusters by zeta_c; het: rows by zeta_c / scale_i.  Both told tau_k; tuned to mean recall 0.9."""
import numpy as np
rng = np.random.default_rng(1)
K, F, k, r, NQ = 500, 2000, 10, 0.9, 30

def tune(vals, tops, total):
    v = np.concatenate(vals); t = np.concatenate(tops)
    o = np.argsort(v); cum = np.cumsum(t[o]) / total
    j = np.searchsorted(cum, r)
    return (j + 1) / len(vals)

print("theta neff | rows hom  rows het | hom/het | cv of scale")
for theta in (0.30, 0.45, 0.60):
    for neff in (20, 40, 100):
        zc, tc, zr, tr = [], [], [], []
        for qi in range(NQ):
            A = rng.standard_normal(K) * np.sqrt(theta)
            g1 = rng.standard_normal((K, F)).astype(np.float32)
            rest = rng.chisquare(neff - 1, size=(K, F)).astype(np.float32)
            scale = np.sqrt((g1 * g1 + rest) / neff)
            s = A[:, None] + np.sqrt(1 - theta) * g1
            flat = s.ravel(); idx = np.argpartition(-flat, k)[:k]; tau = flat[idx].min()
            zeta = (tau - A) / np.sqrt(1 - theta)
            zc.append(zeta); tc.append(np.bincount(idx // F, minlength=K).astype(float))
            z = (zeta[:, None] / scale).ravel(); keep = z < 8
            top = np.zeros(K * F, bool); top[idx] = True
            zr.append(z[keep]); tr.append(top[keep])
        rows_h = tune(zc, tc, NQ * k) * F; rows_r = tune(zr, tr, NQ * k)
        print(f"{theta:.2f} {neff:4d} | {rows_h:8.0f} {rows_r:8.0f} |  {rows_h/rows_r:5.2f}  | {1/np.sqrt(2*neff):.3f}")
