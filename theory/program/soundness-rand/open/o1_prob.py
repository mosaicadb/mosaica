"""O1, O2: the two probability bounds, evaluated, and checked by simulation where a simulation can see them.

Model: the direction of y in R^m is uniform on the sphere (CLAIMS.md's model: R_j Haar, y_j = R_j w_j).

(i)  The clamp.  A rise codes the k' positions of a set K at depths between 1 and D.  Every coded entry of the decoded
     vector o has the sign of y_p and 2^-D <= |o_p| <= 1 - 2^-D, so
         cos(phi) >= r_D |y_K| / (sqrt(k') |y|),      r_D = 2^-D / (1 - 2^-D)       (r_1 = 1, r_8 = 1/255)
     and |y_K|^2 / |y|^2 is Beta(k'/2, (m - k')/2).  With a = k'/2, b = (m - k')/2, x = k' (c / r_D)^2:
         Pr[cos(phi) < c] <= I_x(a, b) <= x^a / (a B(a, b)) * max(1, (1 - x)^(b - 1)).
(ii) Small tan.  The decoded vector lies in a fixed set of at most 2^B vectors, B the bits read at the rise.  A cap of
     angular radius theta = atan(tau) on S^(m-1) has measure at most sin(theta)^(m-1) / ((m - 1) cos(theta) W_m),
     W_m = sqrt(pi) Gamma((m-1)/2) / Gamma(m/2), so
         Pr[tan(phi) < tau] <= 2^B tau^(m-1) (1 + tau^2)^(1 - m/2) / ((m - 1) W_m).
"""
import math
import numpy as np


def lbeta(a, b):
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def log10_clamp(m, kp, D, c):
    """log10 of the bound (i); None if k' = m (then cos >= r_D / sqrt(m), no event for c below that)"""
    if kp >= m:
        return None
    a, b = kp / 2, (m - kp) / 2
    r = 2.0 ** -D / (1 - 2.0 ** -D)
    x = kp * (c / r) ** 2
    lg = a * math.log(x) - math.log(a) - lbeta(a, b)
    if b < 1:
        lg += (b - 1) * math.log1p(-x)
    return lg / math.log(10)


def logW(m):
    return 0.5 * math.log(math.pi) + math.lgamma((m - 1) / 2) - math.lgamma(m / 2)


def log10_cap(m, tau):
    """log10 of the bound on the measure of a cap of angular radius atan(tau) on S^(m-1)"""
    return ((m - 1) * math.log(tau) + (1 - m / 2) * math.log1p(tau * tau) - math.log(m - 1) - logW(m)) / math.log(10)


def tau0(m):
    return math.sqrt(1e7 * (2 * m + 8) * 2.0 ** -53)


C = 1e-9 * (1 + 1e-6)   # the computed cosine is within 1e-12 of the true one; 1e-6 is ample
print("(i) log10 of the bound on Pr[cos(phi) < 1e-9 (1 + 1e-6)], depths up to 8 (r = 1/255)")
print("      m      k' = 16       32       96      m-1    largest over 16 <= k' < m (at k')")
worst_all = (-1e9, None)
for m in (17, 32, 96, 128, 256, 288, 1024, 4096):
    cells = []
    for kp in (16, 32, 96, m - 1):
        v = log10_clamp(m, kp, 8, C) if 16 <= kp < m else None
        cells.append("    -   " if v is None else f"{v:8.1f}")
    w = max((log10_clamp(m, kp, 8, C), kp) for kp in range(16, m))
    worst_all = max(worst_all, (w[0], (m, w[1])))
    print(f"   {m:5d}  ", " ".join(cells), f"   {w[0]:8.2f} ({w[1]})")
allw = max((log10_clamp(m, kp, 8, C), m, kp) for m in range(17, 4097) for kp in range(16, m))
print(f"   largest over 17 <= m <= 4096, 16 <= k' < m: 10^{allw[0]:.2f} at m = {allw[1]}, k' = {allw[2]}")
print("   k' = m: cos(phi) >= r_8 / sqrt(m) =", (1 / 255) / math.sqrt(4096), "at m = 4096: no event")
print("   sub-bit rises as built have depth 1 (r = 1): largest over the same range:",
      "10^%.2f" % max(log10_clamp(m, 16, 1, C) for m in range(17, 4097)))

print("(ii) log10 of the bound on Pr[tan(phi) < tau0(m)], tau0 = sqrt(1e7 (2m + 8) 2^-53), every position at depth D")
print("      m     tau0        D = 1        2        4        6        8      CLAIMS.md's 10^(3 - 0.59 m)")
for m in (16, 32, 64, 96, 128, 256, 288, 1024, 4096):
    t = tau0(m)
    row = [f"{D * m * math.log10(2) + log10_cap(m, t):9.1f}" for D in (1, 2, 4, 6, 8)]
    print(f"   {m:5d}  {t:.3e} ", " ".join(row), f"      {3 - 0.59 * m:9.1f}")
print("   the breaking input's shape (16 positions at depth 6, tan = 3.05e-7): 10^%.1f" % (96 * math.log10(2) + log10_cap(16, 3.05e-7)))

print("checks")
# (i) exact for k' = 2: I_x(1, b) = 1 - (1 - x)^b <= b x
bad = 0
for m in range(4, 200):
    b = (m - 2) / 2
    for x in (1e-12, 1e-6, 1e-3, 0.1, 0.5):
        exact = -math.expm1(b * math.log1p(-x))
        bound = math.exp(1 * math.log(x) - math.log(1) - lbeta(1, b)) * max(1.0, (1 - x) ** (b - 1))
        if bound < exact * (1 - 1e-12):
            bad += 1
print("   k' = 2, closed form 1 - (1 - x)^b against the bound: 985 cases, bound below the closed form in", bad)
# (i) simulation with a depth-1 rise of 16 positions of m (the encoder's code at depth 1 is the sign): the event
#     {cos < c}, the larger event {|y_K|^2 / |y|^2 < 16 c^2} whose probability the bound bounds, and the bound
rng = np.random.default_rng(7)
for m, c in ((24, 0.15), (24, 0.10), (48, 0.08), (96, 0.05), (20, 0.20)):
    n = 4_000_000
    cnt = cnt2 = 0
    for _ in range(4):
        y = rng.standard_normal((n // 4, m))
        y2 = (y * y).sum(1)
        cos = np.abs(y[:, :16]).sum(1) / (4.0 * np.sqrt(y2))
        cnt += int((cos < c).sum())
        cnt2 += int(((y[:, :16] ** 2).sum(1) / y2 < 16 * c * c).sum())
    print(f"   m = {m}, k' = 16, depth 1, c = {c}: simulated Pr[cos < c] = {cnt / n:.3e} ({cnt} of {n}); Pr[Beta < 16 c^2] = {cnt2 / n:.3e} ({cnt2}); bound {10 ** log10_clamp(m, 16, 1, c):.3e}")


# (ii) the cap bound against a numerical integral, and a simulation at depth 1 (the code is the sign vector; caps disjoint)
def cap_exact(m, theta, steps=20000):
    h = theta / steps
    s = sum((4 if i % 2 else 2) * math.sin(i * h) ** (m - 2) for i in range(1, steps)) + math.sin(theta) ** (m - 2)
    return s * h / 3 / math.exp(logW(m))


bad = 0
worst = 0.0
for m in (3, 4, 6, 16, 96, 288):
    for tau in (1e-3, 1e-2, 0.1, 0.3, 1.0, 3.0):
        ex, bd = cap_exact(m, math.atan(tau)), 10 ** log10_cap(m, tau)
        if ex > 0:
            bad += bd < ex * (1 - 1e-9)
            worst = max(worst, ex / bd)
print("   cap measure by Simpson's rule against the bound: 36 cases, bound below the integral in", bad, "; largest integral / bound %.4f" % worst)
for m, tau in ((6, 0.30), (6, 0.20), (8, 0.25), (10, 0.25)):
    n = 4_000_000
    y = rng.standard_normal((n, m))
    yn = np.sqrt((y * y).sum(1))
    cos = np.abs(y).sum(1) / (math.sqrt(m) * yn)
    tan = np.sqrt(np.maximum(1 - cos * cos, 0)) / cos
    cnt = int((tan < tau).sum())
    print(f"   m = {m}, depth 1, tau = {tau}: simulated {cnt / n:.4e} ({cnt} of {n}); 2^m x exact cap {2 ** m * cap_exact(m, math.atan(tau)):.4e}; bound {2 ** m * 10 ** log10_cap(m, tau):.4e}")
