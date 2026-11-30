"""First stages over the cluster centres, and their price per query.

Every first stage gives an estimate of q.m_c for all K centres; the caller ranks the clusters by estimate + 3 sigma_c,
scores the best R in full (the stored int8 centres) and orders those by the exact key. The estimates:

  int8      the stored centres themselves (fit.py's rule: one scale per centre, max |m| / 127): the reference
  sketch    the first r coordinates of m - mbar in the centres' principal basis, int8 with one scale per coordinate
            (no per-centre scalar), r = 32 or 64 (layered.md section 6; mbar the count-weighted mean of the centres,
            which is the data mean). `sketchf`: the same in float, as scaling.py scored it
  pq4 / pq8 a product quantiser of m - mbar trained on the K centres (faiss, 16 or 256 codewords per sub-block,
            B bytes a centre = 2B or B sub-blocks), on the raw coordinates or (`pca`) in the centres' principal basis
            with the coordinates dealt round-robin to the sub-blocks so each holds a like share of the variance
  ours      the index's nested scalar code applied to the centres: z_i = (m - mbar).v_i / sqrt(lam_i) in the
            principal basis, each coordinate coded additively as a tree field on Gaussian (Lloyd-Max) centroids of
            depth 1, 2 or 4, then 1-bit residual stages (+-delta_j, delta_j the mean |residual| over the centres), bits
            given greedily to the largest gain per bit in sum_i lam_i Q_i D_i(b_i), Q_i the profile (mean square of
            q.v_i): `iso` Q_i = 1, `data` corpus rows as pseudo-queries, `qs` a held-out query sample. The sketch is
            this code with 8 uniform bits on the top r coordinates and none elsewhere.

Prices are modelled from rates measured elsewhere in the repository (RATES below); nothing is timed here.
"""
import numpy as np

# ------------------------------------------------------------------------------------------------ rates (ns)
# low / high per unit, with their sources (see REPORT.md, "Rates used")
RATES = {
    # an int8 multiply-add, per byte of an int8 row: 22 ns for a d = 512 centre (research/visit-order/hierarchy/
    # theory.md section 1, BioCLIP-2 reports) .. 86 ns for an n = 768 int8 centre dot (research/design-review/REPORT.md
    # table 1.1, bench.c)
    "int8_B": (22.0 / 512, 86.0 / 768),
    # a 4-bit fast-scan lookup, per byte of code: 2.7 ns per 25-byte code with per-list overhead (faiss IVF-PQ fast
    # scan, research/design-studies/clusters/REPORT.txt) .. 7.0 ns per 32-byte code (nibble-table pshufb,
    # research/design-review/REPORT.md table 1.1)
    "nib_B": (2.7 / 25, 7.0 / 32),
    # an 8-bit table lookup and add, per byte of code: 18.4 ns per 32-byte code (byte-table accumulate,
    # research/design-review/REPORT.md table 1.1); high: x1.5 for tables past L1 (assumed, no measurement)
    "byte_B": (18.4 / 32, 1.5 * 18.4 / 32),
    # the selection over K first-stage keys (a threshold or partial sort): no measured rate; assumed 1 .. 3 ns a centre
    "select": (1.0, 3.0),
}


def price(cost, which, rates=None):
    """Modelled ns per query for a cost dict (counts per query), at the low (0) or high (1) rates."""
    r = {k: v[which] for k, v in (rates or RATES).items()}
    return (cost.get("int8_bytes", 0) * r["int8_B"] + cost.get("nib_bytes", 0) * r["nib_B"]
            + cost.get("byte_bytes", 0) * r["byte_B"] + cost.get("select", 0) * r["select"]
            + cost.get("macs", 0) * r["int8_B"])


# ------------------------------------------------------------------------------------------------ the space

class Space:
    """mbar (count-weighted mean of the centres = the data mean), Vt (principal basis of the centres, count-weighted
    as in scaling.py), P = (C - mbar) Vt' (K x rank), lam (variance of each coordinate over the K centres)."""

    def __init__(self, C, cnt):
        C = C.astype(np.float64)
        w = cnt / cnt.sum()
        self.mbar = w @ C
        _, sv, Vt = np.linalg.svd((C - self.mbar) * np.sqrt(w)[:, None], full_matrices=False)
        self.Vt = Vt
        self.P = (C - self.mbar) @ Vt.T
        self.lam = np.maximum(self.P.var(0), 1e-30)
        self.evr = (sv ** 2).cumsum() / (sv ** 2).sum()
        self.K, self.n = C.shape


# ------------------------------------------------------------------------------------------------ candidates

def int8_rows(C):
    """fit.py's stored centres: one scale per centre."""
    sc = np.abs(C).max(1) / 127
    sc[sc == 0] = 1
    return (np.round(C / sc[:, None]) * sc[:, None]).astype(np.float32)


def full_cost(K, n):
    return dict(int8_bytes=K * n, bytes=K * (n + 4))


def survivors_cost(R, n):
    return dict(int8_bytes=R * n, bytes=R * (n + 4))


def sketch(sp, r, quant=True):
    """Returns the K x n float matrix M such that the estimate is Q (M)' + Q.mbar, and the cost before survivors."""
    Pr = sp.P[:, :r]
    if quant:
        s = np.abs(Pr).max(0) / 127
        s[s == 0] = 1
        Pr = np.round(Pr / s) * s
    M = Pr @ sp.Vt[:r]
    cost = dict(int8_bytes=sp.K * r, macs=r * sp.n, select=sp.K, bytes=sp.K * r + r * sp.n + 4 * r)
    return M, cost, dict(r=r, coords=r)


def _lloyd_gauss(L, iters=200):
    x = np.linspace(-8, 8, 160_001)
    p = np.exp(-x * x / 2)
    c = np.linspace(-1.5, 1.5, L) if L > 1 else np.zeros(1)
    for _ in range(iters):
        b = (c[1:] + c[:-1]) / 2
        idx = np.searchsorted(b, x)
        c = np.bincount(idx, weights=p * x, minlength=L) / np.bincount(idx, weights=p, minlength=L)
    return c


GAUSS = {t: _lloyd_gauss(2 ** t) for t in (1, 2, 4)}


def _code_coord(z, b):
    """Reconstruction of the values z (unit variance) under b bits: tree depth 1, 2 or 4 (b = 3: depth 2 and one stage),
    then 1-bit residual stages, each +-(mean |residual|)."""
    if b == 0:
        return np.zeros_like(z)
    t = 4 if b >= 4 else (2 if b >= 2 else 1)
    lv = GAUSS[t]
    rec = lv[np.searchsorted((lv[1:] + lv[:-1]) / 2, z)]
    for _ in range(b - t):
        e = z - rec
        d = np.abs(e).mean()
        rec = rec + np.where(e >= 0, d, -d)
    return rec


def ours(sp, B, prof=None, bmax=12):
    """The nested scalar code at B bytes a centre. prof: Q_i (mean square of q.v_i), None for isotropic."""
    rank = sp.P.shape[1]
    Z = sp.P / np.sqrt(sp.lam)
    Qi = np.ones(rank) if prof is None else prof[:rank]
    w = sp.lam * Qi
    D = np.ones((rank, bmax + 1))  # D[i, b]: mean square error of z_i under b bits
    cache = {}
    for i in range(rank):
        for b in range(1, bmax + 1):
            rec = _code_coord(Z[:, i], b)
            cache[i, b] = rec
            D[i, b] = ((Z[:, i] - rec) ** 2).mean()
        D[i, 0] = (Z[:, i] ** 2).mean()
    bits = np.zeros(rank, int)
    left = 8 * B
    while left > 0:
        best, bi, bs = -1.0, -1, 0
        for step in (1, 2):
            if step > left:
                continue
            ok = bits + step <= bmax
            g = np.where(ok, w * (D[np.arange(rank), bits] - D[np.arange(rank), np.minimum(bits + step, bmax)]) / step, -1)
            i = int(np.argmax(g))
            if g[i] > best + 1e-15:
                best, bi, bs = g[i], i, step
        if bi < 0:
            break
        bits[bi] += bs
        left -= bs
    used = np.flatnonzero(bits)
    R = np.zeros_like(sp.P)
    for i in used:
        R[:, i] = cache[i, bits[i]] * np.sqrt(sp.lam[i])
    p = int(used.max()) + 1 if len(used) else 0  # the query is projected on the first p directions
    M = R[:, :p] @ sp.Vt[:p]
    units = 2 * B
    cost = dict(nib_bytes=sp.K * B, macs=p * sp.n + 16 * units, select=sp.K,
                bytes=sp.K * B + p * sp.n + 16 * units * 4)
    hist = np.bincount(bits, minlength=bmax + 1)
    return M, cost, dict(coords=int(len(used)), p=p, bits_hist={int(b): int(c) for b, c in enumerate(hist) if c and b})


def pq(sp, B, nbits, space="raw", seed=1):
    import faiss
    M_ = 8 * B // nbits
    if space == "raw":
        X = (sp.P @ sp.Vt)  # = C - mbar
        perm = None
    else:
        X = sp.P
        rank = X.shape[1]
        perm = np.argsort(np.arange(rank) % M_, kind="stable")  # round-robin: sub-block j holds j, j+M, j+2M, ...
        X = X[:, perm]
    d = X.shape[1]
    dp = -(-d // M_) * M_
    Xp = np.zeros((len(X), dp), np.float32)
    Xp[:, :d] = X
    q = faiss.ProductQuantizer(dp, M_, nbits)
    q.cp.seed = seed
    q.cp.niter = 25
    q.cp.min_points_per_centroid = 1
    q.train(Xp)
    Xh = q.decode(q.compute_codes(Xp))[:, :d].astype(np.float64)
    if space == "raw":
        M = Xh
        macs_proj = 0
    else:
        Ph = np.zeros_like(sp.P)
        Ph[:, perm] = Xh
        M = Ph @ sp.Vt
        macs_proj = sp.n * sp.n  # the query rotated into the full basis
    ncw = 2 ** nbits
    cost = dict(macs=macs_proj + ncw * dp, select=sp.K,
                bytes=sp.K * B + ncw * dp * 4 + (sp.n * sp.n if space != "raw" else 0))
    cost["nib_bytes" if nbits == 4 else "byte_bytes"] = sp.K * B
    return M, cost, dict(subblocks=M_, subdim=dp // M_)
