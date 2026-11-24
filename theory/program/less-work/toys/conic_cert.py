"""Check of the conic certificate of proposal 05, section 1.

For unit vectors, non-negative weights a_i and found rows x_i:  q.y <= sum_i a_i (x_i.y) + ||q - sum_i a_i x_i||.
If y is not among the J nearest rows of any x_i, then x_i.y <= c_J(x_i), the similarity of x_i to its J-th nearest row, so

    q.y <= sum_i a_i c_J(x_i) + ||q - sum_i a_i x_i||   for every row y outside all the lists.

The script takes the true top-k rows as the found rows, fits a by non-negative least squares, and reports how often the
bound falls below tau_k (then every cluster not named by a list is certified to hold no answer row), and how many
clusters the lists name. numpy only.  usage: conic_cert.py MODEL SEED N [key=value ...]   (models of coloc_sim2.py)
"""
import sys, math
import numpy as np

MODEL, SEED, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rng = np.random.default_rng(SEED)
n, k, NQ = 64, 10, 300
K = N // 1000
P = dict(n_sup=3, n_cls=300, s1=0.5, s2=0.4, d_loc=8, s3=1.2, s4=0.3, ood=0.0)
for a in sys.argv[4:]:
    kk, vv = a.split("=")
    P[kk] = type(P[kk])(vv)


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def make(count, state=None):
    if MODEL in ("clumped", "filament"):
        if state is None:
            n_sup, n_cls = P["n_sup"], P["n_cls"]
            sup = rng.normal(size=(n_sup, n)) * P["s1"]
            cls = np.repeat(sup, n_cls, axis=0) + rng.normal(size=(n_sup * n_cls, n)) * P["s2"]
            basis = rng.normal(size=(n_sup * n_cls, n, P["d_loc"])) / math.sqrt(n)
            w = rng.lognormal(0.0, 0.8, size=n_sup * n_cls)
            state = (cls, basis, w / w.sum())
        cls, basis, w = state
        lab = rng.choice(len(w), size=count, p=w)
        u = rng.normal(size=(count, basis.shape[2]))
        x = cls[lab] + np.einsum("ind,id->in", basis[lab], u) * P["s3"] + rng.normal(size=(count, n)) * P["s4"]
        return unit(x).astype(np.float32), lab, state
    state = state or ((1.0 + np.arange(n)) ** -0.5,)
    return unit(rng.normal(size=(count, n)) * state[0]).astype(np.float32), np.zeros(count, dtype=int), state


def nnls(A, b, iters=3000):
    """min ||A a - b||, a >= 0, by projected gradient (A is n x m with m about 10)."""
    G = A.T @ A
    h = A.T @ b
    L = np.linalg.eigvalsh(G)[-1]
    a = np.maximum(np.linalg.lstsq(A, b, rcond=None)[0], 0)
    for _ in range(iters):
        a = np.maximum(a - (G @ a - h) / L, 0)
    return a


X, lab, state = make(N)
Q, qlab, _ = make(NQ, state)
cent = X[rng.choice(N, K, replace=False)].copy()
for it in range(25):
    a = np.argmax(X @ cent.T, axis=1)
    for c in range(K):
        m = X[a == c]
        cent[c] = unit(m.sum(0)) if len(m) else X[rng.integers(N)]
assign = np.argmax(X @ cent.T, axis=1)

S = Q @ X.T
top = np.argsort(-S, axis=1)[:, :k + 1]
tau = np.take_along_axis(S, top[:, :k], axis=1).min(1)
Js = [32, 128, 512, 2048, 8192]
ok = {j: 0 for j in Js}
named = {j: [] for j in Js}
listed_rows = {j: [] for j in Js}
slack = {j: [] for j in Js}
res, asum = [], []
for i in range(NQ):
    rows = top[i, :k]
    A = X[rows].astype(np.float64).T
    q = Q[i].astype(np.float64)
    a = nnls(A, q)
    r = np.linalg.norm(q - A @ a)
    res.append(r)
    asum.append(a.sum())
    Sx = X[rows] @ X.T
    Sx[np.arange(k), rows] = -2.0
    order = np.argsort(-Sx, axis=1)[:, :Js[-1]]
    sims = np.take_along_axis(Sx, order, axis=1)
    for j in Js:
        cj = sims[:, j - 1].astype(np.float64)
        bound = float(a @ cj) + r
        slack[j].append(tau[i] - bound)
        ok[j] += bound < tau[i]
        named[j].append(len(set(assign[order[:, :j]].ravel().tolist())))
        listed_rows[j].append(len(set(order[:, :j].ravel().tolist())))
print(f"model {MODEL} {P} N {N} K {K}; tau_k mean {tau.mean():.3f}")
print(f"non-negative reconstruction of q from its top-{k} rows: residual norm mean {np.mean(res):.3f} "
      f"(10% {np.quantile(res, .1):.3f}, 90% {np.quantile(res, .9):.3f}); sum of weights mean {np.mean(asum):.3f}")
print("     J   queries certified   mean (tau_k - bound)   clusters named by the lists   distinct rows listed")
for j in Js:
    print(f"  {j:5d}   {ok[j] / NQ:8.3f}           {np.mean(slack[j]):+.3f}                 {np.mean(named[j]):6.1f}"
          f"                    {np.mean(listed_rows[j]):8.0f}")
