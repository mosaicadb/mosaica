"""Two-radius law on a sphere of dimension n_int: rows read to recall 0.95 at k = 10, extrapolated in N.  [computed]"""
import numpy as np
def cap(c, d):
    u = np.linspace(-1, 1, 2000001); w = (1 - u*u) ** ((d - 3) / 2.0); cdf = np.cumsum(w); cdf /= cdf[-1]
    return 1.0 - np.interp(c, u, cdf)
k = 10; z = 1.6449
for nint in (20, 30):
    print("n_int =", nint)
    for rule in ("leaves of 2,000 rows", "build rule nbar = 2*sqrt(N)"):
        prev = None
        for N in (1e6, 1e7, 1e8, 1e9):
            nbar = 2000.0 if rule.startswith("leaves") else 2.0 * np.sqrt(N)
            K = N / nbar
            a = K ** (-2.0 / nint); b = (k / N) ** (2.0 / nint); h = a + b - a * b
            first = N * h ** (nint / 2.0)
            rows = N * cap(np.sqrt((1 - a) * (1 - b)) - z * np.sqrt(a * b) / np.sqrt(nint - 1), nint)
            asym = nbar * (1 + (k / nbar) ** (2.0 / nint)) ** (nint / 2.0)
            loc = "" if prev is None else "  local exponent since previous N: %.2f" % (np.log(rows / prev) / np.log(10))
            print("  %-28s N=%.0e nbar=%6.0f K=%8.0f  sin2K=%.3f sin2N=%.3f  u=%.2f v=%.2f | first-order rows %.3g | rows at recall 0.95 %.3g (%.0f clusters)%s"
                  % (rule, N, nbar, K, a, b, a*(1-b)/h, a*b/h, first, rows, rows / nbar, loc))
            prev = rows
        print("    first-order limit of rows for leaves of 2,000 as N -> infinity: %.3g" % (2000 * (1 + (k/2000.0) ** (2.0/nint)) ** (nint/2.0)))
# power-law comparison: v fitted between 6.25e4 and 1e6 on the same law
for nint in (20,):
    def rows(N, nbar):
        K = N / nbar; a = K ** (-2.0 / nint); b = (k / N) ** (2.0 / nint)
        return N * cap(np.sqrt((1 - a) * (1 - b)) - z * np.sqrt(a * b) / np.sqrt(nint - 1), nint)
    vfit = np.log(rows(1e6, 2000) / rows(6.25e4, 2000)) / np.log(16)
    print("n_int = 20: exponent fitted on N = 62,500 to 1e6 at leaves of 2,000: %.2f ; carried to 1e9 it gives %.3g rows against the law's %.3g (ratio %.1f)"
          % (vfit, rows(1e6, 2000) * 1000 ** vfit, rows(1e9, 2000), rows(1e6, 2000) * 1000 ** vfit / rows(1e9, 2000)))
    # metric-space (triangle) reach against Hilbert (Pythagoras) reach at equal radii
    print("triangle against Pythagoras at equal radii: ((1+1)^2/(1+1))^(n/2) = 2^(n/2) = %.0f for n_int = 20" % 2 ** 10)
