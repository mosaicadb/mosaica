# Gaussian pair model: rows X ~ N(0, I_D); a query is Q = rho*X_i + sqrt(1-rho^2)*Z for a row i (its planted answer).
# Partition the rows into K cells; read cells in decreasing centre score q.m_c/|m_c| (or q.m_c);
# cost = share of rows in the cells read up to and including the answer's cell.
# Compare the share needed for recall r with the Borell floor  r <= P(G1 >= b | G2 >= a_K), share = Phibar(b).
import math, sys
import numpy as np
rng = np.random.default_rng(7)

def Phibar(x): return 0.5 * math.erfc(x / math.sqrt(2.0))
def Phibar_inv(p):
    lo, hi = -12.0, 12.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if Phibar(mid) > p: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)

def floor_share(K, rho, r, npts=20001):
    # exact Borell bound for equal cells: r <= P(G1 >= b | G2 >= a), minimal share = Phibar(b)
    a = Phibar_inv(1.0 / K)
    g = np.linspace(a, a + 12.0, npts)
    w = np.exp(-0.5 * g * g); w /= w.sum()
    def rec(b):
        return float(np.sum(w * np.array([Phibar((b - rho * gi) / math.sqrt(1 - rho * rho)) for gi in g[::50]]).repeat(50)[:npts]) / w.sum())
    lo, hi = -10.0, 10.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if rec(mid) > r: lo = mid
        else: hi = mid
    return Phibar(0.5 * (lo + hi)), Phibar(rho * a - Phibar_inv(1 - r) * math.sqrt(1 - rho * rho))

def kmeans(X, K, iters=12):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(iters):
        lab = assign(X, C)
        for c in range(K):
            m = lab == c
            if m.any(): C[c] = X[m].mean(0)
            else: C[c] = X[rng.integers(len(X))]
    return C, assign(X, C)

def assign(X, C):
    lab = np.empty(len(X), dtype=np.int64)
    cn = (C * C).sum(1)
    for s in range(0, len(X), 20000):
        d = X[s:s + 20000] @ C.T * 2 - cn
        lab[s:s + 20000] = d.argmax(1)
    return lab

def run(D, K, rho, N=120000, nq=4000, kind="kmeans"):
    X = rng.standard_normal((N, D)).astype(np.float32)
    if kind == "kmeans":
        C, lab = kmeans(X, K)
    else:  # simplex-like: cell = argmax over the first K coordinates (needs K <= D)
        lab = X[:, :K].argmax(1)
    sizes = np.bincount(lab, minlength=K).astype(np.float64)
    M = np.zeros((K, D)); np.add.at(M, lab, X); M /= np.maximum(sizes, 1)[:, None]
    idx = rng.choice(N, nq, replace=False)
    Q = rho * X[idx] + math.sqrt(1 - rho * rho) * rng.standard_normal((nq, D)).astype(np.float32)
    out = {}
    for keyname in ("unit", "raw"):
        Mk = M / np.linalg.norm(M, axis=1, keepdims=True) if keyname == "unit" else M
        S = Q @ Mk.T                                  # centre scores
        own = S[np.arange(nq), lab[idx]]
        cost = ((S >= own[:, None]) * sizes[None, :]).sum(1) / N   # share read when the answer's cell is reached
        out[keyname] = np.sort(cost)
    return out, sizes

print("D K rho kind | share of rows read for recall 0.5 / 0.9 / 0.95 (key q.m/|m|; key q.m) | Borell floor exact (approx form) at 0.5 / 0.9 / 0.95")
cfgs = [(64, 64, 0.8, "simplex"), (64, 64, 0.8, "kmeans"), (64, 256, 0.8, "kmeans"), (64, 1024, 0.8, "kmeans"),
        (16, 256, 0.8, "kmeans"), (16, 1024, 0.8, "kmeans"), (256, 256, 0.8, "simplex"), (256, 256, 0.8, "kmeans"),
        (64, 256, 0.6, "kmeans"), (64, 256, 0.9, "kmeans")]
for D, K, rho, kind in cfgs:
    out, sizes = run(D, K, rho, kind=kind)
    row = []
    for keyname in ("unit", "raw"):
        c = out[keyname]
        row.append(" / ".join("%.4f" % c[int(r * len(c)) - 1] for r in (0.5, 0.9, 0.95)))
    fl = [floor_share(K, rho, r) for r in (0.5, 0.9, 0.95)]
    print("%3d %4d %.1f %-7s | %s ; %s | %s  (%s) | cv sizes %.2f" % (D, K, rho, kind, row[0], row[1],
          " / ".join("%.4f" % f[0] for f in fl), " / ".join("%.4f" % f[1] for f in fl), sizes.std() / sizes.mean()))
    sys.stdout.flush()
