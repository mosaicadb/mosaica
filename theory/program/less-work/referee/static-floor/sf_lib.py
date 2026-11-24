"""Shared functions for the referee's checks of the static floor (proposals 01 and 02 of less-work).

Everything is small numpy/scipy.  Notation as in proposal 01:
  Phibar            standard normal survival function
  J(rho, eta, xi)   Pr[G1 >= Phibar^-1(eta), G2 >= Phibar^-1(xi)] for standard normals of correlation rho
  floor_share       the equal-cell floor of Theorem 1.3:  Phibar(b),  Pr[G2 >= b | G1 >= a_K] = r
  closed_share      Law (1.2):  Phibar(rho a_K - z_r sqrt(1 - rho^2))
"""
import numpy as np
from scipy.special import ndtr, ndtri
from scipy.optimize import brentq

_GLX, _GLW = np.polynomial.legendre.leggauss(600)
SQ2PI = np.sqrt(2.0 * np.pi)


def Phibar(x):
    return ndtr(-np.asarray(x, dtype=float))


def Phibar_inv(p):
    return -ndtri(np.asarray(p, dtype=float))


def phi(x):
    return np.exp(-0.5 * np.asarray(x, dtype=float) ** 2) / SQ2PI


def J_ab(rho, a, b):
    """Pr[G1 >= a, G2 >= b], correlation rho in (-1, 1); Gauss-Legendre on [a, max(a, 0) + 13]."""
    s = np.sqrt(1.0 - rho * rho)
    lo = max(a, -13.0)
    hi = max(a, 0.0) + 13.0
    g = 0.5 * (hi - lo) * _GLX + 0.5 * (hi + lo)
    w = 0.5 * (hi - lo) * _GLW
    return float(np.sum(w * phi(g) * ndtr(-(b - rho * g) / s)))


def J(rho, eta, xi):
    if eta <= 0.0 or xi <= 0.0:
        return 0.0
    if eta >= 1.0:
        return float(xi)
    if xi >= 1.0:
        return float(eta)
    return J_ab(rho, float(Phibar_inv(eta)), float(Phibar_inv(xi)))


def cond(rho, eta, b):
    """Pr[G2 >= b | G1 >= Phibar^-1(eta)]."""
    return J_ab(rho, float(Phibar_inv(eta)), b) / eta


def floor_share_eta(eta, rho, r):
    """Share Phibar(b) with Pr[G2 >= b | G1 >= Phibar^-1(eta)] = r: Theorem 1.3's floor for cells of mass eta."""
    f = lambda b: cond(rho, eta, b) - r
    b = brentq(f, -14.0, 14.0, xtol=1e-12)
    return float(Phibar(b))


def floor_share(K, rho, r):
    return floor_share_eta(1.0 / K, rho, r)


def ceiling_recall(K, rho, share):
    """K J(1/K, share): the most recall Theorem 1.3 allows K equal cells at a given share."""
    if share <= 0:
        return 0.0
    if share >= 1:
        return 1.0
    return K * J(rho, 1.0 / K, share)


def closed_share(K, rho, r):
    return float(Phibar(rho * Phibar_inv(1.0 / K) - ndtri(r) * np.sqrt(1.0 - rho * rho)))


def kl_bin(r, p):
    r = min(max(r, 1e-300), 1 - 1e-16)
    p = min(max(p, 1e-300), 1 - 1e-16)
    return r * np.log(r / p) + (1 - r) * np.log((1 - r) / (1 - p))


def weak_floor(info, r):
    """Smallest share p <= r with kl(r || p) <= info (the floor of Lemma 1.1 / Proposition 1.2, in its kl form)."""
    if kl_bin(r, 1e-299) <= info:
        return 0.0
    return float(np.exp(brentq(lambda lp: kl_bin(r, np.exp(lp)) - info, np.log(1e-299), np.log(r), xtol=1e-12)))


def frontier(p1, p0):
    """Neyman-Pearson frontier of two finite measures given as flat arrays of atoms (p1 = joint, p0 = product).

    Returns (share, recall) cumulated in decreasing likelihood ratio p1/p0.  The frontier is piecewise linear
    between the returned points (a randomised rule reads the marginal atom with a probability)."""
    lr = p1 / np.maximum(p0, 1e-300)
    o = np.argsort(-lr, kind="stable")
    return np.concatenate([[0.0], np.cumsum(p0[o])]), np.concatenate([[0.0], np.cumsum(p1[o])])


def share_at(sh, rec, r):
    """Least share on a frontier at recall r (linear interpolation = the randomised rule)."""
    return float(np.interp(r, rec, sh))
