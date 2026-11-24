"""Toy check for proposal 03, direction on partitions nested by the query families' invariances.

Rows = class mean (semantic subspace S, 3-level tree) + nuisance ('view': 6 discrete views + scatter, in a
separate subspace V shared by every class) + isotropic noise; unit-normalised.
Image queries = held-out rows.  Text queries = b*classmean + a*gap + isotropic noise: blind to V.
Partitions of about 192 cells: flat spherical k-means; k-means in the text queries' second-moment metric;
nested (parents in the text metric, children by plain k-means inside each parent); genus cells (oracle labels).
Order: mu_c + 3 sigma_c(q) with the exact sigma_c, whole cells read, exact search inside.
"""
import sys
import numpy as np

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
S_XI = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
VIEW = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
rng = np.random.default_rng(seed)
n = 48
dS = slice(1, 29); dV = slice(29, 37)
F1, F2, F3 = 20, 10, 10
k = 10; NQ = 400; B_OOD = 0.45


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def sub(shape, sl, norm):
    a = np.zeros(shape + (n,)); w = sl.stop - sl.start
    a[..., sl] = rng.standard_normal(shape + (w,)) / np.sqrt(w) * norm
    return a


allbutgap = slice(1, n)
common = sub((), dS, 0.9)
h1 = sub((F1,), dS, 0.55); h2 = sub((F1, F2), dS, 0.45); h3 = sub((F1, F2, F3), dS, 0.40)
cls_mean = (common + h1[:, None, None] + h2[:, :, None] + h3).reshape(-1, n)
C = cls_mean.shape[0]
views = sub((6,), dV, VIEW)
sizes = np.maximum(10, rng.lognormal(np.log(80), 0.8, size=C).astype(int))
labels = np.repeat(np.arange(C), sizes); N = labels.size
gap = np.zeros(n); gap[0] = 1.0


def draw_rows(lab):
    m = lab.size
    v = views[rng.integers(0, 6, size=m)] + sub((m,), dV, 0.25)
    return unit(cls_mean[lab] + v + sub((m,), allbutgap, 0.30))


def draw_text(lab):
    m = lab.size
    return unit(B_OOD * unit(cls_mean[lab]) + 0.7 * gap + rng.standard_normal((m, n)) / np.sqrt(n) * S_XI)


X = draw_rows(labels)


def kmeans(Y, K, iters=20, spherical=True, rng=rng):
    cent = Y[rng.choice(Y.shape[0], K, replace=False)].copy()
    for it in range(iters):
        if spherical:
            a = np.argmax(Y @ cent.T, axis=1)
        else:
            a = np.argmin((cent ** 2).sum(1)[None, :] - 2 * Y @ cent.T, axis=1)
        for c in range(K):
            idx = np.where(a == c)[0]
            if idx.size:
                cent[c] = unit(Y[idx].mean(0)) if spherical else Y[idx].mean(0)
            else:
                cent[c] = Y[rng.integers(Y.shape[0])]
    if spherical:
        return np.argmax(Y @ cent.T, axis=1)
    return np.argmin((cent ** 2).sum(1)[None, :] - 2 * Y @ cent.T, axis=1)


# text queries' second-moment metric, from 600 training prompts with the gap removed and their mean removed
Qt = draw_text(rng.choice(C, 600, p=sizes / sizes.sum()))
Qt0 = Qt - np.outer(Qt @ gap, gap); Qt0 = Qt0 - Qt0.mean(0)
ST = Qt0.T @ Qt0 / Qt0.shape[0]
ev, evec = np.linalg.eigh(ST)
ST_half = (evec * np.sqrt(np.maximum(ev, 0))) @ evec.T
Xc = X - X.mean(0)
print(f"N={N}; text second moment: share of trace in S={np.trace(ST[dS, dS])/np.trace(ST):.2f}, in V={np.trace(ST[dV, dV])/np.trace(ST):.2f};"
      f" rows' variance: share in S={Xc[:, dS].var(0).sum()/Xc.var(0).sum():.2f}, in V={Xc[:, dV].var(0).sum()/Xc.var(0).sum():.2f}")

parts = {}
parts['flat k-means (as built)'] = kmeans(X, 192)
Y = Xc @ ST_half
parts['k-means in the text metric'] = kmeans(Y, 192, spherical=False)
par = kmeans(Y, 48, spherical=False)
nested = np.zeros(N, dtype=int)
for p in range(48):
    idx = np.where(par == p)[0]
    kk = max(1, min(4, idx.size // 50))
    nested[idx] = p * 4 + (kmeans(X[idx], kk) if kk > 1 else 0)
_, nested = np.unique(nested, return_inverse=True)
parts['nested: 48 text-metric parents x 4'] = nested
parts['parents only (48 cells)'] = par
parts['genus cells (oracle labels)'] = labels // F3

qi_lab = rng.choice(C, NQ, p=sizes / sizes.sum()); Qi = draw_rows(qi_lab)
qo_lab = rng.choice(C, NQ, p=sizes / sizes.sum()); Qo = draw_text(qo_lab)
Si = Qi @ X.T; So = Qo @ X.T
topi = np.argpartition(-Si, k, axis=1)[:, :k]; topo = np.argpartition(-So, k, axis=1)[:, :k]
print(f"text top-10 in the query's class: {np.mean(labels[topo] == qo_lab[:, None]):.2f}")


def run(a, Q, S, top):
    K = a.max() + 1
    n_c = np.bincount(a, minlength=K).astype(float)
    M = np.zeros((K, n)); sig = np.zeros((Q.shape[0], K))
    for c in range(K):
        Xk = X[a == c]
        M[c] = Xk.mean(0)
        P = Xk @ Q.T                                  # (n_c, NQ)
        sig[:, c] = P.std(0)
    mu = Q @ M.T
    Nc = np.zeros((Q.shape[0], K))
    for i in range(Q.shape[0]):
        Nc[i] = np.bincount(a[top[i]], minlength=K)
    # share of the score variance over rows that the cells explain (S4a of the partition track), mean over queries
    tot = S.var(1)
    expl = ((mu - (mu * n_c).sum(1, keepdims=True) / N) ** 2 * n_c).sum(1) / N / tot
    out = {}
    for nm, key in (('mu+3sigma', mu + 3 * sig), ('clairvoyant', Nc / n_c)):
        order = np.argsort(-key, axis=1)
        rows = np.cumsum(n_c[order], axis=1); rec = np.cumsum(np.take_along_axis(Nc, order, axis=1), axis=1) / k
        # rows needed per query to reach recall 0.9 (whole cells), mean over queries, as a share of N
        need = np.take_along_axis(rows, np.argmax(rec >= 0.9 - 1e-9, axis=1)[:, None], axis=1)[:, 0] / N
        r2 = []
        for b in (0.01, 0.02, 0.05):
            j = (rows <= b * N).sum(1)
            r2.append(np.where(j > 0, np.take_along_axis(rec, np.maximum(j - 1, 0)[:, None], axis=1)[:, 0], 0).mean())
        out[nm] = (need.mean(), r2)
    return expl.mean(), (Nc > 0).sum(1).mean(), out, K


for nm, a in parts.items():
    for qn, (Q, S, top) in (('image', (Qi, Si, topi)), ('text ', (Qo, So, topo))):
        expl, cells, out, K = run(a, Q, S, top)
        m3, cl = out['mu+3sigma'], out['clairvoyant']
        print(f"{nm:36s} K={K:3d} {qn}: explained={expl:.2f} answer cells={cells:.2f} | mu+3sigma: mean rows to 0.9 = {100*m3[0]:.2f}%"
              f"  recall@1/2/5% = {m3[1][0]:.3f} {m3[1][1]:.3f} {m3[1][2]:.3f} | clairvoyant rows to 0.9 = {100*cl[0]:.2f}%")
