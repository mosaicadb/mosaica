"""O8: the rotation in floating point.

haar_rs(G) transcribes haar_rotation (crates/liminal/src/util.rs:298-356) operation for operation: Householder QR of
G in f64, every sum taken left to right from 0.0 (numpy cumsum), f = 2 d / vn, x -= f * v as a rounded product and a
rounded subtraction (Rust does not contract), Q accumulated as Q <- Q H_k row by row, columns negated where the
diagonal of the triangular factor is negative.  The Gaussian generator (ChaCha20 and det_ln, util.rs:262-294) is not
transcribed: G is numpy's, and the bounds do not depend on G.

Checked against exact (80-bit long double: 64-bit significands, errors below 1e-18) arithmetic:
 (a) every step:  |fl(Q H_v) - Q H_v|_F <= beta_n |Q|_F,  beta_n = (4 n + 6) 2^-53, n = m - k   (Lemma O8.1)
 (b) the result:  |Q~ - Q^|_F <= eps_Q(m) = sqrt(m) (exp((2 m^2 + 8 m) 2^-53) - 1), Q^ the exact product of the
     reflectors of the computed vectors; |Q~^T Q~ - I|_2 <= 2 eps_Q + eps_Q^2                    (Claim O8 (a))
 (c) products:    |fl(R x) - R x| <= gamma_m |R|_F |x|, for the left-to-right sum and for numpy's (BLAS)   (O8 (b))
 (d) the block identity:  |<D, w> - <R~ D, fl(R~ w)>| <= (2 eps_Q + eps_Q^2 + eps_P (1 + eps_Q)) |D| |w|   (O8 (c))
     with D and w random, and the pair of singular vectors of R~^T R~ - I that maximises the first term.
Matrices G: Gaussian; nearly rank one; columns scaled over 200 decades; a zero column; triangular; all ones; identity.
Usage: python3 o4_rot.py <seed>
"""
import sys, math
import numpy as np

LD = np.longdouble
UB = 2.0 ** -53


def haar_rs(a, audit=False):
    a = np.array(a, dtype=np.float64)
    m = a.shape[0]
    q = np.eye(m)
    rdiag = np.zeros(m)
    worst_step = 0.0
    for k in range(m):
        nrm = math.sqrt(float(np.cumsum(a[k:, k] * a[k:, k])[-1]))
        alpha = -nrm if a[k, k] >= 0.0 else nrm
        v = a[k:, k].copy()
        v[0] -= alpha
        vn = float(np.cumsum(v * v)[-1])
        if vn > 0.0:
            d = np.cumsum(v[:, None] * a[k:, k:], axis=0)[-1]
            f = 2.0 * d / vn
            a[k:, k:] -= v[:, None] * f[None, :]
            if audit:
                ql = q[:, k:].astype(LD)
                vl = v.astype(LD)
                exact = ql - np.outer(ql @ vl, vl) * (LD(2) / (vl @ vl))
                qn = float(np.sqrt((q.astype(LD) ** 2).sum()))
            d = np.cumsum(q[:, k:] * v[None, :], axis=1)[:, -1]
            f = 2.0 * d / vn
            q[:, k:] -= f[:, None] * v[None, :]
            if audit:
                err = float(np.sqrt(((q[:, k:].astype(LD) - exact) ** 2).sum()))
                worst_step = max(worst_step, err / ((4 * (m - k) + 6) * UB * qn))
        rdiag[k] = a[k, k]
    q = q * np.where(rdiag < 0.0, -1.0, 1.0)[None, :]
    return (q, worst_step) if audit else q


def eps_q(m):
    return math.sqrt(m) * math.expm1((2 * m * m + 8 * m) * UB)


def gamma(k):
    return k * UB / (1 - k * UB)


def spec(x):
    return float(np.linalg.norm(np.asarray(x, dtype=np.float64), 2))


def defect(q):
    ql = q.astype(LD)
    return ql.T @ ql - np.eye(q.shape[0], dtype=LD)


def matrices(rng, m):
    g = rng.standard_normal((m, m))
    yield 'Gaussian', g
    yield 'Gaussian', rng.standard_normal((m, m))
    yield 'nearly rank one', np.outer(rng.standard_normal(m), rng.standard_normal(m)) + 1e-13 * rng.standard_normal((m, m))
    yield 'columns over 200 decades', g * (10.0 ** rng.uniform(-100, 100, m))[None, :]
    z = g.copy()
    z[:, m // 3] = 0.0
    z[:, m - 1] = 0.0
    yield 'two zero columns', z
    yield 'upper triangular', np.triu(g)
    yield 'all ones', np.ones((m, m))
    yield 'identity', np.eye(m)


if __name__ == "__main__":
    rng = np.random.default_rng(int(sys.argv[1]))
    U32 = 2.0 ** -24
    print("eps_Q(m) = sqrt(m) (exp((2 m^2 + 8 m) 2^-53) - 1), eps_P(m) = gamma_m sqrt(m) (1 + eps_Q), need(m) = (3 eps_Q + 2 eps_P) sqrt(m), spare = 0.95 u (own tables) / 2.9 u (combined)")
    for m in (16, 96, 128, 256, 288, 400, 430, 512, 620, 1024, 4096):
        eq = eps_q(m)
        ep = gamma(m) * math.sqrt(m) * (1 + eq)
        need = (3 * eq + 2 * ep) * math.sqrt(m)
        print(f"   m = {m:5d}: eps_Q = {eq:.3e}  eps_P = {ep:.3e}  need = {need:.3e} = {need / U32:.4f} u   covered a priori: own {need <= 0.95 * U32}, combined {need <= 2.9 * U32};  uncoded block: eps_Q + eps_P = {eq + ep:.2e} against 9.9e-8: {eq + ep <= 9.9e-8}")
    print()
    print("     m  matrix G                    worst step / beta_n   |Q~^T Q~ - I|_2   / (2 eps_Q + eps_Q^2)   prod err / (gamma_m |R|_F |x|): sequential, numpy   identity defect / (|D||w|): random, singular pair   / bound   in u/sqrt(m)")
    cnt = dict(matrices=0, steps_bad=0, defect_bad=0, prod=0, prod_bad=0, ident=0, ident_bad=0)
    for m in (16, 96, 128, 256, 288):
        for name, g in matrices(rng, m):
            audit = m <= 128 or name == 'Gaussian'
            r = haar_rs(g, audit)
            ws = None
            if audit:
                r, ws = r
                cnt['steps_bad'] += ws > 1.0
            cnt['matrices'] += 1
            dfl = defect(r)
            dn = spec(dfl)
            eq = eps_q(m)
            bq = 2 * eq + eq * eq
            cnt['defect_bad'] += dn > bq
            rl = r.astype(LD)
            rf = float(np.sqrt((rl * rl).sum()))
            # products
            wp = [0.0, 0.0]
            ep = gamma(m) * math.sqrt(m) * (1 + eq)
            wid = [0.0, 0.0]
            uu, ss, vv = np.linalg.svd(np.asarray(dfl, dtype=np.float64))
            for t in range(12):
                x = rng.standard_normal(m) * 10.0 ** rng.uniform(-3, 3, m) if t % 2 else rng.standard_normal(m)
                dlt = rng.standard_normal(m)
                kind = 0
                if t >= 10:      # the pair that maximises <D, (I - R^T R) w>
                    x, dlt, kind = vv[0].copy(), uu[:, 0].copy(), 1
                xl = x.astype(LD)
                ex = rl @ xl
                xn = float(np.sqrt((xl * xl).sum()))
                yseq = np.cumsum(r * x[None, :], axis=1)[:, -1]
                ynp = r @ x
                for i, yy in enumerate((yseq, ynp)):
                    e = float(np.sqrt(((yy.astype(LD) - ex) ** 2).sum())) / (gamma(m) * rf * xn)
                    wp[i] = max(wp[i], e)
                    cnt['prod'] += 1
                    cnt['prod_bad'] += e > 1.0
                dl = dlt.astype(LD)
                idd = abs(float(dl @ xl - (rl @ dl) @ yseq.astype(LD))) / (float(np.sqrt((dl * dl).sum())) * xn)
                wid[kind] = max(wid[kind], idd)
                cnt['ident'] += 1
                cnt['ident_bad'] += idd > bq + ep * (1 + eq)
            wsx = "      -     " if ws is None else f"{ws:12.4f}"
            print(f"   {m:3d}  {name:26s} {wsx}          {dn:.3e}        {dn / bq:.3e}                 {wp[0]:.4f}  {wp[1]:.4f}                           {wid[0]:.3e}  {wid[1]:.3e}        {max(wid) / (bq + ep * (1 + eq)):.2e}   {max(wid) * math.sqrt(m) / U32:.2e}")
    print("counts:", cnt)
