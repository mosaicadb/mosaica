"""Referee's recomputation of the probability bounds of O1 and O2 (own code; math.lgamma only), with exact
cross-checks: the regularised incomplete beta function by direct quadrature in log space for the extreme point, a
closed form, and small simulations."""
import math
import numpy as np

L10 = math.log(10.0)
lg = math.lgamma


def o1_log10(m, k, c, r):
    """log10 of x^a / (a B(a,b)) max(1, (1-x)^(b-1)),  a = k/2, b = (m-k)/2, x = k (c/r)^2"""
    a, b = k / 2.0, (m - k) / 2.0
    x = k * (c / r) ** 2
    assert 0 < x < 1
    lB = lg(a) + lg(b) - lg(a + b)
    v = a * math.log(x) - math.log(a) - lB + max(0.0, (b - 1) * math.log1p(-x))
    return v / L10


def inc_beta_log10(m, k, x, steps=20000):
    """log10 of I_x(a,b) by the midpoint rule in u = t/x on [0,1] (t^(a-1) factored out analytically):
       I = x^a / B * int_0^1 u^(a-1) (1 - x u)^(b-1) du"""
    a, b = k / 2.0, (m - k) / 2.0
    s = 0.0
    for i in range(steps):
        u = (i + 0.5) / steps
        s += u ** (a - 1) * math.exp((b - 1) * math.log1p(-x * u))
    s /= steps
    lB = lg(a) + lg(b) - lg(a + b)
    return (a * math.log(x) + math.log(s) - lB) / L10


c = 1e-9 * (1 + 1e-6)
print("O1: log10 of the bound on Pr[cos phi < 1e-9 (1 + 1e-6)]")
for r, name in ((1.0 / 255.0, "r_8 = 1/255 (any depths up to 8)"), (2.0 ** -8, "r = 2^-8 (the parent's)"), (1.0, "r_1 = 1 (a part-block rise as built: depth 1)")):
    best = (-1e9, None)
    best16 = (-1e9, None)
    npairs = 0
    for m in range(17, 4097):
        for k in range(16, m):
            v = o1_log10(m, k, c, r)
            npairs += 1
            if v > best[0]:
                best = (v, (m, k))
            if k % 16 == 0 and v > best16[0]:
                best16 = (v, (m, k))
    print("  %-48s pairs %d  largest %.4f = %.4e at (m, k') = %s; over k' multiples of 16: %.4f at %s" % (name, npairs, best[0], 10 ** best[0], best[1], best16[0], best16[1]))
print("  table, r = 1/255:")
for m in (96, 288, 1024, 4096):
    print("    m = %5d: k' = 16: %.2f  32: %.2f  96: %s" % (m, o1_log10(m, 16, c, 1 / 255), o1_log10(m, 32, c, 1 / 255), ("%.2f" % o1_log10(m, 96, c, 1 / 255)) if m > 96 else "-"))
x = 16 * (c * 255) ** 2
print("  at (4096, 16): x = %.4e; exact log10 I_x(8, 2040) by quadrature %.4f; bound %.4f" % (x, inc_beta_log10(4096, 16, x), o1_log10(4096, 16, c, 1 / 255)))
print("  whole block: cos phi >= r_8 / sqrt(m) = %.4e at m = 4096 (> 1e-9: the event is empty)" % (1 / 255 / 64))
# is the bound ever below the truth?  closed form k' = 2: I_x(1, b) = 1 - (1 - x)^b
bad = 0; n = 0
for m in range(3, 400, 7):
    for lx in np.linspace(-12, -0.01, 40):
        xx = 10.0 ** lx
        b = (m - 2) / 2.0
        truth = -math.expm1(b * math.log1p(-xx))
        bound = xx / (1.0 * math.exp(lg(1.0) + lg(b) - lg(1.0 + b))) * max(1.0, (1 - xx) ** (b - 1))
        n += 1; bad += bound < truth * (1 - 1e-12)
print("  closed form k' = 2: %d cases, bound below the truth in %d" % (n, bad))
# simulation of the inclusion {cos < c} in {|y_K|^2/|y|^2 < k' c^2} and of the Beta law (depth 1, r = 1)
rng = np.random.default_rng(424242)
for m, k, cc in ((24, 16, 0.1), (40, 16, 0.08), (64, 16, 0.06)):
    N = 2_000_000
    ev_beta = ev_cos = viol = 0
    for _ in range(20):
        g = rng.standard_normal((N // 20, m))
        yk = g[:, :k]
        ratio = (yk ** 2).sum(1) / (g ** 2).sum(1)
        cos = 0.5 * np.abs(yk).sum(1) / (0.5 * math.sqrt(k) * np.sqrt((g ** 2).sum(1)))   # depth 1: o = +-1/2
        ev_beta += int((ratio < k * cc * cc).sum()); ev_cos += int((cos < cc).sum())
        viol += int(((cos < cc) & ~(ratio < k * cc * cc)).sum())
    bnd = 10 ** o1_log10(m, k, cc, 1.0)
    print("  simulation m = %d, k' = %d, c = %.2f: {Beta < k'c^2} %d of %d (bound gives %.1f), {cos < c} %d, inclusion violated %d" % (m, k, cc, ev_beta, N, bnd * N, ev_cos, viol))


def tau0(m):
    return math.sqrt(1e7 * (2 * m + 8) * 2.0 ** -53)


def o2_log10(m, B, tau):
    lW = 0.5 * math.log(math.pi) + lg((m - 1) / 2.0) - lg(m / 2.0)
    return (B * math.log(2.0) + (m - 1) * math.log(tau) + (1 - m / 2.0) * math.log1p(tau * tau) - math.log(m - 1) - lW) / L10


def cap_log10(m, tau, steps=200000):
    """log10 of the exact cap measure, angular radius atan(tau): int_0^theta sin^(m-2) / W_m, midpoint rule in s = t/theta"""
    th = math.atan(tau)
    lW = 0.5 * math.log(math.pi) + lg((m - 1) / 2.0) - lg(m / 2.0)
    s = 0.0
    lst = math.log(math.sin(th))
    for i in range(steps):
        t = th * (i + 0.5) / steps
        s += math.exp((m - 2) * (math.log(math.sin(t)) - lst))
    s *= th / steps
    return ((m - 2) * lst + math.log(s) - lW) / L10


print("O2: log10 of 2^B tau0^(m-1) (1 + tau0^2)^(1 - m/2) / ((m - 1) W_m), B = D m")
for m in (16, 96, 288, 4096):
    print("  m = %5d  tau0 = %.4e  D = 1: %.1f  2: %.1f  4: %.1f  6: %.1f  8: %.1f   | 3 - 0.59 m = %.1f | exact union of 2^(8m) caps: %.2f" % (
        m, tau0(m), *[o2_log10(m, D * m, tau0(m)) for D in (1, 2, 4, 6, 8)], 3 - 0.59 * m, 8 * m * math.log10(2) + cap_log10(m, tau0(m))))
print("  the breaking input's shape, m = 16, D = 6, tau = 3.05e-7: %.1f" % o2_log10(16, 96, 3.05e-7))
bad = n = 0
for m in (3, 4, 5, 8, 16, 96, 288):
    for tau in (1e-3, 1e-2, 0.1, 0.5, 1.0, 3.0, 30.0):
        n += 1
        bad += o2_log10(m, 0, tau) < cap_log10(m, tau, 20000) - 1e-9
print("  cap bound against quadrature: %d cases, bound below the measure in %d" % (n, bad))
# depth 1: the decoded directions are the 2^m sign vectors, caps of radius < atan(1/sqrt(m-1)) are disjoint
for m, tau in ((6, 0.3), (8, 0.25), (10, 0.25)):
    N = 4_000_000; ev = 0
    for _ in range(8):
        g = rng.standard_normal((N // 8, m))
        cos = np.abs(g).sum(1) / (math.sqrt(m) * np.sqrt((g ** 2).sum(1)))
        ev += int((cos > 1 / math.sqrt(1 + tau * tau)).sum())
    print("  simulation m = %d, depth 1, tau = %.2f: %d of %d; 2^m x exact cap %.1f; bound %.1f" % (m, tau, ev, N, N * 2 ** m * 10 ** cap_log10(m, tau, 20000), N * 10 ** o2_log10(m, m, tau)))
