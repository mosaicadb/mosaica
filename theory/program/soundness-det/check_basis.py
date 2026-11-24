#!/usr/bin/env python3
"""Item 4 (defect 7): the rounding of z = fl(X r) against e_inv, a numpy transcription [model] of mod.rs quant_basis
(lines 705-755: int8 basis with one scale per vector, Newton-Schulz inverse from the transpose or from an inverse,
e_inv = defect (1 + 1e-6) + 1e-12) and of rows_of's z = X r (mod.rs 1626-1629), with eps = r - V z in exact rationals.
numpy's matrix products stand for dgemm; the bound of Lemma D1 holds for any summation order.
Lemma D1: |eps| / |r| <= e_inv - 1e-12 + chi,  e_z = 2 g_(n+2) | |V| |X| |_F,  g_k = k ub / (1 - k ub) (the column chi; CLAIMS.md writes e_z).
Columns: the largest |eps| / (e_inv |r|) over the rows, rows above e_inv, rows above the bound of Lemma D1, and chi
against the 1e-12 of e_inv (chi <= 1e-12 is condition C7 under which e_inv is a proved bound)."""
import math, sys
import numpy as np
from fractions import Fraction as F
from fl32 import ub
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 13)
def basis(n, cond):
    a, _ = np.linalg.qr(rng.standard_normal((n, n))); b, _ = np.linalg.qr(rng.standard_normal((n, n)))
    sv = np.exp(np.linspace(-0.5, 0.5, n) * math.log(cond)) if cond > 1 else np.ones(n)
    v = (a * sv) @ b.T
    vsc = np.abs(v).max(0) / 127.0
    v8 = np.rint(v / vsc)
    return v8 * vsc, v8, vsc
def quant_inverse(vq):
    n = len(vq); eye = np.eye(n)
    defect = lambda t: math.sqrt(((t - eye) ** 2).sum())
    x = vq.T.copy()
    if defect(vq @ x) > 0.5: x = np.linalg.inv(vq)
    for _ in range(8):
        t = vq @ x
        if defect(t) < 1e-13: break
        x = x @ (2 * eye - t)
    return x, defect(vq @ x) * (1 + 1e-6) + 1e-12
print("    n     cond      e_inv   worst |eps|/(e_inv |r|)   rows > e_inv   rows > Lemma D1      chi     chi <= 1e-12")
tot = over = over_d1 = 0
for n in (16, 32, 64, 128):
    for cond in (1, 30, 227, 10000, 1000000):
        vq, v8, vsc = basis(n, cond)
        x, e_inv = quant_inverse(vq)
        G = math.sqrt(((np.abs(vq) @ np.abs(x)) ** 2).sum())
        gam = (n + 2) * ub / (1 - (n + 2) * ub)
        chi = 2 * gam * G
        VF = [[F(float(vq[i, c])) for c in range(n)] for i in range(n)]
        rows = 120 if n <= 64 else 40
        worst = 0.0; nover = nd1 = 0
        usv = np.linalg.svd(vq)
        for t in range(rows):
            kind = t % 5
            if kind == 0: r = rng.standard_normal(n); r /= np.linalg.norm(r); r *= rng.uniform(0.2, 1.2)
            elif kind == 1: r = vq[:, rng.integers(n)] * rng.uniform(0.1, 1.0)           # z close to a unit vector
            elif kind == 2: r = usv[0][:, -1] * rng.uniform(0.2, 1.0)                    # the direction X stretches most
            elif kind == 3: r = usv[0][:, 0] * 1e-6                                      # a tiny residual
            else: r = np.sign(rng.standard_normal(n)) * 2.0 ** -rng.integers(0, 3, n) / math.sqrt(n)
            r = r.astype(np.float16).astype(np.float64) - (rng.integers(-127, 128, n) * 2.0 ** -12).astype(np.float32)   # f16 row less an f32 centre, exact in f64
            z = x @ r
            rf = [F(float(t_)) for t_ in r]; zf = [F(float(t_)) for t_ in z]
            e2 = sum((rf[i] - sum(VF[i][c] * zf[c] for c in range(n))) ** 2 for i in range(n))
            r2 = sum(t_ * t_ for t_ in rf)
            if r2 == 0: continue
            ratio = math.sqrt(float(e2 / r2))
            tot += 1; worst = max(worst, ratio / e_inv)
            nover += ratio > e_inv; nd1 += ratio > e_inv - 1e-12 + chi
        over += nover; over_d1 += nd1
        print(f"  {n:4d} {cond:8d}  {e_inv:.3e}   {worst:.4f}                    {nover:4d}           {nd1:4d}           {chi:.3e}   {chi <= 1e-12}")
print(f"{tot} rows in exact rationals; |eps| above e_inv |r|: {over}; above the bound of Lemma D1: {over_d1}")
print("for scale: at n = 768 and condition 227 the prior run's replica (out_basis.txt, not re-run) has (n+2) ub | |V||X| |_F = 8.9e-10, so chi = 1.8e-9")
