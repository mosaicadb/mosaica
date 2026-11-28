# Visible sets between random and region: 25% of the rows, each cluster's share proportional to exp(alpha z_c), z_c
# the cluster centroid's projection on one random direction, standardised over the clusters (a spatially smooth
# tilt: alpha 0 is random-25; large alpha keeps a half-space, region-like). Rows drawn independently at their
# cluster's share (capped at 1). For each alpha: the set, its dispersion over the clusters (oneprice::dispersion), and
# the test queries' visible top 100 (f32 products, as truth.py).
#   python3 tilt.py <name> <kind>  ->  W2/<name>/tilt_<kind>.npz (vis_<set>, nvis_<set>, disp_<set>, test_truth_<set>)
import sys
import numpy as np
from common2 import PREP, W1, W2, log, query_sets

name, kind = sys.argv[1], sys.argv[2]
ALPHAS = [0.03, 0.06, 0.12, 0.25, 0.5, 1.0]   # dispersion about 1 + 333 alpha^2 at 1,000 rows a cluster
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
N = X.shape[0]
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
nc, ecl = St["nc"].astype(np.int64), St["ecl"].astype(np.int64)
K = len(nc)
cen = np.zeros((K, X.shape[1]))
for b in range(0, N, 200_000):
    np.add.at(cen, ecl[b:b + 200_000], np.asarray(X[b:b + 200_000], np.float64))
cen /= np.maximum(nc, 1)[:, None]
rng = np.random.default_rng(20261128)
u = rng.standard_normal(X.shape[1]); u /= np.linalg.norm(u)
z = cen @ u
z = (z - z.mean()) / z.std()
res = {}
vis = {}
for a in ALPHAS:
    f = f"tilt-{a:g}"
    w = np.exp(a * z)               # alpha: the sd of the log share over the clusters
    pc = np.minimum(0.25 * w / (w * nc).sum() * nc.sum(), 1.0)
    keep = rng.random(N) < pc[ecl]
    v = np.bincount(ecl[keep], minlength=K)
    p = v.sum() / N
    disp = float((((v - p * nc) ** 2) / (p * (1 - p) * nc))[nc > 0].mean())
    vis[f] = keep
    res[f"vis_{f}"] = np.flatnonzero(keep).astype(np.int32)
    res[f"nvis_{f}"] = v
    res[f"disp_{f}"] = disp
    log(f, "share", round(p, 4), "dispersion", round(disp, 2), "clusters holding none", int((v == 0).sum()))
Q = query_sets(name)[kind]["test"][0].astype(np.float32)
for f in vis:
    res[f"test_truth_{f}"] = np.full((len(Q), 100), -1, np.int32)
for b in range(0, len(Q), 100):
    S = np.concatenate([Q[b:b + 100] @ np.asarray(X[i:i + 200_000], np.float32).T for i in range(0, N, 200_000)], 1)
    for f, keep in vis.items():
        sv = np.where(keep[None, :], S, -np.inf)
        t = np.argpartition(-sv, 100, axis=1)[:, :100]
        o = np.argsort(-np.take_along_axis(sv, t, 1), axis=1, kind="stable")
        res[f"test_truth_{f}"][b:b + 100] = np.take_along_axis(t, o, 1)
    log("truth", b + len(S))
np.savez(f"{W2}/{name}/tilt_{kind}.npz", **res)
log("written")
