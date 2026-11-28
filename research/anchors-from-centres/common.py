# Shared pieces of the anchor study (PLAN.md): data layout, spherical k-means, the band's support function cap_c, and
# the anchor sets. Everything is counted, nothing timed.
#
# Data layout under DATA (env ANCHORS_DATA, default /home/user/data/anchors):
#   <ds>/corpus16.npy      N x n f16 unit rows (the largest size's corpus, in the suite's row order)
#   <ds>/level.npy         N uint8: the smallest nested size that contains the row (LAION); absent for one-size sets
#   <ds>/sizes.json        [{"name", "N"}] nested sizes, smallest first
#   <ds>/queries.npy       nq x n f64 unit queries; <ds>/query_kinds.json their kinds
#   <ds>/learn_<kind>.npy  query-distribution samples, disjoint from the queries (query-sample anchors are fitted here)
#   <ds>/fit_<size>_s<S>_<seed>/   centres.npy (K x n f64 unit), assign.npy (int32), ahat.npy (f64 x.mhat), meta.json
import json
import os

import faiss
import numpy as np

DATA = os.environ.get("ANCHORS_DATA", "/home/user/data/anchors")
CHUNK = 262144


def unit(M):
    M = np.asarray(M, dtype=np.float64)
    return M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-300)


def ds_dir(ds):
    return os.path.join(DATA, ds)


def sizes(ds):
    return json.load(open(os.path.join(ds_dir(ds), "sizes.json")))


def corpus(ds):
    return np.load(os.path.join(ds_dir(ds), "corpus16.npy"), mmap_mode="r")


def rows_of(ds, size_index):
    """Row ids of the nested size (all rows when the set has one size)."""
    p = os.path.join(ds_dir(ds), "level.npy")
    if not os.path.exists(p):
        return np.arange(corpus(ds).shape[0])
    return np.flatnonzero(np.load(p) <= size_index)


def queries(ds):
    d = ds_dir(ds)
    return np.load(os.path.join(d, "queries.npy")), json.load(open(os.path.join(d, "query_kinds.json")))


def chunks(X, rows, size=CHUNK):
    """(start, f32 block) over X[rows] in order."""
    for s in range(0, len(rows), size):
        r = rows[s:s + size]
        if len(r) and r[-1] - r[0] == len(r) - 1:
            yield s, np.asarray(X[r[0]:r[-1] + 1], dtype=np.float32)
        else:
            yield s, np.asarray(X[r], dtype=np.float32)


def rule_s(N):
    """Rows per cluster under study B's rule (research/leaves/REPORT.md): max(1,500, sqrt N)."""
    return max(1500, int(round(np.sqrt(N))))


def skmeans(P, k, seed, niter=20, max_pts=256):
    """Spherical k-means (faiss), unit f64 centres. faiss trains on at most max_pts x k points, as its default."""
    P32 = np.ascontiguousarray(P, dtype=np.float32)
    if k >= len(P32):
        return unit(P32)
    km = faiss.Kmeans(P32.shape[1], k, niter=niter, spherical=True, seed=seed, max_points_per_centroid=max_pts,
                      verbose=False)
    km.train(P32)
    return unit(km.centroids)


def nearest(C, V, k=1):
    """For each row of V, the index (and score) of the row of C with the largest dot product."""
    ix = faiss.IndexFlatIP(C.shape[1])
    ix.add(np.ascontiguousarray(C, dtype=np.float32))
    D, I = ix.search(np.ascontiguousarray(V, dtype=np.float32), k)
    return (I[:, 0], D[:, 0]) if k == 1 else (I, D)


# --- the band's support function ---------------------------------------------------------------------------------
# Omega_c = {x : |x| <= R, alo <= x.mhat <= ahi}. For a vector u with c1 = u.mhat and s = |u_m| >= 0,
# cap(u) = max over a in [alo, ahi] of c1 a + s sqrt(R^2 - a^2): concave in a, maximised at R c1 / |u| clipped.

def cap(c1, s, alo, ahi, R):
    nu = np.sqrt(c1 * c1 + s * s)
    a = np.where(nu > 0, R * c1 / np.where(nu > 0, nu, 1.0), 0.0)
    a = np.clip(a, alo, ahi)
    return c1 * a + s * np.sqrt(np.maximum(R * R - a * a, 0.0))


def split(u, mhat):
    """(c1, s) of u (vectors, rows) against each centre direction: c1 = u.mhat, s = |u - c1 mhat|. u: m x n, mhat:
    K x n -> m x K arrays."""
    c1 = u @ mhat.T
    nn = np.einsum("ij,ij->i", u, u)[:, None]
    return c1, np.sqrt(np.maximum(nn - c1 * c1, 0.0))


# --- anchor sets ----------------------------------------------------------------------------------------------------

def fps(C, A, seed):
    """Farthest-point sampling of the rows of C (unit): A indices, greedily maximising the least angle."""
    rng = np.random.default_rng(seed)
    pick = [int(rng.integers(len(C)))]
    best = C @ C[pick[0]]
    for _ in range(A - 1):
        i = int(np.argmin(best))
        pick.append(i)
        best = np.maximum(best, C @ C[i])
    return np.array(pick)


def anchor_sets(centres, A_list, seed, learn=None, q_list=(64, 256)):
    """{name: (A' x n unit anchors, centre ids or None)} for each construction and A (A <= K)."""
    K = len(centres)
    out = {}
    rng = np.random.default_rng(seed)
    for A in A_list:
        if A >= K:
            continue
        km = skmeans(centres, A, seed)
        out[f"kmeans-{A}"] = (km, None)
        ids = np.unique(nearest(centres, km)[0])
        out[f"snapped-{A}"] = (centres[ids], ids)
        ids = fps(centres, A, seed)
        out[f"fps-{A}"] = (centres[ids], ids)
        ids = np.sort(rng.choice(K, A, replace=False))
        out[f"random-{A}"] = (centres[ids], ids)
    out[f"centres-{K}"] = (centres, np.arange(K))
    for kind, L in (learn or {}).items():
        for A in q_list:
            out[f"query-{kind}-{A}"] = (skmeans(L, A, seed), None)
    return out


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)
