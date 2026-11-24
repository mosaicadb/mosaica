"""Referee's check of O8 (a), (b): util.rs:298-356 haar_rotation transcribed (f64, sums left to right over i, no
fused operation; numpy only vectorises across independent rows or columns, which keeps each sum's order), on
Gaussian matrices from numpy's generator (not the code's DetGauss).  Reference arithmetic: numpy longdouble (80-bit)."""
import math, sys
import numpy as np
UB = 2.0 ** -53
assert np.finfo(np.longdouble).eps < 2e-19


def haar(G):
    m = G.shape[0]
    a = G.copy(); q = np.eye(m); rdiag = np.zeros(m)
    for k in range(m):
        nrm = 0.0
        for i in range(k, m):
            nrm += a[i, k] * a[i, k]
        nrm = math.sqrt(nrm)
        alpha = -nrm if a[k, k] >= 0.0 else nrm
        v = np.zeros(m); v[k:] = a[k:, k]; v[k] -= alpha
        vn = 0.0
        for i in range(k, m):
            vn += v[i] * v[i]
        if vn > 0.0:
            d = np.zeros(m - k)
            for i in range(k, m):
                d += v[i] * a[i, k:]            # per column j: left to right in i
            f = 2.0 * d / vn
            a[k:, k:] -= np.outer(v[k:], f)     # a[i][j] -= f_j * v_i : product rounded, then the subtraction
            d = np.zeros(m)
            for i in range(k, m):
                d += q[:, i] * v[i]
            f = 2.0 * d / vn
            q[:, k:] -= np.outer(f, v[k:])
        rdiag[k] = a[k, k]
    q[:, rdiag < 0.0] *= -1.0
    return q


def epsQ(m):
    return math.sqrt(m) * math.expm1((2 * m * m + 8 * m) * UB)


rng = np.random.default_rng(int(sys.argv[1]))
print("   m  draw   |R^T R - I|_2 (80-bit)   2 eps_Q + eps_Q^2   ratio      largest |fl(Rx) - Rx| / (gamma_m |R|_F |x|) over 50 x")
for m in (16, 96, 128, 288):
    for draw in range(2):
        R = haar(rng.standard_normal((m, m)))
        RL = R.astype(np.longdouble)
        defect = float(np.linalg.norm(np.array(RL.T @ RL - np.eye(m, dtype=np.longdouble), dtype=np.float64), 2))
        bound = 2 * epsQ(m) + epsQ(m) ** 2
        gm = m * UB / (1 - m * UB)
        worst = 0.0
        for _ in range(50):
            x = rng.standard_normal(m)
            y = np.zeros(m)
            for b in range(m):
                y += R[:, b] * x[b]            # left to right
            ex = RL @ x.astype(np.longdouble)
            err = float(np.linalg.norm(np.array(y.astype(np.longdouble) - ex, dtype=np.float64)))
            worst = max(worst, err / (gm * np.linalg.norm(R) * np.linalg.norm(x)))
        print("%4d  %d      %.3e                %.3e           %.2e   %.4f   %s" % (m, draw, defect, bound, defect / bound, worst, "EXCEEDED" if defect > bound or worst > 1 else ""))
print("eps_Q: " + ", ".join("m = %d: %.3e" % (m, epsQ(m)) for m in (96, 128, 256, 288)))
u = 2.0 ** -24
for m in (96, 128, 256, 288, 430, 438, 439, 620, 636, 637):
    eq = epsQ(m); ep = m * UB / (1 - m * UB) * math.sqrt(m) * (1 + eq)
    print("   m = %4d: sqrt(m) (3 eps_Q + 2 eps_P) = %.4f u" % (m, math.sqrt(m) * (3 * eq + 2 * ep) / u))
for m in (3000, 3318, 3319):
    eq = epsQ(m); ep = m * UB / (1 - m * UB) * math.sqrt(m) * (1 + eq)
    print("   m = %4d: eps_Q + eps_P = %.4e (uncoded blocks need <= 1.4e-7)" % (m, eq + ep))
