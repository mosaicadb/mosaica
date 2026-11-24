# Gaussian pair model, held-out answers (no leakage of the answer into its cell's centre), and a second assignment.
import math, sys
import numpy as np
from pair_sim import Phibar, Phibar_inv, floor_share, kmeans
rng = np.random.default_rng(11)

def top2(X, C):
    cn = (C * C).sum(1)
    a1 = np.empty(len(X), dtype=np.int64); a2 = np.empty(len(X), dtype=np.int64)
    for s in range(0, len(X), 20000):
        d = X[s:s + 20000] @ C.T * 2 - cn
        o = np.argpartition(-d, 2, axis=1)[:, :2]
        dd = np.take_along_axis(d, o, 1)
        sw = dd[:, 0] < dd[:, 1]
        o[sw] = o[sw][:, ::-1]
        a1[s:s + 20000] = o[:, 0]; a2[s:s + 20000] = o[:, 1]
    return a1, a2

def soar2(X, C, a1, lam=1.0):
    # SOAR-style second assignment: minimise |r'|^2 + lam * (r'.r)^2/|r|^2 over cells other than the first
    a2 = np.empty(len(X), dtype=np.int64)
    cn = (C * C).sum(1)
    for s in range(0, len(X), 5000):
        x = X[s:s + 5000]; r = x - C[a1[s:s + 5000]]
        rn = (r * r).sum(1)
        d2 = (x * x).sum(1)[:, None] - 2 * x @ C.T + cn[None, :]          # |x - c|^2
        pr = (r * x).sum(1)[:, None] - r @ C.T                              # r.(x - c)
        loss = d2 + lam * pr * pr / rn[:, None]
        loss[np.arange(len(x)), a1[s:s + 5000]] = np.inf
        a2[s:s + 5000] = loss.argmin(1)
    return a2

def run(D, K, rho, N=120000, nq=6000):
    X = rng.standard_normal((N, D)).astype(np.float32)
    C, _ = kmeans(X, K)
    a1, a2 = top2(X, C)
    s2 = soar2(X, C, a1)
    n1 = np.bincount(a1, minlength=K).astype(float)
    n2 = n1 + np.bincount(a2, minlength=K)
    n2s = n1 + np.bincount(s2, minlength=K)
    Mk = C / np.linalg.norm(C, axis=1, keepdims=True)
    Y = rng.standard_normal((nq, D)).astype(np.float32)        # held-out answers
    b1, b2 = top2(Y, C); bs = soar2(Y, C, b1)
    Q = rho * Y + math.sqrt(1 - rho * rho) * rng.standard_normal((nq, D)).astype(np.float32)
    S = Q @ Mk.T
    own1 = S[np.arange(nq), b1]
    c_single = np.sort(((S >= own1[:, None]) * n1[None, :]).sum(1) / N)
    res = {"single": c_single}
    for nm, bb, nn in (("second-nearest", b2, n2), ("SOAR", bs, n2s)):
        own = np.maximum(own1, S[np.arange(nq), bb])
        res[nm] = np.sort(((S >= own[:, None]) * nn[None, :]).sum(1) / N)
    # correlation of the centre-score deficits of the two cells (the model's residual correlation)
    r1 = Y - C[b1]; r2 = Y - C[b2]; rs = Y - C[bs]
    cos2 = np.mean((r1 * r2).sum(1) / np.sqrt((r1 * r1).sum(1) * (r2 * r2).sum(1)))
    coss = np.mean((r1 * rs).sum(1) / np.sqrt((r1 * r1).sum(1) * (rs * rs).sum(1)))
    return res, cos2, coss

print("held-out answers; share of rows (copies) read at recall 0.5/0.9/0.95/0.99")
for D, K, rho in [(64, 256, 0.8), (64, 1024, 0.8), (16, 256, 0.8), (16, 1024, 0.8), (64, 256, 0.9), (256, 256, 0.8)]:
    res, cos2, coss = run(D, K, rho)
    fl = [floor_share(K, rho, r)[0] for r in (0.5, 0.9, 0.95, 0.99)]
    fa = [floor_share(K, rho, r)[1] for r in (0.5, 0.9, 0.95, 0.99)]
    print("D=%d K=%d rho=%.1f" % (D, K, rho))
    for nm in ("single", "second-nearest", "SOAR"):
        c = res[nm]
        v = [c[int(r * len(c)) - 1] for r in (0.5, 0.9, 0.95, 0.99)]
        print("   %-15s %s" % (nm, " / ".join("%.4f" % x for x in v)), ("  ratio to single: " + " / ".join("%.2f" % (x / y) for x, y in zip(v, vs))) if nm != "single" else "")
        if nm == "single": vs = v
    print("   Borell floor     %s   closed form %s ; mean cos(r, r') second-nearest %.2f, SOAR %.2f" % (" / ".join("%.4f" % x for x in fl), " / ".join("%.4f" % x for x in fa), cos2, coss))
    sys.stdout.flush()
