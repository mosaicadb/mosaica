"""s5. The information floor (Proposition 1.2 of proposal 01 = Lemma 1.1 of proposal 02) against the Borell floor
(Theorem 1.3), and the water-filling bound.

(a) Dimension 1, K slabs, exact: I(C;Q); the inequality kl(r || Sh) <= I(C;Q) checked along the whole static
    frontier; then, at recall 0.5 and 0.9, the three numbers: the partition's true least share, the information
    floor, the Borell floor.  The two floors are not comparable: which is larger changes with K.
(b) The same comparison in the regime the notes care about (dimension large against ln K), where I(C;Q) is bounded
    by rho^2 ln K (strong data processing) and by the water-filling function.
(c) Scalar check of the water-filling bound: I(C;Q) of k slabs <= f(ln k) = -1/2 ln(1 - rho^2 (1 - k^-2)).
(d) A channel with unequal correlations and a product quantiser of K = 2^12 cells: the bits each allocation rule
    gives each coordinate, I(C;Q), the read at recall 0.5 and 0.9 under the optimal static router (Monte Carlo over
    the joint law, share by change of measure), against the water-filling value IB(ln K).
"""
import numpy as np
from scipy.special import ndtr, ndtri
from sf_lib import floor_share, frontier, share_at, phi, kl_bin, weak_floor


def slab_joint(rho, k, nq=4001):
    """Joint law of (slab of X, Q) for k equal slabs; returns P(c | q) on a q grid, the q weights."""
    q = np.linspace(-9, 9, nq); wq = phi(q) * (q[1] - q[0]); wq /= wq.sum()
    s = np.sqrt(1 - rho * rho)
    edges = np.concatenate([[-np.inf], ndtri(np.arange(1, k) / k), [np.inf]])
    cdf = ndtr((edges[:, None] - rho * q[None, :]) / s)
    return np.diff(cdf, axis=0), q, wq


def slab_info(rho, k):
    P, q, wq = slab_joint(rho, k)
    return float(np.sum(wq[None, :] * P * np.log(np.maximum(P, 1e-300) * k)))


def f_scalar(rho, R):
    return -0.5 * np.log(1 - rho * rho * (1 - np.exp(-2 * R)))


print("(a) dimension 1, K equal slabs, rho = 0.8: true least share / information floor / Borell floor")
rho = 0.8
for K in (2, 4, 16, 64, 256, 4096):
    P, q, wq = slab_joint(rho, K)
    p1 = (P * wq[None, :]).ravel(); p0 = (np.full((K, 1), 1.0 / K) * wq[None, :]).ravel()
    info = float(np.sum(p1 * np.log(np.maximum(p1, 1e-300) / p0)))
    sh, rec = frontier(p1, p0)
    idx = np.unique(np.linspace(1, len(sh) - 2, 4000).astype(int))
    viol = max(kl_bin(rec[i], sh[i]) - info for i in idx)
    line = []
    for r in (0.5, 0.9):
        line.append("r=%.1f: %.4f / %.4f / %.5f" % (r, share_at(sh, rec, r), weak_floor(info, r), floor_share(K, rho, r)))
    print("  K=%4d I(C;Q)=%.4f (ceiling I(X;Q)=%.4f)  max over the frontier of kl(r||Sh) - I = %.2e | %s" % (
        K, info, -0.5 * np.log(1 - rho * rho), viol, " | ".join(line)))

print()
print("(b) dimension large against ln K: information floor with I <= rho^2 ln K against the Borell floor")
for K, rho in ((256, 0.8), (1024, 0.85), (4096, 0.9)):
    for r in (0.5, 0.9, 0.95):
        wf = weak_floor(rho * rho * np.log(K), r)
        bf = floor_share(K, rho, r)
        print("  K=%4d rho=%.2f r=%.2f: information floor %.5f  Borell floor %.5f  Borell over information %.2f" % (K, rho, r, wf, bf, bf / wf))

print()
print("(c) scalar water-filling bound: I(C;Q) of k slabs against f(ln k)")
for rho in (0.5, 0.8, 0.95):
    print("  rho=%.2f: " % rho + "  ".join("k=%d %.4f<=%.4f" % (k, slab_info(rho, k), f_scalar(rho, np.log(k))) for k in (2, 4, 16, 64, 256)))


# ------------------------------------------------------------------ (d) unequal correlations, product quantisers
def water_fill(rhos, R):
    a = np.asarray(rhos) ** 2
    def rates(lam):
        e = lam * (1 - a) / (a * (1 - lam))
        return np.where(e < 1, -0.5 * np.log(e), 0.0)
    lo, hi = 1e-12, 1 - 1e-12
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if rates(mid).sum() > R: lo = mid
        else: hi = mid
    Ri = rates(hi)
    return float(np.sum(-0.5 * np.log(1 - a * (1 - np.exp(-2 * Ri))))), Ri, hi


def greedy_bits(weights, B):
    """Integer bit allocation for weighted mean-square error: each next bit goes where w_i 4^-b_i is largest."""
    b = np.zeros(len(weights), dtype=int)
    for _ in range(B):
        b[np.argmax(np.asarray(weights) * 4.0 ** (-b))] += 1
    return b


def best_bits(rhos, B):
    """Exhaustive: the allocation of B bits over coordinates that maximises sum_i I_i(2^b_i)."""
    n = len(rhos)
    table = np.array([[slab_info(r, 2 ** b) if b > 0 else 0.0 for b in range(B + 1)] for r in rhos])
    best = np.full((n + 1, B + 1), -1.0); arg = np.zeros((n + 1, B + 1), dtype=int)
    best[0, 0] = 0.0
    for i in range(n):
        for tot in range(B + 1):
            if best[i, tot] < 0: continue
            for b in range(B - tot + 1):
                v = best[i, tot] + table[i, b]
                if v > best[i + 1, tot + b]:
                    best[i + 1, tot + b] = v; arg[i + 1, tot + b] = b
    bits = np.zeros(n, dtype=int); tot = B
    for i in range(n, 0, -1):
        bits[i - 1] = arg[i, tot]; tot -= bits[i - 1]
    return bits, table


def read_of(rhos, bits, rng, n=400000):
    """Monte Carlo of the optimal static router on the product quantiser: returns I(C;Q), share at recall 0.5 and 0.9."""
    loglr = np.zeros(n)
    for rho, b in zip(rhos, bits):
        if b == 0: continue
        k = 2 ** b
        x = rng.standard_normal(n); qv = rho * x + np.sqrt(1 - rho * rho) * rng.standard_normal(n)
        edges = np.concatenate([[-np.inf], ndtri(np.arange(1, k) / k), [np.inf]])
        c = np.searchsorted(edges, x) - 1
        s = np.sqrt(1 - rho * rho)
        p = ndtr((edges[c + 1] - rho * qv) / s) - ndtr((edges[c] - rho * qv) / s)
        loglr += np.log(np.maximum(p, 1e-300) * k)
    o = np.argsort(-loglr)
    rec = np.arange(1, n + 1) / n
    sh = np.cumsum(np.exp(-loglr[o])) / n          # P0 mass by change of measure: E1[1/LR ; LR >= t]
    return float(loglr.mean()), [float(np.interp(r, rec, sh)) for r in (0.5, 0.9)]


print()
print("(d) unequal correlations, product quantiser with 12 bits (K = 4096)")
rng = np.random.default_rng(5)
B = 12
for rhos in ((0.95, 0.9, 0.8, 0.6, 0.4, 0.2), (0.97, 0.97, 0.6, 0.6, 0.6, 0.6), (0.8,) * 6):
    rhos = np.array(rhos)
    IB, Ri, lam = water_fill(rhos, B * np.log(2))
    print("  rho_i = %s: water-filling IB(ln K) = %.3f nats, level lambda = %.3f, bits %s" % (
        rhos, IB, lam, np.round(Ri / np.log(2), 2)))
    bb, table = best_bits(rhos, B)
    rules = [
        ("best product allocation (exhaustive)", bb),
        ("weights rho^2/(1 - rho^2) (01, and 02's conjecture)", greedy_bits(rhos ** 2 / (1 - rhos ** 2), B)),
        ("weights rho^2 (02's toy C; small-rho form)", greedy_bits(rhos ** 2, B)),
        ("equal weights (plain k-means on white rows)", greedy_bits(np.ones(len(rhos)), B)),
    ]
    for name, bits in rules:
        info_exact = float(sum(table[i, b] for i, b in enumerate(bits)))
        info_mc, (s5, s9) = read_of(rhos, bits, rng)
        print("    %-52s bits %s  I(C;Q) = %.3f (MC %.3f)  -ln Sh at r=0.5: %.3f, at 0.9: %.3f   (weak floor from IB allows %.3f, %.3f)"
              % (name, bits, info_exact, info_mc, -np.log(s5), -np.log(s9), -np.log(weak_floor(IB, 0.5)), -np.log(weak_floor(IB, 0.9))))
