#!/usr/bin/env python3
"""Exact-rational check of Theorem C3 of referee-cheap-open.md (integer decisions with the group's tables).

A model of the statement, not of the binary: every quantity is a Fraction. Each trial draws a row and a query,
places every error at an extreme its hypothesis allows (the table sum's error at -+delta; the reader's remainder
off by -+(eps + eta eps_b), eps in score units carried by the thresholds, eps_b in table units carried by the
margins), places the threshold t where the integer test holds with equality or just fails, and checks

    IN  =>  est - hh >= t - tol,          OUT  =>  est + psi_l eta X + psi_max h_fix < t
    (so est + psi_l hh < t, and est + hh < t when psi_l >= 1),

with est = q.m + alpha m.r + eta (s_q - alpha s_m) and hh = eta X + h_fix, the estimate and half-width of 1.6.
The margin of a decision is what the certificate has to spare, in steps of eta sigma (0: equality).
Three negative controls drop one ingredient each and must produce violations:
  A. thresholds and margins without |alpha| eps and |alpha| eps_b (the remainder's rounding unaccounted);
  B. the remainder read from centre tables with an error err_m that no term carries (RESULTS 4.3 as listed);
  C. one threshold for every level (the remainder of another level used at this one).

    python3 model_c3.py [trials] [seed]
"""
import sys, random
from fractions import Fraction as F
from math import floor, ceil

def rnd(rng, lo, hi, den=10**6):
    return F(rng.randint(int(lo * den), int(hi * den)), den)

def trial(rng, control=None):
    eta = rnd(rng, 0.001, 3)
    alpha = rnd(rng, -30, 30) if rng.random() < 0.2 else rnd(rng, -1.5, 1.5)
    qm = rnd(rng, -1, 1); mr = rnd(rng, -1, 1)
    hfix = rnd(rng, 0, 0.001); X = rnd(rng, 0, 2)
    psi_max = rng.choice([F(1), F(1), rnd(rng, 0.05, 1), rnd(rng, 1, 5)])
    psi_l = psi_max if rng.random() < 0.5 else psi_max * rnd(rng, 0.1, 1)
    tol = rng.choice([F(0), F(0), rnd(rng, 0, 0.01)])
    sigma = rnd(rng, 1e-6, 1e-3, 10**9)
    delta = sigma * rnd(rng, 0, 40)          # the table sums' allowance (delta-degree of 1.6)
    eps = rng.choice([F(0), rnd(rng, 0, 1e-6, 10**12)])      # the remainder's allowance in score units (thresholds)
    eps_b = rng.choice([F(0), rnd(rng, 0, 1e-5, 10**12)])    # and in table units (margins)
    Theta = rng.randint(0, 2097088)
    Bg = -sigma * rng.randint(0, 2 ** 20) + rnd(rng, -1, 1) * sigma
    side = rng.choice(['in', 'out'])
    # the errors at the extreme that hurts the side under test (or random)
    worst = rng.random() < 0.7
    e_tab = (-delta if side == 'in' else delta) if worst else delta * rnd(rng, -1, 1)
    s_q = sigma * Theta + Bg + e_tab         # so |sigma Theta + Bg - s_q| <= delta   (H1)
    s_m = rnd(rng, -3, 3)
    varpi = mr - eta * s_m
    sgn = (1 if alpha >= 0 else -1)
    tot = eps + eta * eps_b
    e_v = (sgn * tot if side == 'in' else -sgn * tot) if worst else tot * rnd(rng, -1, 1)
    varpi_hat = varpi + e_v                  # |varpi_hat - varpi| <= eps + eta eps_b   (H2)
    extra = F(0)
    if control == 'B':                       # read off quantised centre tables: a further error nobody carries
        extra = (sgn if side == 'in' else -sgn) * rnd(rng, 0, 1e-5, 10**9)
        varpi_hat += extra
    if control == 'C':                       # the remainder of another level
        varpi_hat = mr - eta * (s_m + rnd(rng, -0.5, 0.5))
    ae = F(0) if control == 'A' else abs(alpha) * eps
    ab = F(0) if control == 'A' else abs(alpha) * eps_b
    Rin = ceil((X + delta + ab - Bg) / sigma) + rng.choice([0, 0, 1])
    Rout = ceil((Bg + delta + ab + psi_l * X) / sigma) + rng.choice([0, 0, 1])
    # t placed at the integer test's edge
    if side == 'in':
        # T_in = ceil(K_in / sigma), K_in = (t - tol + h_fix + |alpha| eps - qm - alpha varpi_hat) / eta; equality at K_in/sigma = Theta - Rin
        K = sigma * (Theta - Rin) - rng.choice([F(0), F(0), sigma / 3, -sigma / 7])
        t = K * eta + tol - hfix - ae + qm + alpha * varpi_hat
    else:
        # T_out = floor(K_out / sigma), K_out = (t - psi_max h_fix - |alpha| eps - qm - alpha varpi_hat) / eta; OUT iff Theta + Rout < T_out
        K = sigma * (Theta + Rout + 1) + rng.choice([F(0), F(0), sigma / 3, -sigma / 7])
        t = K * eta + psi_max * hfix + ae + qm + alpha * varpi_hat
    K_in = (t - tol + hfix + ae - qm - alpha * varpi_hat) / eta
    K_out = (t - psi_max * hfix - ae - qm - alpha * varpi_hat) / eta
    T_in = ceil(K_in / sigma); T_out = floor(K_out / sigma)
    IN = Theta - Rin >= T_in
    OUT = Theta + Rout < T_out
    est = qm + alpha * mr + eta * (s_q - alpha * s_m)
    hh = eta * X + hfix
    bad = 0; tight = None
    if IN:
        m = est - hh - (t - tol)
        tight = m
        if m < 0:
            bad += 1
    if OUT:
        m = t - (est + psi_l * eta * X + psi_max * hfix)
        tight = m if tight is None else min(tight, m)
        if m <= 0:
            bad += 1
        if not (est + psi_l * hh < t) or (psi_l >= 1 and not (est + hh < t)):
            bad += 1
    return IN, OUT, bad, (None if tight is None else tight / (eta * sigma))

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    for control in [None, 'A', 'B', 'C']:
        rng = random.Random(seed)
        nin = nout = nbad = 0; least = None; within = 0
        for _ in range(n if control is None else n // 10):
            IN, OUT, bad, tight = trial(rng, control)
            nin += IN; nout += OUT; nbad += bad
            if tight is not None:
                least = tight if least is None else min(least, tight)
                within += (0 <= tight < 2)
        name = {None: 'Theorem C3 as stated', 'A': 'control A (no |alpha| eps, |alpha| eps_b)', 'B': 'control B (centre-table error uncarried)', 'C': 'control C (another level\'s remainder)'}[control]
        print(f"{name}: decisions in {nin}, out {nout}; not implied {nbad}; least margin {float(least):.3g} steps of eta sigma; decisions within 2 steps of the certificate's edge {within}")

if __name__ == '__main__':
    main()
