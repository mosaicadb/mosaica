"""Sharp moment bounds on a tail (Chebyshev-Markov-Stieltjes) and the Christoffel kernel.

For a law with moments up to 2p, sup P(X >= z) over all laws with those moments is the sum of the weights, at
nodes >= z, of the (p+1)-point Gauss-Radau rule with a prescribed node z.  p = 1 is Cantelli.
K_m(z,z) = sum_{j<=m} P_j(z)^2 (orthonormal polynomials) is the reciprocal of the largest mass a law with the
first 2m moments can put at z; (K_m(z,z)-1)/n_c is the squared signal-to-noise ratio for detecting one planted
row at z from the first m empirical moments of n_c rows.
numpy only.
"""
import math
import numpy as np

np.set_printoptions(linewidth=200)


def jacobi_from_discrete(x, w, deg):
    """Stieltjes procedure: recurrence coefficients alpha_0..alpha_deg, b_1..b_deg (off-diagonals) of the
    orthonormal polynomials of the discrete measure (x, w), and the polynomials at the nodes."""
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    w = w / w.sum()
    P = np.zeros((deg + 2, x.size))
    P[0] = 1.0
    alpha = np.zeros(deg + 1)
    b = np.zeros(deg + 2)
    for k in range(deg + 1):
        alpha[k] = np.sum(w * x * P[k] ** 2)
        v = (x - alpha[k]) * P[k] - (b[k] * P[k - 1] if k > 0 else 0.0)
        # re-orthogonalise once
        for j in range(k + 1):
            v -= np.sum(w * v * P[j]) * P[j]
        b[k + 1] = math.sqrt(np.sum(w * v * v))
        if k + 1 <= deg + 1:
            P[k + 1] = v / b[k + 1]
    return alpha, b  # b[1..deg+1]


def orthonormal_at(alpha, b, z, deg):
    p = np.zeros(deg + 1)
    p[0] = 1.0
    if deg >= 1:
        p[1] = (z - alpha[0]) * p[0] / b[1]
    for k in range(1, deg):
        p[k + 1] = ((z - alpha[k]) * p[k] - b[k] * p[k - 1]) / b[k + 1]
    return p


def radau(alpha, b, p, z):
    """(p+1)-point rule exact to degree 2p with a node at z. Returns nodes, weights."""
    J = np.diag(alpha[:p]) + np.diag(b[1:p], 1) + np.diag(b[1:p], -1)
    rhs = np.zeros(p)
    rhs[-1] = b[p] ** 2
    delta = np.linalg.solve(J - z * np.eye(p), rhs)
    a_tilde = z + delta[-1]
    Jr = np.zeros((p + 1, p + 1))
    Jr[:p, :p] = J
    Jr[p, p] = a_tilde
    Jr[p - 1, p] = Jr[p, p - 1] = b[p]
    ev, V = np.linalg.eigh(Jr)
    return ev, V[0] ** 2


def sup_tail(alpha, b, p, z):
    nodes, wts = radau(alpha, b, p, z)
    tol = 1e-7 * max(1.0, abs(z))
    return wts[nodes >= z - tol].sum(), wts[nodes > z + tol].sum()


def phibar(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


# ---------------------------------------------------------------- laws, each standardised (mean 0, variance 1)
def law_gauss():
    x, w = np.polynomial.hermite_e.hermegauss(120)
    return x, w / w.sum(), lambda z: phibar(z)


def law_laplace():
    # density (1/sqrt2) exp(-sqrt2 |x|): unit variance
    y, w = np.polynomial.laguerre.laggauss(150)
    x = np.concatenate([-y[::-1], y]) / math.sqrt(2)
    ww = np.concatenate([w[::-1], w])
    return x, ww / ww.sum(), lambda z: 0.5 * math.exp(-math.sqrt(2) * z)


def law_scalemix(cv):
    # X = R Z, ln R ~ N(m, s2), E R^2 = 1: the radial mixture with a log-normal radius of coefficient of variation cv
    s2 = math.log(1 + cv * cv)
    m = -s2  # E R^2 = exp(2m + 2 s2) = 1
    g, gw = np.polynomial.hermite_e.hermegauss(80)
    r = np.exp(m + math.sqrt(s2) * g)
    rw = gw / gw.sum()
    z, zw = np.polynomial.hermite_e.hermegauss(120)
    zw = zw / zw.sum()
    x = np.outer(r, z).ravel()
    w = np.outer(rw, zw).ravel()
    return x, w, lambda t: float(np.sum(rw * np.array([phibar(t / ri) for ri in r])))


def law_two(pi2, shift, s2):
    # mixture (1-pi2) N(0,1) + pi2 N(shift, s2^2), then standardised: a cluster with one sub-cluster towards q
    mu = pi2 * shift
    var = (1 - pi2) * 1 + pi2 * (s2 * s2 + shift * shift) - mu * mu
    sd = math.sqrt(var)
    z, zw = np.polynomial.hermite_e.hermegauss(120)
    zw = zw / zw.sum()
    x = np.concatenate([(z - mu) / sd, (shift + s2 * z - mu) / sd])
    w = np.concatenate([(1 - pi2) * zw, pi2 * zw])
    def tail(t):
        u = t * sd + mu
        return (1 - pi2) * phibar(u) + pi2 * phibar((u - shift) / s2)
    return x, w, tail


laws = {
    "normal": law_gauss(),
    "Laplace (exponential tails)": law_laplace(),
    "radial mixture, cv 0.15": law_scalemix(0.15),
    "radial mixture, cv 0.30": law_scalemix(0.30),
    "skewed: 5% sub-cluster at +2.5": law_two(0.05, 2.5, 0.7),
}

PS = [1, 2, 3, 4, 6, 8]
ZS = [2.0, 3.0, 3.5, 4.0, 4.5, 5.0]

for name, (x, w, tail) in laws.items():
    alpha, b = jacobi_from_discrete(x, w, 18)
    m = [float(np.sum(w * x ** j)) for j in (3, 4, 6, 8)]
    print(f"\n=== {name}:  m3 {m[0]:.3f}  m4 {m[1]:.3f}  m6 {m[2]:.2f}  m8 {m[3]:.1f}")
    print("  sharp sup P(X >= z) from 2p moments (p=1 is Cantelli); last column the law's own tail")
    print("   z   " + "".join(f"  2p={2*p:<2d}   " for p in PS) + "   true")
    for z in ZS:
        row = [sup_tail(alpha, b, p, z)[0] for p in PS]
        print(f"  {z:3.1f}  " + "".join(f"{v:9.2e} " for v in row) + f"  {tail(z):9.2e}")
    print("  ratio bound/true")
    for z in ZS:
        row = [sup_tail(alpha, b, p, z)[0] / tail(z) for p in PS]
        print(f"  {z:3.1f}  " + "".join(f"{v:9.1f} " for v in row))
    print("  least z at which n_c * bound < 1 (a sound exclusion from exact moments), n_c = 1000 and 2000")
    for nc in (1000, 2000):
        out = []
        for p in PS:
            lo, hi = 0.5, 60.0
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                if nc * sup_tail(alpha, b, p, mid)[0] < 1:
                    hi = mid
                else:
                    lo = mid
            out.append(hi)
        print(f"   n_c={nc}: " + "  ".join(f"2p={2*p}: {v:5.2f}" for p, v in zip(PS, out)))
    print("  detection SNR of ONE planted row at z from the first m empirical moments, n_c = 1000:"
          " sqrt((K_m(z,z)-1)/n_c)")
    print("   z   " + "".join(f"   m={mm:<2d}  " for mm in (2, 3, 4, 6, 8, 12)))
    for z in (3.0, 4.0, 5.0, 6.0):
        pz = orthonormal_at(alpha, b, z, 12)
        row = [math.sqrt((np.sum(pz[: mm + 1] ** 2) - 1) / 1000) for mm in (2, 3, 4, 6, 8, 12)]
        print(f"  {z:3.1f}  " + "".join(f"{v:8.2f} " for v in row))

# ---------------------------------------------------------------- other exclusion thresholds for a normal law
print("\n=== exclusion thresholds for a normal cluster law, in spreads")
for nc in (1000, 2000):
    dbl = 1.0
    out = []
    for p in range(1, 9):
        dbl *= (2 * p - 1)
        out.append((nc * dbl) ** (1 / (2 * p)))
    print(f" n_c={nc}: Markov of order 2p, (n_c m_2p)^(1/2p):", " ".join(f"{v:.2f}" for v in out),
          f"| Chernoff with the exact mgf sqrt(2 ln n_c) = {math.sqrt(2*math.log(nc)):.2f}")
# expected maximum of n_c normals (numerical)
for nc in (1000, 2000):
    zz = np.linspace(-2, 8, 200001)
    cdf = np.array([1 - phibar(t) for t in zz]) ** nc
    emax = zz[-1] - np.trapezoid(cdf, zz) - 0  # E max = int (1 - F^n) over positive part minus int F^n over negative
    emax = np.trapezoid(1 - cdf[zz >= 0], zz[zz >= 0]) - np.trapezoid(cdf[zz < 0], zz[zz < 0])
    print(f" n_c={nc}: expected largest standardised score of a normal cluster = {emax:.2f}")

# ---------------------------------------------------------------- A2.2's atom under moment classes
print("\n=== largest height at which an atom of mass 1/(4n) fits under the normal law's 2p-th moment, n pooled rows")
for n in (1300, 4000, 9100):
    dbl = 1.0
    out = []
    for p in range(1, 11):
        dbl *= (2 * p - 1)
        out.append(((dbl - 1) * 4 * n) ** (1 / (2 * p)) if dbl > 1 else float('inf'))
    print(f" n={n}: " + " ".join(f"2p={2*p}:{v:.2f}" for p, v in zip(range(1, 11), out)),
          f"| sqrt(2 ln 4n) = {math.sqrt(2*math.log(4*n)):.2f}")

# ---------------------------------------------------------------- Hermite content of the threshold indicator
print("\n=== share of the L2(normal) energy of 1[z >= zeta] - Phibar(zeta) carried by Hermite degrees 1..L")
def energy_share(zeta, Ls):
    # c_j^2 j! = phi(zeta)^2 He_{j-1}(zeta)^2 / j!, computed with the orthonormal recurrence h_j = He_j/sqrt(j!)
    Lmax = max(Ls)
    h = np.zeros(Lmax + 1)
    h[0] = 1.0
    if Lmax >= 1:
        h[1] = zeta
    for j in range(1, Lmax):
        h[j + 1] = (zeta * h[j] - math.sqrt(j) * h[j - 1]) / math.sqrt(j + 1)
    phi = math.exp(-zeta * zeta / 2) / math.sqrt(2 * math.pi)
    e = np.array([phi * phi * h[j - 1] ** 2 / j for j in range(1, Lmax + 1)])
    tot = phibar(zeta) * (1 - phibar(zeta))
    return [e[:L].sum() / tot for L in Ls]
Ls = [2, 4, 6, 8, 12, 16, 24, 32, 64, 128, 256]
print("  zeta  " + " ".join(f"L={L:<4d}" for L in Ls))
for zeta in (2.0, 3.0, 4.0, 5.0, 8.0, 13.9):
    print(f"  {zeta:4.1f}  " + " ".join(f"{v:6.3f}" for v in energy_share(zeta, Ls)))
