"""T8: three numbers the claims quote.

(a) The clamp of cos(phi) at 1e-9 (mod.rs:1829): an upper bound on Pr[cos(phi) < 1e-9] for a rise that codes k' of a
    block's m positions (k' >= 16: QUANTUM, mod.rs:229), under the model (y uniform on its sphere).
    cos(phi) >= 2^-8 |y_coded|_1 / (sqrt(k') |y|) >= 2^-8 |y_coded| / (sqrt(k') |y|), and |y_coded|^2 / |y|^2 is
    Beta(k'/2, (m - k')/2), whose lower tail is at most x^(k'/2) / ((k'/2) B(k'/2, (m - k')/2)).
(b) The least tan(phi) at which (1 + 1e-7) covers the f64 evaluation of tan (mod.rs:1829-1830, 1841):
    tau0 = sqrt(1e7 eps), eps = (2 m + 8) 2^-53.
(c) The orthogonality defect of a rotation generated as haar_rotation does (util.rs:298, Householder QR in f64, Q
    accumulated, columns signed), and the error of a product R x in f64: the allowance per block they would need,
    as a multiple of |Delta_j| |y_j|, against the spare of the random term.
"""
import math
import numpy as np


def lbeta(a, b):
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


print("(a) log10 of the bound on Pr[cos(phi) < 1e-9], rise coding k' of m positions")
for m in (96, 128, 256, 288, 1024, 4096):
    row = []
    for kp in (16, 32, 96):
        if kp >= m:
            row.append("   -   ")
            continue
        a, b = kp / 2, (m - kp) / 2
        x = (1e-9 * 256) ** 2 * kp
        row.append(f"{(a * math.log(x) - math.log(a) - lbeta(a, b)) / math.log(10):8.1f}")
    print(f"   m = {m:5d}: k' = 16, 32, 96: ", " ".join(row))

print("(b) tau0 = sqrt(1e7 (2m + 8) 2^-53):", {m: round(math.sqrt(1e7 * (2 * m + 8) * 2.0 ** -53), 6) for m in (96, 128, 256, 288, 1024, 4096)})


def haar(m, rng):
    a = rng.standard_normal((m, m))
    q = np.eye(m)
    rdiag = np.zeros(m)
    for k in range(m):
        nrm = math.sqrt(float(np.sum(a[k:, k] ** 2)))
        alpha = -nrm if a[k, k] >= 0 else nrm
        v = np.zeros(m)
        v[k:] = a[k:, k]
        v[k] -= alpha
        vn = float(np.sum(v[k:] ** 2))
        if vn > 0:
            for j in range(k, m):
                f = 2.0 * float(np.dot(v[k:], a[k:, j])) / vn
                a[k:, j] -= f * v[k:]
            for r in range(m):
                f = 2.0 * float(np.dot(q[r, k:], v[k:])) / vn
                q[r, k:] -= f * v[k:]
        rdiag[k] = a[k, k]
    return q * np.where(rdiag < 0, -1.0, 1.0)[None, :]


print("(c) rotation defect, one draw per size")
rng = np.random.default_rng(3)
for m in (96, 128, 256, 288):
    R = haar(m, rng)
    defect = np.linalg.norm(R.T @ R - np.eye(m), 2)
    x = rng.standard_normal(m)
    y = R @ x
    # the product's error against a long-double evaluation
    yl = (R.astype(np.longdouble) @ x.astype(np.longdouble))
    perr = float(np.linalg.norm((y.astype(np.longdouble) - yl).astype(np.float64)) / np.linalg.norm(x))
    need = defect + 2 * perr
    for c, tanmin in ((6.9, 0.004),):
        spare = 9 * 2.0 ** -24 * c * tanmin / math.sqrt(m - 1)
    print(f"   m = {m}: |R^T R - I|_2 = {defect:.2e}, |fl(R x) - R x| / |x| = {perr:.2e}; needed {need:.2e} |Delta||y|; spare 9 U c tan / sqrt(d) at c = 6.9, tan = 0.004: {spare:.2e} |Delta||y|")
