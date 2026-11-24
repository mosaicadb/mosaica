"""Toy check of the planted-query model (proposal 03, directions 1 and 2).

Corpus: unit rows = hierarchical class means (3 levels) + within-class noise + a 'view' nuisance that cuts
across classes.  Partition: spherical k-means, K cells (NOT the generating classes).
Queries: in-distribution = held-out rows; OOD = b*classmean + a*gap + isotropic cross-modal noise, renormalised.
Orders compared on recall@10 against rows scanned; search inside a visited cell is exact.
"""
import sys
import numpy as np

rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
n = 48
F1, F2, F3 = 20, 10, 10          # families, genera per family, species per genus
K = 200
k = 10
NQ = 400
R = 8                            # rank of the stored covariance sketch
B_OOD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.45   # image-like share of an OOD query
S_XI = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6     # norm of cross-modal noise
W_LOW = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0    # scale of the low-rank within-class part
W_ISO = float(sys.argv[5]) if len(sys.argv) > 5 else 0.38   # isotropic within-class noise
RW = int(sys.argv[6]) if len(sys.argv) > 6 else 4          # rank of the low-rank within-class part


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


# ---- corpus -------------------------------------------------------------------------------------------------------
gap = np.zeros(n); gap[0] = 1.0                                  # rows have no component along the gap
def rnd(*shape):                                                 # Gaussian in the n-1 dims orthogonal to the gap
    a = rng.standard_normal(shape + (n,)); a[..., 0] = 0.0
    return a / np.sqrt(n - 1)

common = unit(rnd()) * 0.9                                       # common mean (anisotropy)
h1 = rnd(F1) * 0.55
h2 = rnd(F1, F2) * 0.45
h3 = rnd(F1, F2, F3) * 0.40
cls_mean = (common + h1[:, None, None] + h2[:, :, None] + h3).reshape(-1, n)     # C classes
C = cls_mean.shape[0]
genus_of = np.repeat(np.arange(F1 * F2), F3)
# genus-specific low-rank within-class shape, plus 3 global 'views' in a 4-dim nuisance subspace
gdirs = rnd(F1 * F2, RW) * np.sqrt(n - 1)
gdirs = unit(gdirs)
gvar = (rng.uniform(0.02, 0.12, size=(F1 * F2, RW)) * 2 * W_LOW) ** 2
views = rnd(3) * 0.55
sizes = np.maximum(10, rng.lognormal(np.log(80), 0.8, size=C).astype(int))
labels = np.repeat(np.arange(C), sizes)
N = labels.size


def draw_rows(lab):
    m = lab.size
    g = genus_of[lab]
    z = rng.standard_normal((m, RW)) * np.sqrt(gvar[g])
    w = np.einsum('mi,mij->mj', z, gdirs[g]) + rnd(m) * W_ISO
    v = views[rng.integers(0, 3, size=m)] + rnd(m) * 0.10
    return unit(cls_mean[lab] + w + v)


X = draw_rows(labels).astype(np.float64)

# ---- spherical k-means --------------------------------------------------------------------------------------------
cent = X[rng.choice(N, K, replace=False)].copy()
for it in range(25):
    a = np.argmax(X @ cent.T, axis=1)
    for c in range(K):
        idx = np.where(a == c)[0]
        cent[c] = unit(X[idx].mean(0)) if idx.size else X[rng.integers(N)]
a = np.argmax(X @ cent.T, axis=1)
n_c = np.bincount(a, minlength=K)
M = np.zeros((K, n)); Sig = np.zeros((K, n, n))
for c in range(K):
    Xc = X[a == c]
    M[c] = Xc.mean(0)
    Sig[c] = np.cov(Xc.T, bias=True) if Xc.shape[0] > 1 else np.eye(n) * 1e-4
rad2 = 1.0 - (M ** 2).sum(1)
# PPCA sketch: top R eigenpairs + isotropic rest
evals, evecs = np.linalg.eigh(Sig)
lam = evals[:, -R:]; U = evecs[:, :, -R:]
s2 = np.maximum((np.trace(Sig, axis1=1, axis2=2) - lam.sum(1)) / (n - R), 1e-8)
cells_per_class = np.array([np.unique(a[labels == y]).size for y in rng.choice(C, 200, replace=False)])
print(f"N={N} K={K} classes={C} cells/class mean={cells_per_class.mean():.1f}  rms radius={np.sqrt(rad2.mean()):.3f}")


def logdens(Q, Mc, lam_c, U_c, s2_c):
    """log N(q; m_c, U lam U' + s2 (I - UU')) for all queries (rows of Q) and all cells; returns (NQ, K)."""
    out = np.empty((Q.shape[0], K))
    for c in range(K):
        D = Q - Mc[c]
        P = D @ U_c[c]                                   # (NQ, R)
        perp = (D ** 2).sum(1) - (P ** 2).sum(1)
        out[:, c] = -0.5 * ((P ** 2 / lam_c[c]).sum(1) + perp / s2_c[c]
                            + np.log(lam_c[c]).sum() + (n - R) * np.log(s2_c[c]))
    return out


def evaluate(Q, name, keys, budgets=(0.01, 0.02, 0.05)):
    S = Q @ X.T                                          # (NQ, N)
    top = np.argpartition(-S, k, axis=1)[:, :k]
    Nc = np.zeros((Q.shape[0], K))
    for i in range(Q.shape[0]):
        Nc[i] = np.bincount(a[top[i]], minlength=K)
    keys = dict(keys)
    keys['clairvoyant N_c/n_c'] = Nc / n_c
    print(f"--- {name}: answer cells per query mean={np.mean((Nc > 0).sum(1)):.2f}")
    res = {}
    for nm, key in keys.items():
        order = np.argsort(-key, axis=1)
        rows = np.cumsum(n_c[order], axis=1)
        rec = np.cumsum(np.take_along_axis(Nc, order, axis=1), axis=1) / k
        line = []
        for b in budgets:
            j = (rows <= b * N).sum(1)                   # cells fully inside the budget
            r = np.where(j > 0, np.take_along_axis(rec, np.maximum(j - 1, 0)[:, None], axis=1)[:, 0], 0.0)
            line.append(r.mean())
        # mean rows (share) at which the mean recall of a fixed cell count first reaches 0.9
        mrec = rec.mean(0); mrows = rows.mean(0) / N
        j90 = np.argmax(mrec >= 0.9); j95 = np.argmax(mrec >= 0.95)
        res[nm] = (line, mrows[j90], mrows[j95])
        print(f"{nm:34s} recall@1/2/5% rows: {line[0]:.3f} {line[1]:.3f} {line[2]:.3f}   "
              f"rows to 0.90: {100*mrows[j90]:.2f}%  to 0.95: {100*mrows[j95]:.2f}%")
    return S, top, Nc, res


def common_keys(Q, S):
    mu = Q @ M.T
    sig = np.sqrt(np.maximum(np.einsum('qi,cij,qj->qc', Q, Sig, Q), 1e-12))
    tau = np.sort(S, axis=1)[:, -k][:, None]
    return mu, sig, tau


# ---- in-distribution queries (held-out rows) ----------------------------------------------------------------------
qlab = rng.choice(C, NQ, p=sizes / sizes.sum())
Qi = draw_rows(qlab)
Si = Qi @ X.T
mu, sig, tau = common_keys(Qi, Si)
ld = logdens(Qi, M, lam, U, s2)
keys = {
    'O1  mu': mu,
    'L3  mu+3sigma': mu + 3 * sig,
    'zeta (true tau)': -(tau - mu) / sig,
    'radius  mu+rad^2/2': mu + 0.5 * rad2,
    'P   log-density (PPCA r=8)': ld,
    'P/8 tempered log-density': None,
}
# a tempered form: the same quadratic form with the isotropic rest counted as n_eff dims, not n-R
def logdens_temp(Q, neff):
    out = np.empty((Q.shape[0], K))
    for c in range(K):
        D = Q - M[c]; P = D @ U[c]
        perp = (D ** 2).sum(1) - (P ** 2).sum(1)
        out[:, c] = -0.5 * ((P ** 2 / lam[c]).sum(1) + np.log(lam[c]).sum()
                            + neff * (perp / ((n - R) * s2[c]) + np.log(s2[c])))
    return out
keys['P/8 tempered log-density'] = logdens_temp(Qi, 8)
evaluate(Qi, 'in-distribution (held-out rows)', keys)

# ---- OOD queries: b*classmean_dir + a*gap + xi ---------------------------------------------------------------------
def draw_ood(lab):
    m = lab.size
    xi = rng.standard_normal((m, n)) / np.sqrt(n) * S_XI
    return unit(B_OOD * unit(cls_mean[lab]) + 0.7 * gap + xi)

qlab = rng.choice(C, NQ, p=sizes / sizes.sum())
Qo = draw_ood(qlab)
So = Qo @ X.T
mu, sig, tau = common_keys(Qo, So)
# fit b and Sigma_xi from 600 training OOD queries paired with their top-1 row (no labels used)
tl = rng.choice(C, 600, p=sizes / sizes.sum()); Qt = draw_ood(tl)
x1 = X[np.argmax(Qt @ X.T, axis=1)]
Qt0 = Qt - np.outer(Qt @ gap, gap)                       # gap removed (rows are constant along it)
bhat = (Qt0 * x1).sum() / (x1 * x1).sum()
Dt = Qt0 - bhat * x1
Sxi = Dt.T @ Dt / Dt.shape[0] + 1e-4 * np.eye(n)
print(f"fitted b={bhat:.3f}  tr Sigma_xi={np.trace(Sxi):.3f}  ||q0||^2 mean={np.mean((Qt0**2).sum(1)):.3f}")
Q0 = Qo - np.outer(Qo @ gap, gap)
ldo = np.empty((NQ, K))
for c in range(K):
    Cov = bhat ** 2 * Sig[c] + Sxi
    Lc = np.linalg.cholesky(Cov)
    D = np.linalg.solve(Lc, (Q0 - bhat * M[c]).T).T
    ldo[:, c] = -0.5 * (D ** 2).sum(1) - np.log(np.diag(Lc)).sum()
# isotropic-noise corollary: mu_c + (b/2) rad_c^2 in the query's own units (q0.m_c - b/2 |m_c|^2)
iso = Q0 @ M.T - 0.5 * bhat * (M ** 2).sum(1)
keys = {
    'O1  mu': mu,
    'L3  mu+3sigma': mu + 3 * sig,
    'zeta (true tau)': -(tau - mu) / sig,
    'G-iso  mu+(b/2)rad^2': iso,
    'G   log-density b^2Sig_c+Sig_xi': ldo,
}
So_, topo, Nco, _ = evaluate(Qo, f'OOD (b={B_OOD}, |xi|={S_XI})', keys)
print(f"share of the OOD top-10 that are rows of the query's own class: {np.mean(labels[topo] == qlab[:, None]):.3f};  top-1 in class: {np.mean(labels[np.argmax(So, axis=1)] == qlab):.3f}")

# ---- direction 2: steering by found rows, and how coherent the answer set is ---------------------------------------
# coherence: least cosine between the true top-1 and the rest of the true top-10
def coherence(Q, S, top):
    out = []
    for i in range(Q.shape[0]):
        t = top[i][np.argsort(-S[i, top[i]])]
        out.append((X[t[1:]] @ X[t[0]]).min())
    return np.array(out)
topi = np.argpartition(-Si, k, axis=1)[:, :k]
coh_i = coherence(Qi, Si, topi); coh_o = coherence(Qo, So, topo)
# how many rows lie within that cosine of the top-1 (the candidate set a coherence stop must cover)
def cap_count(S, top, coh):
    out = []
    for i in range(0, S.shape[0], 4):
        t1 = top[i][np.argmax(S[i, top[i]])]
        out.append(((X @ X[t1]) >= coh[i]).sum())
    return np.array(out)
print(f"coherence (min cos of top-1 to rest of top-10): in-dist median={np.median(coh_i):.3f} "
      f"p10={np.quantile(coh_i, .1):.3f};  OOD median={np.median(coh_o):.3f} p10={np.quantile(coh_o, .1):.3f}")
cc = cap_count(So, topo, coh_o)
print(f"rows within the query's own coherence radius of its top-1 (OOD): median={np.median(cc):.0f} "
      f"({100*np.median(cc)/N:.2f}% of rows), p90={np.quantile(cc, .9):.0f}")

# steering: read j0 cells by L3, then re-rank the unread cells by a mix of the q-key and the best found row's key
def steer(Q, S, Nc, mu, sig, j0=2, weights=(0.0, 0.5, 1.0, 2.0), budgets=(0.01, 0.02, 0.05)):
    base = mu + 3 * sig
    order0 = np.argsort(-base, axis=1)
    out = {}
    for wgt in weights:
        recs = np.zeros(len(budgets))
        for i in range(Q.shape[0]):
            first = order0[i, :j0]
            mask = np.isin(a, first)
            if not mask.any():
                continue
            best = np.where(mask)[0][np.argmax(S[i, mask])]
            xb = X[best]
            # standardise both keys over cells so that the weight is in comparable units
            k1 = (base[i] - base[i].mean()) / base[i].std()
            mu2 = M @ xb; sg2 = np.sqrt(np.einsum('i,cij,j->c', xb, Sig, xb))
            k2 = mu2 + 3 * sg2; k2 = (k2 - k2.mean()) / k2.std()
            key = k1 + wgt * k2
            key[first] = np.inf
            od = np.argsort(-key)
            od = np.concatenate([first, od[j0:]])
            rows = np.cumsum(n_c[od]); rec = np.cumsum(Nc[i, od]) / k
            for bi, b in enumerate(budgets):
                j = (rows <= b * N).sum()
                recs[bi] += rec[j - 1] if j > 0 else 0.0
        out[wgt] = recs / Q.shape[0]
    return out
print("--- steering by the best found row after 2 cells (OOD): recall@1/2/5% rows by weight on the found-row key")
for wgt, r in steer(Qo, So, Nco, mu, sig).items():
    print(f"   weight {wgt:3.1f}: {r[0]:.3f} {r[1]:.3f} {r[2]:.3f}")
