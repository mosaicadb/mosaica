"""Referee's check of proposal 05, Direction 2 (model C), by quadrature. No sampling.

Model C with v = 1: leaf value U = A + B + eps, Var A = thA (the parent, known to the reader), Var B = thB (the clump,
hidden), Var eps = 1 - thA - thB. Clumps of h = 2 leaves under distinct parents with independent values. Targets are
the leaves with U >= T, N * Phibar(T) = k. Recall is a ratio of expectations, as in Theorem 6.20.2.

For each N the script prints, as numbers of leaf queries at recall r:
  static      B_leaf(r; thA)           the static optimum (Proposition 2.1 / Theorem 6.20.2)
  P2.2        B_leaf(r; thA + thB)     the proposal's floor for every reader (Proposition 2.2)
  static/h    the referee's corollary  (R-T1)
  clump       the referee's floor      sup_l (r k - (N/h) E (P_g - l)+) / l,  P_g = p(A_1) + p(A_2)   (R-T1)
  optimal     the least cost of ANY adaptive reader, exact for h = 2: the clumps are independent given the parents and
              the objective is additive, so the Lagrangian optimum is a per-clump dynamic programme with two leaves
  myopic      the rule of Conjecture 2.4 with a price: read the leaf of largest posterior chance while it exceeds l
  conj        the right side of Conjecture 2.4 with C = 1: B_leaf(r1; thA) + B_leaf(r; thA + thB), r1 = 1-(1-r)^(1/h)
usage: model_c_floor.py [thA thB r]
"""
import sys
import numpy as np
from scipy.special import ndtr, ndtri
from scipy.optimize import brentq

thA = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
thB = float(sys.argv[2]) if len(sys.argv) > 2 else 0.15
r = float(sys.argv[3]) if len(sys.argv) > 3 else 0.90
k, h = 10, 2
thE = 1.0 - thA - thB


def phibar(z):
    return ndtr(-np.asarray(z, dtype=float))


def grid(lo, hi, m):
    x = np.linspace(lo, hi, m)
    w = np.exp(-0.5 * x * x) / np.sqrt(2 * np.pi) * (x[1] - x[0])
    w[0] *= 0.5
    w[-1] *= 0.5
    return x, w


def b_leaf(N, T, th, rr):
    """N * P(A > theta), with P(A > theta, U >= T) = rr * P(U >= T); A ~ N(0, th), U = A + N(0, 1 - th)."""
    x, w = grid(-9, 12, 42001)
    a = np.sqrt(th) * x
    p = phibar((T - a) / np.sqrt(1 - th))
    joint = np.cumsum((w * p)[::-1])[::-1]          # P(A >= a_i, U >= T)
    tail = np.cumsum(w[::-1])[::-1]
    tot = joint[0]
    i = np.searchsorted(-joint, -rr * tot)           # first index with joint < rr * tot
    f = (joint[i - 1] - rr * tot) / (joint[i - 1] - joint[i])
    return N * (tail[i - 1] + f * (tail[i] - tail[i - 1])), tot * N


def run(N):
    T = -ndtri(k / N)
    xa, wa = grid(-8, 11, 1521)
    a = np.sqrt(thA) * xa
    p = phibar((T - a) / np.sqrt(1 - thA))            # static chance of a leaf under a parent of value a
    # what reading one leaf of a clump says about the other: W = B + eps_i ~ N(0, thB + thE)
    xw, ww = grid(-9, 12, 2101)
    wv = np.sqrt(thB + thE) * xw
    beta = thB / (thB + thE)
    s = np.sqrt(thE + thB * thE / (thB + thE))
    post = phibar((T - a[:, None] - beta * wv[None, :]) / s)      # posterior chance of the mate, (a_j, w)
    assert abs((post @ ww - p).max()) < 1e-6 * p.max() + 1e-12     # tower property
    P1, P2 = np.meshgrid(p, p, indexing="ij")
    W2 = np.outer(wa, wa)
    G = N / h

    def static(lam):
        sel = p > lam
        return N * wa[sel].sum(), N * (wa * p)[sel].sum()

    def clump(lam):
        sel = (P1 + P2) > lam
        return G * W2[sel].sum(), G * (W2 * (P1 + P2))[sel].sum()

    def adaptive(lam, optimal):
        m = post > lam
        psi = ((post - lam) * m) @ ww                # E (post - lam)+ : the option value of the mate
        c2 = m @ ww                                  # chance the mate is read
        f2 = (post * m) @ ww                         # targets found at the mate
        if optimal:
            R1 = p[:, None] - lam + psi[None, :]     # read leaf 1 first
            R2 = p[None, :] - lam + psi[:, None]
            first1 = R1 >= R2
            touch = np.maximum(R1, R2) > 0
        else:
            first1 = P1 >= P2
            touch = np.maximum(P1, P2) > lam
        cost = np.where(first1, 1 + c2[None, :], 1 + c2[:, None]) * touch
        found = np.where(first1, p[:, None] + f2[None, :], p[None, :] + f2[:, None]) * touch
        return G * (W2 * cost).sum(), G * (W2 * found).sum()

    def at_recall(fn, *args):
        """Cost at recall r on the frontier traced by the price. On the grid the frontier is a step function of the
        price; the two policies either side of the step are mixed, which a randomised reader may do."""
        g = lambda ll: fn(np.exp(ll), *args)[1] - r * k
        ll = brentq(g, np.log(1e-14), 0.0, xtol=1e-13)
        c_hi, f_hi = fn(np.exp(ll - 1e-9), *args)     # lower price: more found
        c_lo, f_lo = fn(np.exp(ll + 1e-9), *args)
        if f_hi == f_lo:
            return c_hi
        t = (r * k - f_lo) / (f_hi - f_lo)
        return c_lo + t * (c_hi - c_lo)

    bs, tot = b_leaf(N, T, thA, r)
    b22, _ = b_leaf(N, T, thA + thB, r)
    r1 = 1 - (1 - r) ** (1 / h)
    conj = b_leaf(N, T, thA, r1)[0] + b22
    out = dict(T=T, static=bs, static_grid=at_recall(static), p22=b22, half=bs / h, clump=at_recall(clump),
               optimal=at_recall(adaptive, True), myopic=at_recall(adaptive, False), conj=conj)
    return out


if __name__ == "__main__":
    print(f"model C, thA = {thA}, thB = {thB}, h = {h}, k = {k}, recall {r} (ratio of expectations)")
    print("check against chapter 6's table (500 x 2,000 leaves, r = 0.9): B_leaf at th = 0.30, 0.45, 0.60 = "
          + ", ".join(f"{b_leaf(1e6, -ndtri(1e-5), t, 0.9)[0]:,.0f}" for t in (0.30, 0.45, 0.60))
          + "   (the chapter: 85,084, 20,735, 4,198)")
    print(f"{'N':>8} {'T':>6} {'static':>14} {'(grid)':>14} {'P2.2 floor':>14} {'static/h':>14} {'clump floor':>14} "
          f"{'optimal':>14} {'myopic':>14} {'conj rhs C=1':>14} {'grid/opt':>10} {'opt/P2.2':>9}")
    rows = []
    for e in (5, 6, 8, 10, 12, 14):
        N = 10.0 ** e
        o = run(N)
        rows.append((N, o))
        print(f"{'1e%d' % e:>8} {o['T']:6.3f} {o['static']:14,.0f} {o['static_grid']:14,.0f} {o['p22']:14,.0f} "
              f"{o['half']:14,.0f} {o['clump']:14,.0f} {o['optimal']:14,.0f} {o['myopic']:14,.0f} {o['conj']:14,.0f} "
              f"{o['static_grid'] / o['optimal']:10.4f} {o['optimal'] / o['p22']:9.1f}")
    print("local exponents d ln(cost) / d ln N between successive N:")
    for (n0, o0), (n1, o1) in zip(rows[:-1], rows[1:]):
        f = lambda key: np.log(o1[key] / o0[key]) / np.log(n1 / n0)
        print(f"  {n0:.0e} to {n1:.0e}: static {f('static'):.3f}  optimal adaptive {f('optimal'):.3f}  "
              f"P2.2 floor {f('p22'):.3f}  conj rhs {f('conj'):.3f}   (1 - thA = {1 - thA:.2f}, 1 - thA - thB = {thE:.2f})")
