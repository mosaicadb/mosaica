# Check 3: the key lemma in the Lorentz frame of a centre (hyperbolic), the L2 form, and the KL (Bregman) form.
import numpy as np
rng = np.random.default_rng(3)
def ldot(a, b): return -a[..., 0]*b[..., 0] + np.sum(a[..., 1:]*b[..., 1:], axis=-1)
def hyp(v):  # tangent vector at the origin -> point on the hyperboloid
    r = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.concatenate([np.cosh(r), np.sinh(r)*v/np.maximum(r, 1e-300)], axis=-1)
def boost_to_origin(m, x):  # the boost taking m to e0, applied to x
    x0 = m[0]*x[..., 0] - x[..., 1:]@m[1:]
    xs = x[..., 1:] + ((x[..., 1:]@m[1:])/(m[0]+1) - x[..., 0])[..., None]*m[1:]
    return np.concatenate([x0[..., None], xs], axis=-1)
n = 8; bad = 0; tot = 0; maxerr = 0; conc = 0
for trial in range(300):
    m = hyp(rng.normal(size=n)*rng.uniform(0.2, 2.5)/np.sqrt(n))
    # cluster: points near m (boost of points near the origin by the inverse boost = boost with -m spatial)
    loc = hyp(rng.normal(size=(50, n))*0.4/np.sqrt(n))
    minv = m.copy(); minv[1:] *= -1
    X = boost_to_origin(minv, loc)
    q = hyp(rng.normal(size=n)*rng.uniform(0.2, 3.0)/np.sqrt(n))
    p = hyp(rng.normal(size=n)*rng.uniform(0.2, 2.5)/np.sqrt(n))   # an anchor point
    maxerr = max(maxerr, np.abs(ldot(X, X) + 1).max())
    Xc, qc, pc = boost_to_origin(m, X), boost_to_origin(m, q), boost_to_origin(m, p)
    maxerr = max(maxerr, np.abs(ldot(Xc, qc[None]) - ldot(X, q[None])).max())   # the boost preserves the form
    s = ldot(X, q[None])              # score: larger = nearer; d = arccosh(-s)
    a = Xc[:, 0]                      # the key: cosh d(x, m)
    nq = np.linalg.norm(qc[1:])
    U1 = -qc[0]*a + nq*np.sqrt(np.maximum(a*a - 1, 0)); L1 = -qc[0]*a - nq*np.sqrt(np.maximum(a*a - 1, 0))
    # table: extremes of cosh d(p, x) over the cluster
    cp = -ldot(X, p[None]); lo, hi = cp.min(), cp.max()
    npn = np.linalg.norm(pc[1:]); pt = pc[1:]/npn
    b = qc[1:]@pt; qrest = np.sqrt(max(nq*nq - b*b, 0))
    w = np.sqrt(np.maximum(a*a - 1, 0))
    tl = np.maximum((pc[0]*a - hi)/npn, -w); th = np.minimum((pc[0]*a - lo)/npn, w)
    ts = b*w/max(np.hypot(b, qrest), 1e-300); tt = np.minimum(np.maximum(ts, tl), th)
    Us = -qc[0]*a + b*tt + qrest*np.sqrt(np.maximum(a*a - 1 - tt*tt, 0))
    tot += len(a); bad += int((s > U1 + 1e-9).sum() + (s < L1 - 1e-9).sum() + (s > Us + 1e-9).sum() + (Us > U1 + 1e-9).sum())
    # concavity of the sharp bound in the key
    A = np.linspace(1.0005, 6, 300); W = np.sqrt(A*A - 1)
    TL = np.maximum((pc[0]*A - hi)/npn, -W); TH = np.minimum((pc[0]*A - lo)/npn, W)
    ok = TL <= TH
    TT = np.minimum(np.maximum(b*W/max(np.hypot(b, qrest), 1e-300), TL), TH)
    V = -qc[0]*A + b*TT + qrest*np.sqrt(np.maximum(A*A - 1 - TT*TT, 0))
    idx = np.where(ok)[0]
    if len(idx) > 3 and idx[-1]-idx[0]+1 == len(idx):
        v = V[idx]; d2 = v[2:] - 2*v[1:-1] + v[:-2]
        conc += int(d2.max() > 1e-8)
print("hyperbolic: rows", tot, "violations", bad, "max identity error %.1e" % maxerr, "concavity violations", conc)

# L2: s = q.x - |x|^2/2 = s(q,m) + D.r - |r|^2/2, key a = |r|^2/2
bad = 0
for trial in range(300):
    n = 10; m = rng.normal(size=n); X = m + rng.normal(size=(50, n))*rng.uniform(0.1, 2); q = rng.normal(size=n)*2
    s = X@q - 0.5*np.sum(X*X, 1); D = q - m; r = X - m; a = 0.5*np.sum(r*r, 1)
    sm = q@m - 0.5*m@m
    U = sm - a + np.linalg.norm(D)*np.sqrt(2*a); L = sm - a - np.linalg.norm(D)*np.sqrt(2*a)
    bad += int((s > U + 1e-9).sum() + (s < L - 1e-9).sum())
print("L2 key bound violations", bad)

# KL: s = -KL(x||q) = -KL(m||q) + <log q - log m, r> - KL(x||m); |<D*, r>| <= osc(D*)/2 * sqrt(2 KL(x||m))
bad = 0; iderr = 0
def kl(a, b): return np.sum(a*np.log(a/b), axis=-1)
for trial in range(300):
    n = 12; base = rng.dirichlet(np.ones(n)*3)
    X = np.array([rng.dirichlet(base*rng.uniform(20, 200)) for _ in range(50)]); X = np.maximum(X, 1e-12); X /= X.sum(1, keepdims=True)
    m = X.mean(0); q = rng.dirichlet(np.ones(n)*2); q = np.maximum(q, 1e-9); q /= q.sum()
    Dst = np.log(q) - np.log(m); r = X - m; nu = kl(X, m[None])
    s = -kl(X, q[None]); ident = -kl(m, q) + r@Dst - nu
    iderr = max(iderr, np.abs(s - ident).max())
    osc = Dst.max() - Dst.min()
    U = -kl(m, q) - nu + 0.5*osc*np.sqrt(2*nu); L = -kl(m, q) - nu - 0.5*osc*np.sqrt(2*nu)
    bad += int((s > U + 1e-9).sum() + (s < L - 1e-9).sum())
print("KL: three-point identity error %.1e, key bound violations" % iderr, bad)
