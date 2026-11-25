# Referee check R4: the statements of proposal 08 that live in model T, by quadrature and by simulation.
#   A  B_leaf (Theorem 6.20.2) recomputed independently (quad + root) against the proposal's tables of 2.2 and 3.4,
#      and the "share of the log gain kept = lambda" reading of Proposition 2.2.
#   B  Proposition 2.2 by simulation: model T with a noisy offset; the threshold rule on the shrunk key against the
#      floor B_leaf(r; theta'); the unshrunk key; adaptive readers of whole cells that stop on what they have found.
#   C  Lemma 2.5 (a): the formula against a direct computation.
#   D  Corollary 2.3: the share of a Gaussian offset's variance that a B-bit description keeps is 1 - D(B)/variance,
#      not 1/(1 + D(B)/variance); a Lloyd-Max scalar quantiser as the example.
#   E  Memory inside model T: a cell's SAMPLE mean is a level of share theta_f + (1 - theta_f)/b for readers of whole
#      cells; what that predicts for leave-out over exact rows at yahoo's shares.
#   F  The bracket for a B-bit description of a b-row cell (reverse water-filling over the offset and the rows).
#   G  Proposition 2.1 on random discrete laws: a rule that sees a cell only through D(c) is under the coarse
#      partition's Neyman-Pearson curve.
#   python3 r4_model.py
import math
import numpy as np
from scipy.stats import norm, multivariate_normal
from scipy.optimize import brentq
from scipy.integrate import quad

rng = np.random.default_rng(7)


def joint_tail(th, theta, T):
    """P(A > theta, U >= T), A ~ N(0, th), U | A ~ N(A, 1 - th)"""
    f = lambda a: norm.pdf(a / math.sqrt(th)) / math.sqrt(th) * norm.sf((T - a) / math.sqrt(1 - th))
    return quad(f, theta, 12 * math.sqrt(th), limit=400, epsabs=1e-16, epsrel=1e-10)[0]


def bleaf(N, k, r, th):
    T = norm.isf(k / N)
    g = lambda theta: joint_tail(th, theta, T) - r * k / N
    theta = brentq(g, -8 * math.sqrt(th), 10 * math.sqrt(th), xtol=1e-12)
    return N * norm.sf(theta / math.sqrt(th)), theta, T


print("## A. B_leaf recomputed")
N, k = 1_000_000, 10
print("chapter 6 (85,084 / 20,735 / 4,198):", [round(bleaf(N, k, .9, t)[0]) for t in (.30, .45, .60)])
print("proposal 3.4, k_q = 22.5 (54,717 26,706 13,636 7,295 4,076 2,418):",
      [round(bleaf(N, k, .9, 1 - (N / b) ** (-2 / 22.5))[0]) for b in (8000, 2000, 500, 125, 31, 8)])
print("proposal 3.4, k_q = 30.7 (110,544 63,354 37,067 22,193 13,586 8,640):",
      [round(bleaf(N, k, .9, 1 - (N / b) ** (-2 / 30.7))[0]) for b in (8000, 2000, 500, 125, 31, 8)])
for thc, thf in ((.43, .61), (.36, .52)):
    b0 = bleaf(N, k, .9, thc)[0]; b1 = bleaf(N, k, .9, thf)[0]
    row = []
    for rho in (.25, .5, 1, 2, 4):
        lam = 1 / (1 + rho); b = bleaf(N, k, .9, thc + lam * (thf - thc))[0]
        row.append("rho_e %.2g: %6.0f rows, kept %.3f (lambda %.3f)" % (rho, b, math.log(b0 / b) / math.log(b0 / b1), lam))
    print(f"theta {thc} -> {thf}: parents {b0:,.0f}, exact {b1:,.0f}; " + "; ".join(row))
# largest departures of 'kept' from lambda, above and below, over a grid of profiles and recalls
hi, lo_ = (-9, None), (9, None)
for thc in (.2, .3, .4, .5, .6):
    for dv in (.05, .1, .2, .3):
        for r in (.5, .9, .99):
            b0 = bleaf(N, k, r, thc)[0]; b1 = bleaf(N, k, r, thc + dv)[0]
            for rho in (.25, 1, 4):
                lam = 1 / (1 + rho); b = bleaf(N, k, r, thc + lam * dv)[0]
                dev = math.log(b0 / b) / math.log(b0 / b1) - lam
                hi = max(hi, (dev, (thc, dv, r, rho))); lo_ = min(lo_, (dev, (thc, dv, r, rho)))
print("kept - lambda on the grid theta_c .2-.6, step .05-.3, r .5-.99, rho_e .25-4: largest %.3f at %s; least %.3f at %s" % (hi + lo_))

print("\n## B. Proposition 2.2 by simulation")
# Model T with K parents, F cells a parent, b leaves a cell; the reader is given A_c and Y_c = S_c + E_c. Target counts
# of a cell are Binomial(b, p(A + S)) (the leaves of a cell are independent given A and S). Recall is the ratio of
# expectations; its standard error is by the delta method over trees. A reader is compared with the floor at the
# recall it reached, and with the floor at that recall less and plus two standard errors.
K, F, b = 400, 64, 31
Nn = K * F * b
thc, vs = 0.43, 0.18; vw = 1 - thc - vs
kk = 10; T = norm.isf(kk / Nn)
trees = 3000
for rho in (0.5, 1.0, 2.0):
    ve = rho * vs; lam = 1 / (1 + rho); thp = thc + lam * vs
    r = 0.9
    Bf, theta, _ = bleaf(Nn, kk, r, thp)
    names = ["threshold on the shrunk key at theta_r", "threshold on the unshrunk key A + Y (cut set for recall 0.9)",
             "threshold on the parent's value alone (cut set for recall 0.9)",
             "adaptive: shrunk key down to theta_r + 0.10; on to theta_r - 0.15 if a target was found",
             "adaptive: shrunk key down to theta_r; on to theta_r - 0.30 if two targets were found",
             "adaptive: shrunk key down to theta_r - 0.10; stop early once 12 targets are found"]
    rows = np.zeros((len(names), trees)); found = np.zeros((len(names), trees)); targ = np.zeros(trees)
    # cuts for the unshrunk and the parent-only rules, from their exact laws: A + Y ~ N(0, thc + vs + ve), and the
    # joint tail with the leaf computed as in bleaf with the regression coefficients of U on the key
    def cut_for(var_key, cov_key_u):
        # P(key > c, U >= T) = r k / N, (key, U) normal with Var key = var_key, Cov = cov_key_u, Var U = 1
        rho_ = cov_key_u / math.sqrt(var_key)
        f = lambda c: quad(lambda x: norm.pdf(x) * norm.sf((T - rho_ * x) / math.sqrt(1 - rho_ ** 2)), c, 12, limit=400,
                           epsabs=1e-16, epsrel=1e-10)[0] - r * kk / Nn
        return brentq(f, -8, 10, xtol=1e-12) * math.sqrt(var_key)
    cu = cut_for(thc + vs + ve, thc + vs); cp = cut_for(thc, thc)
    for t in range(trees):
        A = rng.standard_normal(K) * math.sqrt(thc)
        S = rng.standard_normal((K, F)) * math.sqrt(vs)
        Y = S + rng.standard_normal((K, F)) * math.sqrt(ve)
        cnt = rng.binomial(b, norm.sf((T - A[:, None] - S) / math.sqrt(vw)))
        targ[t] = cnt.sum()
        Ah = (A[:, None] + lam * Y).ravel(); c_ = cnt.ravel()
        sel = Ah > theta; rows[0, t] = b * sel.sum(); found[0, t] = c_[sel].sum()
        sel = (A[:, None] + Y) > cu; rows[1, t] = b * sel.sum(); found[1, t] = cnt[sel].sum()
        sel = np.broadcast_to(A[:, None] > cp, (K, F)); rows[2, t] = b * sel.sum(); found[2, t] = cnt[sel].sum()
        s1 = Ah > theta + 0.10; f1 = c_[s1].sum(); s2 = Ah > theta - 0.15
        sel = s2 if f1 >= 1 else s1; rows[3, t] = b * sel.sum(); found[3, t] = c_[sel].sum()
        s1 = Ah > theta; f1 = c_[s1].sum(); s2 = Ah > theta - 0.30
        sel = s2 if f1 >= 2 else s1; rows[4, t] = b * sel.sum(); found[4, t] = c_[sel].sum()
        idx = np.flatnonzero(Ah > theta - 0.10); o = idx[np.argsort(-Ah[idx])]; cf = np.cumsum(c_[o])
        m = len(o) if (len(o) == 0 or cf[-1] < 12) else int(np.searchsorted(cf, 12)) + 1
        rows[5, t] = b * m; found[5, t] = cf[m - 1] if m > 0 else 0
    print(f"rho_e = {rho}: theta' = {thp:.3f}; B_leaf(0.9; theta') = {Bf:,.0f} of {Nn:,} leaves; {trees} trees, targets a tree {targ.mean():.2f}")
    for i_, nm in enumerate(names):
        rr = found[i_].sum() / targ.sum()
        se = np.std(found[i_] - rr * targ) / math.sqrt(trees) / targ.mean()
        rw = rows[i_].mean(); sr = rows[i_].std() / math.sqrt(trees)
        fl, flo, fhi = (bleaf(Nn, kk, min(max(x, 0.01), 0.999), thp)[0] for x in (rr, rr - 2 * se, rr + 2 * se))
        print(f"   {nm}: recall {rr:.4f} (se {se:.4f}), rows {rw:,.0f} (se {sr:,.0f}); floor at that recall {fl:,.0f}"
              f" [{flo:,.0f}, {fhi:,.0f}]; rows / floor {rw / fl:.3f} [{rw / fhi:.3f}, {rw / flo:.3f}]")

print("\n## C. Lemma 2.5 (a)")
for bb, ze, psi in ((31, 4, 3), (125, 4, 3), (500, 4, 3), (2000, 4, 3)):
    x = rng.standard_normal(bb - 1); x = (x - x.mean()) / x.std()
    full = np.concatenate([x, [ze]])
    direct = (full.mean() + psi * full.std()) - (x.mean() + psi * x.std())
    formula = ze / bb + psi * (math.sqrt((1 - 1 / bb) * (1 + ze * ze / bb)) - 1)
    print(f"b = {bb}: boost of mu + {psi} sigma, direct {direct:.4f}, formula {formula:.4f} (sigma_w)")

print("\n## D. Corollary 2.3: share kept by a description at distortion D")
x = rng.standard_normal(2_000_000)
for bits in (1, 2, 3):
    Lv = 2 ** bits
    c = np.quantile(x, (np.arange(Lv) + .5) / Lv)
    for _ in range(60):
        edges = (c[1:] + c[:-1]) / 2; idx = np.searchsorted(edges, x)
        c = np.array([x[idx == i].mean() for i in range(Lv)])
    xh = c[np.searchsorted((c[1:] + c[:-1]) / 2, x)]
    D = ((x - xh) ** 2).mean(); corr2 = np.corrcoef(x, xh)[0, 1] ** 2
    print(f"Lloyd-Max, {bits} bit: distortion D = {D:.4f}; share kept (corr^2) = {corr2:.4f}; 1 - D = {1 - D:.4f}; 1/(1 + D) = {1 / (1 + D):.4f};"
          f" rate-distortion floor D >= {4.0 ** -bits:.4f}")
print("k = 20 equal dimensions: bits for lambda = .5/.75/.9/.97 by lambda <= 1 - e^(-2B/k):",
      [round(20 / 2 * math.log2(1 / (1 - l)), 1) for l in (.5, .75, .9, .97)],
      "; by the displayed lambda <= 1/(1 + e^(-2B/k)):", [round(max(0.0, 20 / 2 * math.log2(l / (1 - l))), 1) for l in (.5, .75, .9, .97)])

print("\n## E. memory in model T: the sample mean of b leaves as the key")
Ny = 677_305
for bb, th_ex, meas in ((31, 0.588, 1.33), (125, 0.532, 1.09), (500, 0.475, 1.03)):
    th_pop = (th_ex - 1 / bb) / (1 - 1 / bb)
    r1 = bleaf(Ny, 10, .9, th_ex)[0]; r0 = bleaf(Ny, 10, .9, th_pop)[0]
    print(f"b = {bb}: share with the sample mean {th_ex:.3f} (yahoo, measured), without memory {th_pop:.3f};"
          f" B_leaf ratio leave-out / exact = {r0 / r1:.3f}; measured on yahoo {meas}")

print("\n## F. bracket for a B-bit description of a b-row cell (shares of the parent's within variance; Proposition B)")
def bracket(Bbits, bb, vs_, k_):
    """Rows of a cell: offset S (variance vs_ over k_ equal coordinates) + own part W_i (variance 1 - vs_ over the same
    k_ coordinates). Sample mean M = S + mean W: k_ coordinates of variance (vs_ + (1-vs_)/bb)/k_; the (bb-1) k_
    contrasts each weigh (1-vs_)/(bb k_) in the mean square over the cell's rows.
    returns: a description of the population offset alone; of the sample mean alone; the best of any description."""
    Bn = Bbits * math.log(2); vw_ = 1 - vs_
    pop = vs_ * (1 - math.exp(-2 * Bn / k_))
    mean = (vs_ + vw_ / bb) * (1 - math.exp(-2 * Bn / k_))
    var = np.concatenate([np.full(k_, (vs_ + vw_ / bb) / k_), np.full((bb - 1) * k_, vw_ / (bb * k_))])
    f = lambda lt: 0.5 * np.log(np.maximum(var / math.exp(lt), 1)).sum() - Bn
    lt = brentq(f, -80, math.log(var.max()))
    return pop, mean, 1 - np.minimum(var, math.exp(lt)).sum()
for bb, vs_ in ((31, 0.30), (125, 0.20)):
    for kq in (20, 30):
        Bstar = kq / 2 * math.log2(bb * (vs_ + (1 - vs_) / bb) / (1 - vs_))
        print(f"b = {bb}, offset share {vs_}, {kq} equal coordinates: exact population offset {vs_:.3f}, exact sample mean {vs_ + (1 - vs_) / bb:.3f};"
              f" bits at which the water reaches the rows' own parts, B* = {Bstar:.0f}")
        print("   bits: [population offset, sample mean, any description] " +
              "; ".join("%d: [%.3f, %.3f, %.3f]" % ((B,) + bracket(B, bb, vs_, kq)) for B in (16, 32, 64, 128, 256, 512)))

print("\n## G. Proposition 2.1 on random discrete laws")
viol = 0
for trial in range(2000):
    Kc, nqv, M = 12, 6, 4
    P1 = rng.dirichlet(np.ones(Kc * nqv)).reshape(Kc, nqv)          # law of (C, Q)
    eta = P1.sum(1); pq = P1.sum(0); P0 = np.outer(eta, pq)        # rows distributed as answers
    D = rng.integers(0, M, Kc)
    g = rng.random((M, nqv))                                       # a rule that depends on c through D(c)
    r = (P1 * g[D]).sum(); sh = (P0 * g[D]).sum()
    # coarse partition's Neyman-Pearson curve at share sh
    P1d = np.array([P1[D == d_].sum(0) for d_ in range(M)]); P0d = np.array([P0[D == d_].sum(0) for d_ in range(M)])
    ok = P0d > 0
    lr = np.where(ok, P1d / np.where(ok, P0d, 1), 0).ravel(); o = np.argsort(-lr)
    c0 = np.cumsum(P0d.ravel()[o]); c1 = np.cumsum(P1d.ravel()[o])
    beta = np.interp(sh, np.concatenate([[0], c0]), np.concatenate([[0], c1]))
    viol += r > beta + 1e-12
print("rules above the coarse partition's curve:", viol, "of 2000")
