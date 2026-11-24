"""Referee's estimate of chi = 2 gamma_(n+2) | |V| |X| |_F (Lemma D1) at n = 768, in numpy float64 (a size, not a
proof): does the claim 'chi is of order 1e-9 at n = 768 and condition 227' stand without the un-re-run Rust replica
(../out_basis.txt)?  The basis is int8 times one scale per vector (mod.rs 690-700); X its inverse."""
import numpy as np
rng = np.random.default_rng(5)
ub = 2.0 ** -53
print("    n   condition asked   cond(Vq)   |I - Vq X|_F   | |V||X| |_F      chi        (|q| + |a||m|) rmax for which the excess passes 1e-9 / 3.9e-6")
for n in (128, 384, 768):
    for cond in (1, 30, 227):
        Q1, _ = np.linalg.qr(rng.standard_normal((n, n))); Q2, _ = np.linalg.qr(rng.standard_normal((n, n)))
        V = (Q1 * np.exp(np.linspace(0, np.log(cond), n))) @ Q2 if cond > 1 else Q1
        V = (V / np.linalg.norm(V, axis=0)).astype(np.float32).astype(np.float64)
        vsc = np.abs(V).max(axis=0) / 127.0
        Vq = np.clip(np.round(V / vsc), -127, 127) * vsc
        X = np.linalg.inv(Vq)
        for _ in range(3): X = X @ (2 * np.eye(n) - Vq @ X)
        G = np.linalg.norm(np.abs(Vq) @ np.abs(X))
        g = (n + 2) * ub / (1 - (n + 2) * ub)
        chi = 2 * g * G
        ex = max(chi - 1e-12, 1e-300)
        print(f"{n:5d}   {cond:6d}          {np.linalg.cond(Vq):9.1f}   {np.linalg.norm(np.eye(n) - Vq @ X):.2e}       {G:10.1f}     {chi:.3e}    {1e-9 / ex:8.2f} / {3.9e-6 / ex:10.1f}")
print("|q| >= 2^-1/2 after the query's scaling and rmax <= about 2, so the 1e-9 of NuCut covers the worst-case count only where the first figure is above about 1.5.")

# The observed rounding of z~ at n = 768, condition 227, in exact rationals (the claim's "1.4% of e_inv" is from the
# un-re-run Rust replica): r = x - m with x an f16 row and m an f32 centre, r^ = fl(x - m), z~ = X r^ in f64 (numpy's
# matmul; any order obeys the same bound), eps = r - V z~ exactly, with V = int8 * vsc as exact rationals.
from fractions import Fraction as Fr
import math
n, cond = 768, 227
Q1, _ = np.linalg.qr(rng.standard_normal((n, n))); Q2, _ = np.linalg.qr(rng.standard_normal((n, n)))
V = (Q1 * np.exp(np.linspace(0, np.log(cond), n))) @ Q2
V = (V / np.linalg.norm(V, axis=0)).astype(np.float32).astype(np.float64)
vsc = np.abs(V).max(axis=0) / 127.0
v8 = np.clip(np.round(V / vsc), -127, 127).astype(np.int64)
Vq = v8 * vsc
X = np.linalg.inv(Vq)
for _ in range(3): X = X @ (2 * np.eye(n) - Vq @ X)
T = Vq @ X
e_inv = math.sqrt(float(((T - np.eye(n)) ** 2).sum())) * (1.0 + 1e-6) + 1e-12
worst = 0.0
for kind in range(8):
    m = rng.standard_normal(n); m = (m / np.linalg.norm(m) * 0.9).astype(np.float32).astype(np.float64)
    if kind % 4 == 0: d = rng.standard_normal(n) * 0.02
    elif kind % 4 == 1: d = V[:, kind] * 0.3                    # along a basis vector
    elif kind % 4 == 2: d = np.linalg.svd(X)[2][0] * 0.3        # the direction X stretches most
    else: d = rng.standard_normal(n) * 1e-4
    x = (m / np.linalg.norm(m) + d); x = (x / np.linalg.norm(x)).astype(np.float16).astype(np.float64)
    rh = x - m
    z = X @ rh
    r = [Fr(float(a)) - Fr(float(b)) for a, b in zip(x, m)]
    zx = [Fr(float(v)) for v in z]; sc = [Fr(float(v)) for v in vsc]
    zs = [zx[c] * sc[c] for c in range(n)]
    eps2 = Fr(0); r2 = Fr(0)
    for i in range(n):
        acc = Fr(0)
        row = v8[i]
        for c in range(n): acc += int(row[c]) * zs[c]
        e = r[i] - acc; eps2 += e * e; r2 += r[i] * r[i]
    ratio = math.sqrt(float(eps2 / r2)) / e_inv
    worst = max(worst, ratio)
print(f"n = {n}, condition {np.linalg.cond(Vq):.0f}: e_inv = {e_inv:.3e}; 8 rows in exact rationals, largest |eps| / (e_inv |r|) = {worst:.4f}  (claim: 0.014 in the Rust replica; no row above e_inv)")
