# Exact truth under every visible set, and what the stage-2 variant reads first, for one dataset's query kind (f32
# products of the queries with the corpus, in blocks).
# Per visible set (common_f.SETS) and test query: the visible rows' top DEPTH entity ids (-1 past the visible rows);
# per fixed set the visible rows a cluster holds; for the in-cluster sets each cluster's threshold score per query
# (bottom-25: the ceil(n_c / 4)-th lowest score of the cluster, visible at or below it; top-25: the ceil(n_c / 4)-th
# highest, visible at or above it; e2e `StressFilter::InCluster` of the region25 study).
# Stage 2 reads first, per query and set, the 8 clusters holding a visible row of largest mu + 4 rad s (the library's
# mu_c and cheap spread, export_f.py), in that order; for each the visible rows' count, sum and sum of squares of
# z = (s - mu_c) / sigma_c (the library's sigma, as today's reader's moments, `KnnReader::visit_z`) and its 10 best
# visible scores. Training queries: unfiltered only (the calibration's), a corpus-row query's own row not visible.
#   python3 truth.py <name> <kind>  ->  WORK/<name>/truth_<kind>.npz
import os, sys
import numpy as np
from common_f import PREP, WORK, SETS, FIXED, INCL, DEPTH, log, query_sets, incl_count

name, kind = sys.argv[1], sys.argv[2]
J = 8
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
N = X.shape[0]
St = np.load(f"{WORK}/{name}/stats_{kind}.npz")
nc, ecl = St["nc"].astype(np.int64), St["ecl"].astype(np.int64)
K = len(nc)
perm = np.argsort(ecl, kind="stable")
starts = np.r_[0, np.cumsum(nc)]
cl_of_perm = np.repeat(np.arange(K), nc)
mq = incl_count(nc)
d = query_sets(name)[kind]
vis = {f: np.zeros(N, bool) for f in FIXED}
for f in FIXED:
    vis[f][np.load(f"{WORK}/{name}/vis_{f}.npy")] = True
nvis = {f: np.bincount(ecl[vis[f]], minlength=K) for f in FIXED}
for f in INCL:
    nvis[f] = mq
nvis["none"] = nc
Xc = np.empty((N, X.shape[1]), np.float32)        # corpus in cluster order
for b in range(0, N, 200_000):
    Xc[b:b + 200_000] = X[perm[b:b + 200_000]]
log("corpus in cluster order", Xc.shape)


def top_ids(sv, depth):
    """Ids (perm positions) of the depth largest finite values, best first; -1 past them."""
    t = np.argpartition(-sv, depth)[:depth]
    t = t[np.argsort(-sv[t], kind="stable")]
    return np.where(np.isfinite(sv[t]), t, -1)


def run(role, sets, selfid=None):
    Q = d[role][0].astype(np.float32)
    nq = len(Q)
    MU, SD, RS = St[f"MU_{role}"], St[f"SD_{role}"], St[f"RS_{role}"]
    out = {f"truth_{f}": np.full((nq, DEPTH), -1, np.int32) for f in sets}
    for f in sets:
        out[f"J_{f}"] = np.zeros((nq, J), np.int32)
        out[f"zm_{f}"] = np.zeros((nq, J, 3))
        out[f"top_{f}"] = np.full((nq, J, 10), -np.inf, np.float32)
    if any(f in INCL for f in sets):
        out["thr_bottom-25"] = np.zeros((nq, K))
        out["thr_top-25"] = np.zeros((nq, K))
    selfpos = None
    if selfid is not None:
        inv = np.empty(N, np.int64); inv[perm] = np.arange(N)
        selfpos = inv[selfid]
    B = 100
    for b in range(0, nq, B):
        S = Q[b:b + B] @ Xc.T                       # f32, cluster order
        for i in range(S.shape[0]):
            qi = b + i
            s = S[i].astype(np.float64)
            if selfpos is not None:
                s[selfpos[qi]] = -np.inf
            masks = {}
            if any(f in INCL for f in sets):
                lo, hi = s.min(), s.max()
                o = np.argsort(cl_of_perm * (hi - lo + 1.0) + (s - lo))   # by cluster, then score
                # midpoints between the last visible score and the next (robust to the rounding of another product)
                full = mq >= nc
                nb = np.minimum(starts[:-1] + mq, N - 1)
                tb = np.where(full, np.inf, 0.5 * (s[o[starts[:-1] + mq - 1]] + s[o[nb]]))
                nt = np.maximum(starts[1:] - mq - 1, 0)
                tt = np.where(full, -np.inf, 0.5 * (s[o[starts[1:] - mq]] + s[o[nt]]))
                out["thr_bottom-25"][qi], out["thr_top-25"][qi] = tb, tt
                masks["bottom-25"] = s <= tb[cl_of_perm]
                masks["top-25"] = s >= tt[cl_of_perm]
            key4 = MU[qi] + 4 * RS[qi]
            for f in sets:
                m = masks.get(f) if f in INCL else (None if f == "none" else vis[f][perm])
                sv = s if m is None else np.where(m, s, -np.inf)
                t = top_ids(sv, DEPTH)
                out[f"truth_{f}"][qi] = np.where(t >= 0, perm[np.maximum(t, 0)], -1)
                live = nvis[f] > 0
                kk = np.where(live, key4, -np.inf)
                js = np.argsort(-kk, kind="stable")[:J]
                out[f"J_{f}"][qi] = js
                for j, c in enumerate(js):
                    v = sv[starts[c]:starts[c + 1]]
                    v = v[np.isfinite(v)]
                    z = (v - MU[qi, c]) / max(SD[qi, c], 1e-12)
                    out[f"zm_{f}"][qi, j] = (len(z), z.sum(), (z * z).sum())
                    tp = np.sort(v)[::-1][:10]
                    out[f"top_{f}"][qi, j, :len(tp)] = tp
        log(role, b + S.shape[0], "of", nq)
    return out


res = {f"nvis_{f}": nvis[f] for f in SETS}
res.update({f"test_{k}": v for k, v in run("test", SETS).items()})
selfid = d["train"][2]
res.update({f"train_{k}": v for k, v in run("train", ["none"], selfid).items()})
# the prep's truth agrees with the unfiltered one (ties and rounding aside)
T = d["test"][1]
agree = np.mean([len(np.intersect1d(T[i, :10], res["test_truth_none"][i, :10])) / 10 for i in range(len(T))])
Tt = d["train"][1]
agree_t = np.mean([len(np.intersect1d(Tt[i, :10], res["train_truth_none"][i, :10])) / 10 for i in range(len(Tt))])
log("agreement with the prep's truth@10: test", agree, "train", agree_t)
np.savez(f"{WORK}/{name}/truth_{kind}.npz", **res)
log("written")
