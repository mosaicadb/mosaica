# Check 4: what the reductions cost at the key (Part II, annulus bound only), on synthetic data.
# MIPS: native two-scalar bound (key and norm per row) against the Bachrach lift (one key, unit rows in n+1 dims).
# L2:   native triangle bound (key = |r|) against the lift (x, -|x|^2/2) -> unit rows in n+2 dims.
import numpy as np, sys
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
n, K, N, NQ = 64, 96, 30000, 50
sig = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4       # log-sd of the row norms

def kmeans(X, K, it=8, sph=False):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(it):
        if sph: lab = np.argmax(X @ (C/np.linalg.norm(C, axis=1, keepdims=True)).T, 1)
        else:
            d = (X*X).sum(1)[:, None] - 2*X@C.T + (C*C).sum(1)[None]; lab = np.argmin(d, 1)
        for k in range(K):
            if (lab == k).any(): C[k] = X[lab == k].mean(0)
    return C, lab

ROT = np.linalg.qr(rng.normal(size=(n, n)))[0]
lam = np.arange(1, n+1)**-1.0; lam /= lam.sum()
COMMON = rng.normal(size=n); COMMON /= np.linalg.norm(COMMON)
CENT = rng.normal(size=(K, n)); CENT /= np.linalg.norm(CENT, axis=1, keepdims=True); CENT *= 0.8
def gen(M):
    lab = rng.integers(0, K, M)
    x = 0.9*COMMON + CENT[lab] + (rng.normal(size=(M, n))*np.sqrt(lam)*0.55) @ ROT.T
    return x/np.linalg.norm(x, axis=1, keepdims=True)
dirs = gen(N); norms = np.exp(sig*rng.normal(size=N)); X = dirs*norms[:, None]
Q = gen(NQ)

def annulus_unit(Xu, Qu, lab, C, scale=1.0):
    mh = C/np.linalg.norm(C, axis=1, keepdims=True)
    key = np.einsum('ij,ij->i', Xu, mh[lab])
    out = []
    for q in Qu:
        qm = mh@q; sq = np.sqrt(np.maximum(q@q - qm**2, 0))
        out.append(scale*(qm[lab]*key + sq[lab]*np.sqrt(np.maximum(1 - key**2, 0))))
    return np.array(out)

# ---- MIPS
S = Q @ X.T
# native: spherical k-means on directions, key = x.mhat, norm stored
C, lab = kmeans(dirs, K, sph=True); mh = C/np.linalg.norm(C, axis=1, keepdims=True)
key = np.einsum('ij,ij->i', X, mh[lab])
Unat = np.array([ (mh@q)[lab]*key + np.sqrt(np.maximum(1 - (mh@q)**2, 0))[lab]*np.sqrt(np.maximum(norms**2 - key**2, 0)) for q in Q])
# norm-only bound (LEMP style): |q||x|
Unorm = np.tile(norms, (NQ, 1))
# lifted
Phi = norms.max()*(1 + 1e-9)
XL = np.concatenate([X, np.sqrt(Phi**2 - norms**2)[:, None]], 1)/Phi
QL = np.concatenate([Q, np.zeros((NQ, 1))], 1)
CL, labL = kmeans(XL, K, sph=True)
Ulift = annulus_unit(XL, QL, labL, CL, scale=Phi)
assert (S <= Unat + 1e-9).all() and (S <= Ulift + 1e-9).all()
print("MIPS, log-sd of norms %.2f: rows not certified out by the key alone (share of N)" % sig)
print(" answer   norm only   native (key + norm)   lifted (one key)")
for share in (1e-4, 1e-3, 1e-2):
    t = np.sort(S, 1)[:, -max(int(round(share*N)), 1)][:, None]
    print("  %5.2f%%   %6.2f%%     %6.2f%%            %6.2f%%" % (100*share, 100*np.mean(Unorm >= t), 100*np.mean(Unat >= t), 100*np.mean(Ulift >= t)))

# ---- L2 on the same rows (norms vary), queries are held-out rows with their own norms
Q2 = Q*np.exp(sig*rng.normal(size=NQ))[:, None]
S2 = Q2 @ X.T - 0.5*(norms**2)[None]
C2, lab2 = kmeans(X, K)
r = X - C2[lab2]; rn = np.linalg.norm(r, axis=1)
Dn = np.linalg.norm(Q2[:, None, :] - C2[None], axis=2)          # |q - m_c|
sm = Q2 @ C2.T - 0.5*(C2*C2).sum(1)[None]
Unat2 = sm[:, lab2] - 0.5*rn[None]**2 + Dn[:, lab2]*rn[None]
XP = np.concatenate([X, -0.5*(norms**2)[:, None]], 1)
pn = np.linalg.norm(XP, axis=1); Phi2 = pn.max()*(1 + 1e-9)
XL2 = np.concatenate([XP, np.sqrt(Phi2**2 - pn**2)[:, None]], 1)/Phi2
QL2 = np.concatenate([Q2, np.ones((NQ, 1)), np.zeros((NQ, 1))], 1)
CL2, labL2 = kmeans(XL2, K, sph=True)
Ulift2 = annulus_unit(XL2, QL2, labL2, CL2, scale=Phi2)
assert (S2 <= Unat2 + 1e-9).all() and (S2 <= Ulift2 + 1e-9).all()
print("L2 on the same rows: rows not certified out by the key alone")
print(" answer   native (key = |r|)   lifted (one key, n+2 dims)")
for share in (1e-4, 1e-3, 1e-2):
    t = np.sort(S2, 1)[:, -max(int(round(share*N)), 1)][:, None]
    print("  %5.2f%%   %6.2f%%             %6.2f%%" % (100*share, 100*np.mean(Unat2 >= t), 100*np.mean(Ulift2 >= t)))
