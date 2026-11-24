# Check 2: effect size of the sharp Part II bounds on synthetic "cone" data (no real data in this container).
# Rows not certified out (upper bound >= t), in-distribution queries, anchor = nearest centre direction.
import numpy as np, sys
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
n, K, N, NQ = 96, 128, 48000, 60
cone = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0     # strength of the common direction
spread = float(sys.argv[3]) if len(sys.argv) > 3 else 0.55  # within-cluster noise scale

def gen(M, lab=None):
    lam = (np.arange(1, n+1) ** -1.0); lam = lam/lam.sum()
    if lab is None: lab = rng.integers(0, K, size=M)
    noise = rng.normal(size=(M, n)) * np.sqrt(lam) * spread * np.sqrt(n) / np.sqrt(n)
    noise = noise @ ROT.T
    x = COMMON*cone + CENT[lab] + noise
    return x / np.linalg.norm(x, axis=1, keepdims=True)

ROT = np.linalg.qr(rng.normal(size=(n, n)))[0]
COMMON = rng.normal(size=n); COMMON /= np.linalg.norm(COMMON)
CENT = rng.normal(size=(K, n)); CENT /= np.linalg.norm(CENT, axis=1, keepdims=True); CENT *= float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
X = gen(N); Q = gen(NQ)

# spherical k-means, a few Lloyd steps
C = X[rng.choice(N, K, replace=False)].copy()
for it in range(8):
    lab = np.argmax(X @ C.T, axis=1)
    for k in range(K):
        m = X[lab == k]
        if len(m): C[k] = m.mean(0)
    Cn = C / np.linalg.norm(C, axis=1, keepdims=True)
    lab = np.argmax(X @ Cn.T, axis=1)
    C = np.array([X[lab == k].mean(0) if (lab == k).any() else C[k] for k in range(K)])
mn = np.linalg.norm(C, axis=1); Mh = C / mn[:, None]
lab = np.argmax(X @ Mh.T, axis=1)
C = np.array([X[lab == k].mean(0) if (lab == k).any() else C[k] for k in range(K)])
mn = np.linalg.norm(C, axis=1); Mh = C / mn[:, None]
key = np.einsum('ij,ij->i', X, Mh[lab])
AX = X @ Mh.T                       # anchor . row, anchors = centre directions
hi = np.full((K, K), -np.inf); lo = np.full((K, K), np.inf)
for c in range(K):
    sel = lab == c
    if sel.any():
        hi[:, c] = AX[sel].max(0); lo[:, c] = AX[sel].min(0)
PM = Mh @ Mh.T
print("mean pairwise cosine %.3f  rms residual %.3f  mean |m| %.3f  mean hi(a,c), a!=c %.3f" % (
    float(np.mean(X[:2000] @ X[2000:4000].T)), float(np.sqrt(np.mean(1 - mn[lab]**2))), mn.mean(),
    float(np.mean(hi[~np.eye(K, dtype=bool)]))))

R = 1.0
res = {}
for share in (1e-4, 1e-3, 1e-2):
    acc = np.zeros(8)
    for qi in range(NQ):
        q = Q[qi]; s = X @ q
        t = np.sort(s)[-max(int(round(share*N)), 1)]
        a_idx = int(np.argmax(Mh @ q)); beta = float(Mh[a_idx] @ q); rho = np.sqrt(max(1 - beta*beta, 0))
        qmh = Mh @ q                                   # q . mhat_c
        sq = np.sqrt(np.maximum(1 - qmh**2, 0))
        c0 = PM[a_idx]; s0 = np.sqrt(np.maximum(1 - c0**2, 1e-30))
        b = (beta - c0*qmh) / s0
        qrest = np.sqrt(np.maximum(1 - qmh**2 - b**2, 0))
        rm = qmh - beta*c0; rp = np.sqrt(np.maximum(rho*rho - rm**2, 0))
        H, L = hi[a_idx], lo[a_idx]
        # cluster cuts
        bh = np.maximum(beta*L, beta*H)
        cut_built = bh + rho*R
        ustar = beta*R/np.hypot(beta, rho)
        uu = np.clip(ustar, np.maximum(L, -R), np.minimum(H, R))
        cut_sharp = beta*uu + rho*np.sqrt(np.maximum(R*R - uu*uu, 0))
        # per-row key bounds
        a = key; c = lab
        w2 = np.maximum(R*R - a*a, 0); w = np.sqrt(w2)
        u1 = qmh[c]*a + sq[c]*w
        u2 = bh[c] + rm[c]*a + rp[c]*w
        tl = np.maximum((L[c] - c0[c]*a)/s0[c], -w); th = np.minimum((H[c] - c0[c]*a)/s0[c], w)
        den = np.hypot(b[c], qrest[c]); ts = np.where(den > 0, b[c]*w/np.maximum(den, 1e-30), 0.0)
        tt = np.minimum(np.maximum(ts, tl), th)
        us = qmh[c]*a + b[c]*tt + qrest[c]*np.sqrt(np.maximum(w2 - tt*tt, 0))
        us = np.where(s0[c] < 1e-6, u1, us)   # anchor = own centre: the table adds nothing to the key
        bad1 = (s > us + 1e-9); bad2 = (us > np.minimum(u1, u2) + 1e-9)
        assert not bad1.any(), (bad1.sum(), s0[c][bad1][:5])
        assert not bad2.any(), (bad2.sum(), s0[c][bad2][:5], (us-np.minimum(u1,u2))[bad2][:5])
        nonmatch = s < t
        cmax = np.array([s[lab == k].max() if (lab == k).any() else -9 for k in range(K)])
        acc[0] += np.mean((u1 >= t) & nonmatch)
        acc[1] += np.mean((cut_built[c] >= t) & (np.minimum(u1, u2) >= t) & nonmatch)
        acc[2] += np.mean((cut_sharp[c] >= t) & (us >= t) & nonmatch)
        acc[3] += np.mean((cmax[c] >= t) & nonmatch)
        acc[4] += np.mean(cut_built >= t); acc[5] += np.mean(cut_sharp >= t)
        # the built form with a few values of beta per (query, cluster): beta0, the cut-optimal beta*, and their midpoint
        Hc = np.clip(H, -0.999999, 0.999999)
        bstar = np.where((ustar > H) & (H > 0), np.maximum(beta - rho*Hc/np.sqrt(1 - Hc*Hc), 0.0), beta)
        ubest = np.minimum(u1, u2)
        for bb in (bstar, 0.5*(bstar + beta)):
            rmb = qmh - bb*c0; rpb = np.sqrt(np.maximum(rho*rho + (beta - bb)**2 - rmb**2, 0))
            u2b = np.maximum(bb*L, bb*H)[c] + rmb[c]*a + rpb[c]*w
            assert (s <= u2b + 1e-9).all()
            ubest = np.minimum(ubest, u2b)
            if bb is bstar: acc[6] += np.mean((cut_sharp[c] >= t) & (ubest >= t) & nonmatch)
        acc[7] += np.mean((cut_sharp[c] >= t) & (ubest >= t) & nonmatch)
    res[share] = acc / NQ
print("answer   range-only  built(cut+U1,U2)  sharp   oracle-extremes | clusters not skipped: built  sharp | built form with beta in {b0,b*}: , {b0,b*,mid}:")
for share, a in res.items():
    print("%7.2f%%   %6.2f%%     %6.2f%%        %6.2f%%  %6.2f%%        |        %5.1f%%  %5.1f%%" % (
        100*share, 100*a[0], 100*a[1], 100*a[2], 100*a[3], 100*a[4], 100*a[5]) + "   | %6.2f%%  %6.2f%%" % (100*a[6], 100*a[7]))
