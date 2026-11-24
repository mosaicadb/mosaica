"""Referee's numerical attacks on Propositions 1.1, 1.3, 1.4, Conjecture 1.5 (parts 2 and 3), Lemma 4.1 and
Proposition 4.2 of proposal 05. Small numpy / scipy; synthetic inputs only.
"""
import itertools
import math
import numpy as np
from scipy.optimize import nnls
from scipy.special import ndtr, ndtri, betainc
from scipy.stats import multivariate_normal

rng = np.random.default_rng(11)


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def phibar(z):
    return ndtr(-np.asarray(z, dtype=float))


# ---- Proposition 1.1 ---------------------------------------------------------------------------------------------
def p11():
    n = 8
    L = rng.normal(size=(n, n)) * (1.0 + np.arange(n)) ** -0.7
    Sig = L @ L.T / n
    q, x, x2 = unit(rng.normal(size=n)), unit(rng.normal(size=n)), unit(rng.normal(size=n))
    q = unit(q + 1.2 * x)                                  # make q and x correlated, as an answer row is
    sq, sx = math.sqrt(q @ Sig @ q), math.sqrt(x @ Sig @ x)
    rho = (q @ Sig @ x) / (sq * sx)
    m = 4_000_000
    r = rng.normal(size=(m, n)) @ np.linalg.cholesky(Sig).T
    s = r @ q / sq                                         # standardised score residual
    z = r @ x / sx
    print(f"P1.1  model K in n = {n}: rho = {rho:.3f}; {m:.0e} residuals")
    worst = 0.0
    for zeta in (1.0, 2.0, 3.0):
        for zc in (0.0, 1.0, 2.0, 3.0):
            sel = np.abs(z - zc) < 0.02
            emp = (s[sel] >= zeta).mean()
            th = float(phibar((zeta - rho * zc) / math.sqrt(1 - rho * rho)))
            se = math.sqrt(max(th * (1 - th), 1e-12) / sel.sum())
            worst = max(worst, abs(emp - th) / se)
            if zeta == 2.0:
                print(f"      zeta = {zeta}, z = {zc}: empirical {emp:.4f}, formula {th:.4f}, static {float(phibar(zeta)):.4f}")
    print(f"      largest |empirical - formula| over 12 cells, in standard errors: {worst:.1f}")
    # several found rows: conditional variance = min_a sigma_c(q - sum a_i x_i)^2
    Xf = np.stack([x, x2])
    Gm = Xf @ Sig @ Xf.T
    a = np.linalg.solve(Gm, Xf @ Sig @ q)
    v_formula = (q - a @ Xf) @ Sig @ (q - a @ Xf)
    A = np.stack([r @ x, r @ x2], axis=1)
    coef, *_ = np.linalg.lstsq(A, r @ q, rcond=None)
    v_emp = np.var(r @ q - A @ coef)
    print(f"      two found rows: residual variance {v_emp:.5f}, formula min_a sigma_c(q - sum a x)^2 = {v_formula:.5f}")
    # the "what it buys" line: the rows NOT named keep the static chance Phibar(zeta) in the proposal's G_c.
    # In model K they are the rows with z below the list's cut z*, whose chance is P(S >= zeta | z < z*).
    print("      the unnamed rows of a named unit (proposal: chance Phibar(zeta); model K: P(S >= zeta | z < z*)):")
    for zeta, rh, zs in ((4.0, 0.8, 3.0), (4.0, 0.8, 2.5), (3.0, 0.8, 2.5), (3.0, 0.5, 2.5)):
        cov = [[1, rh], [rh, 1]]
        # P(S >= zeta, z < zs) = P(z < zs) - P(S < zeta, z < zs)
        joint = ndtr(zs) - multivariate_normal(mean=[0, 0], cov=cov).cdf([zeta, zs])
        cond = joint / ndtr(zs)
        print(f"         zeta {zeta}, rho {rh}, z* {zs}: Phibar(zeta) = {float(phibar(zeta)):.3e}, true {cond:.3e}, "
              f"ratio {float(phibar(zeta)) / cond:.2f}")


# ---- Proposition 1.3 ---------------------------------------------------------------------------------------------
def cap(c, D):
    """Share of the D-sphere (in R^(D+1)) with cosine at least c to a fixed point, 0 < c < 1."""
    return 0.5 * betainc(D / 2.0, 0.5, 1 - c * c)


def p13():
    print("P1.3  (a) the variance of cos(phi) for independent uniform directions of a D-dimensional tangent space")
    for D in (3, 8, 20):
        u = unit(rng.normal(size=(400_000, D))); w = unit(rng.normal(size=(400_000, D)))
        print(f"      D = {D}: measured {np.var((u * w).sum(1)):.5f};  1/D = {1 / D:.5f};  the proposal's 1/(D - 1) = {1 / (D - 1):.5f}")
    print("      (b) rank of one answer row among another's neighbours, uniform rows on the D-sphere, k = 10")
    for D, N in ((8, 300_000), (16, 300_000)):
        X = unit(rng.normal(size=(N, D + 1))).astype(np.float32)
        Q = unit(rng.normal(size=(60, D + 1))).astype(np.float32)
        S = Q @ X.T
        top = np.argsort(-S, axis=1)[:, :10]
        tau = np.take_along_axis(S, top, axis=1).min(1)
        ranks, pc = [], []
        for i in range(60):
            A = X[top[i]]
            Sx = A @ X.T
            for a_, b_ in itertools.permutations(range(10), 2):
                ranks.append((Sx[a_] > Sx[a_, top[i][b_]]).sum() - 1)
                pc.append(float(A[a_] @ A[b_]))
        t = float(tau.mean())
        lead = 10 * (1 + t * t) ** (D / 2) / t
        exact_tau2 = N * cap(t * t, D)
        exact_pc = N * cap(float(np.mean(pc)), D)
        print(f"      D = {D}, N = {N}: tau_k = {t:.3f}, tau_k^2 = {t * t:.3f}, mean pair cosine {np.mean(pc):.3f}; "
              f"rank: median {np.median(ranks):.0f}, mean {np.mean(ranks):.0f}; the proposal's k(1+tau^2)^(D/2)/tau = {lead:.0f}; "
              f"exact cap count at cosine tau^2 = {exact_tau2:.0f}, at the measured mean pair cosine = {exact_pc:.0f}")


# ---- Proposition 1.4 ---------------------------------------------------------------------------------------------
def p14():
    n, N, k, Jl = 16, 6000, 10, 16
    viol = lit = tot = 0
    worst = np.inf
    for trial in range(40):
        cen = rng.normal(size=(30, n))
        X = unit(cen[rng.integers(30, size=N)] + 0.6 * rng.normal(size=(N, n)))
        q = unit(X[rng.integers(N)] + 0.4 * rng.normal(size=n))
        s = X @ q
        found = np.argsort(-s)[:k]
        a, _ = nnls(X[found].T, q)
        res = np.linalg.norm(q - a @ X[found])
        Sx = X[found] @ X.T
        Sx[np.arange(k), found] = -2
        order = np.argsort(-Sx, axis=1)
        rim = Sx[np.arange(k), order[:, Jl - 1]]
        listed = set(order[:, :Jl].ravel().tolist())
        bound = a @ rim + res
        out = np.array([y for y in range(N) if y not in listed])
        gap = bound - s[out]
        isfound = np.isin(out, found)
        tot += (~isfound).sum()
        viol += (gap[~isfound] < -1e-9).sum()
        lit += (gap[isfound] < -1e-9).sum()        # a found row is outside its own list: the literal statement
        worst = min(worst, gap[~isfound].min())
    print(f"P1.4  40 instances, n = {n}, N = {N}, J = {Jl}: rows outside every list and not themselves found: {tot}; "
          f"violations of the bound among them {viol} (least slack {worst:+.4f}); violations among found rows that "
          f"lie outside every list, which the statement as worded also covers: {lit}")


# ---- Conjecture 1.5, parts 2 and 3 --------------------------------------------------------------------------------
def c15():
    print("C1.5  part 2. R1 against 1 - (1 - R)^h and against h R, exact:")
    print("      two units hold the clump, B = 1, the first static unit is one of them with chance 1/2 each: "
          f"R = 0.5, R1 = 1.0, 1 - (1 - R)^2 = 0.75, h R = 1.0")
    print("      independent units reached with chances 0.9 and 0.1: "
          f"R = 0.5, R1 = {1 - 0.1 * 0.9:.2f}, 1 - (1 - R)^2 = 0.75")
    bad = worse = 0
    trials = 20000
    for _ in range(trials):
        h = int(rng.integers(2, 5))
        p = rng.dirichlet(np.ones(2 ** h) * 0.5)             # any joint law of the h events "unit j is reached"
        ev = np.array(list(itertools.product((0, 1), repeat=h)))
        R = (p @ ev).mean()
        R1 = p @ (ev.max(1))
        bad += R1 > 1 - (1 - R) ** h + 1e-12
        worse += R1 > min(1.0, h * R) + 1e-12
    print(f"      {trials} random joint laws, h = 2..4: R1 > 1 - (1 - R)^h in {bad}; R1 > min(1, h R) in {worse}")
    print("      part 3. beam K Phibar(z_T sqrt(th) - z sqrt(1 - th)) with z = z_eps against z = z_(eps,h); th = 0.45, eps = 0.1")
    th, eps = 0.45, 0.1
    for zT in (4.26,):
        base = phibar(zT * math.sqrt(th) - ndtri(1 - eps) * math.sqrt(1 - th))
        for h in (2, 3):
            b = phibar(zT * math.sqrt(th) - ndtri(1 - eps ** (1 / h)) * math.sqrt(1 - th))
            print(f"         z_T = {zT}, h = {h}: {float(base / b):.2f} times fewer parents (the proposal: 4.5 and 10.7)")
    print("      the same ratio as N grows (k = 10), and its local exponent d ln(ratio) / d ln N:")
    prev = None
    for e in (5, 7, 9, 11, 13, 15, 20, 30):
        N = 10.0 ** e
        zT = -ndtri(10 / N)
        out = []
        for h in (2, 3):
            base = phibar(zT * math.sqrt(th) - ndtri(1 - eps) * math.sqrt(1 - th))
            b = phibar(zT * math.sqrt(th) - ndtri(1 - eps ** (1 / h)) * math.sqrt(1 - th))
            out.append(float(base / b))
        if prev:
            ex = [math.log(o / p_) / math.log(N / prev[0]) for o, p_ in zip(out, prev[1])]
            print(f"         N = 1e{e}: h = 2: {out[0]:6.2f}, h = 3: {out[1]:7.2f};  local exponents {ex[0]:.3f}, {ex[1]:.3f}")
        else:
            print(f"         N = 1e{e}: h = 2: {out[0]:6.2f}, h = 3: {out[1]:7.2f}")
        prev = (N, out)


# ---- Lemma 4.1 ---------------------------------------------------------------------------------------------------
def proj_cone_norm(G, q):
    """Norm of the projection of q on the cone {w : G w >= 0}: the largest q.w over the cone's unit vectors, or 0."""
    lam, _ = nnls(G.T, -q, maxiter=2000)
    return float(np.linalg.norm(q + G.T @ lam))


def l41():
    inst = disconnected = 0
    sizes = []
    for n in (3, 6, 12):
        for trial in range(40):
            K = 24
            mh = unit(rng.normal(size=(K, n)))
            q = unit(rng.normal(size=n))
            t = float(rng.uniform(0.2, 0.9))
            cones = [np.array([mh[c] - mh[j] for j in range(K) if j != c]) for c in range(K)]
            meets = [c for c in range(K) if proj_cone_norm(cones[c], q) >= t - 1e-9]
            if len(meets) < 2:
                continue
            parent = {c: c for c in meets}

            def find(c):
                while parent[c] != c:
                    c = parent[c]
                return c

            for c, d in itertools.combinations(meets, 2):
                if proj_cone_norm(np.vstack([cones[c], cones[d]]), q) >= t - 1e-9:
                    parent[find(c)] = find(d)
            inst += 1
            sizes.append(len(meets))
            disconnected += len({find(c) for c in meets}) > 1
    print(f"L4.1  {inst} instances (n = 3, 6, 12; 24 centres; t in [0.2, 0.9]); cells meeting the cap: mean {np.mean(sizes):.1f}; "
          f"instances whose cells meeting the cap do NOT form a connected graph: {disconnected}")


# ---- Proposition 4.2 ---------------------------------------------------------------------------------------------
def p42():
    n, N, K, Jn = 12, 3000, 10, 8
    X = unit(rng.normal(size=(K, n))[rng.integers(K, size=N)] + 0.7 * rng.normal(size=(N, n)))
    cent = X[rng.choice(N, K, replace=False)]
    for _ in range(10):
        a = np.argmax(X @ cent.T, 1)
        cent = np.array([unit(X[a == c].sum(0)) if (a == c).any() else cent[c] for c in range(K)])
    a = np.argmax(X @ cent.T, 1)
    S = X @ X.T
    np.fill_diagonal(S, -2)
    nb = np.argsort(-S, axis=1)[:, :Jn]
    W = np.zeros((K, K))
    for c in range(K):
        idx = np.where(a == c)[0]
        W[c] = np.bincount(a[nb[idx]].ravel(), minlength=K) / (len(idx) * Jn)
    worst = 0.0
    for eps in (0.01, 0.03, 0.1):
        for c in range(K):
            idx = np.where(a == c)[0]
            keep = (W[c] >= eps); keep[c] = True
            lhs = np.mean([np.mean(~keep[a[nb[x]]]) for x in idx])
            rhs = W[c][~keep].sum()
            worst = max(worst, abs(lhs - rhs))
    print(f"P4.2  exact W on {N} rows, {K} clusters, J = {Jn}: largest |share outside the frontier - pruned flow| = {worst:.1e}")


if __name__ == "__main__":
    p11(); p13(); p14(); c15(); l41(); p42()
