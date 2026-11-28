# What filt2's replays need beyond filt1's truth (`../filt1-onestop/truth.py`), from f32 products of the queries with
# the corpus in cluster order (filt1's partition: `stats_<kind>.npz` ecl, nc):
#   <role>_deep          unfiltered top DEEP entity ids (test and training queries; a corpus-row training query's own
#                        row left out): the k-curve's truth to k = 1,000.
#   train_truth_<set>    training queries' visible top 100 under every set (filt1 has only "none"): calibrating per set
#                        on example queries (direction 3).
#   <role>_vm_<set>, <role>_vs_<set>   per query and cluster, the mean and sd of the visible rows' scores (float32,
#                        NaN where a cluster holds none): the oracle of direction 2 (each cluster's statistics of its
#                        visible rows). For the fixed sets the mean is exactly q . (the visible rows' centroid).
#   <role>_mtop_<set>    the 100 best visible scores among the 16 clusters holding a visible row of largest
#                        mu + 4 rad s (what a reader that reads its first-priced clusters first would hold).
#   tr2_<set>            per cluster, the trace of the visible rows' covariance over the cluster's (a cheap scalar of
#                        direction 2: sigma_vis ~ sigma_c sqrt(tr2)); fixed sets only.
#   python3 truth2.py <name> <kind>  ->  W2/<name>/truth2_<kind>.npz
import os, sys
import numpy as np
from common2 import PREP, W1, W2, SETS, FIXED, INCL, DEEP, log, query_sets, incl_count

name, kind = sys.argv[1], sys.argv[2]
MT, JM = 100, 16
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
N = X.shape[0]
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
nc, ecl = St["nc"].astype(np.int64), St["ecl"].astype(np.int64)
K = len(nc)
perm = np.argsort(ecl, kind="stable")
starts = np.r_[0, np.cumsum(nc)]
cl_of_perm = np.repeat(np.arange(K), nc)
mq = incl_count(nc)
d = query_sets(name)[kind]
visp = {}
for f in FIXED:
    v = np.zeros(N, bool)
    v[np.load(f"{W1}/{name}/vis_{f}.npy")] = True
    visp[f] = v[perm]
nvis = {f: np.add.reduceat(visp[f].astype(np.int64), starts[:-1]) * (nc > 0) for f in FIXED}
for f in INCL:
    nvis[f] = mq
nvis["none"] = nc
Xc = np.empty((N, X.shape[1]), np.float32)
for b in range(0, N, 200_000):
    Xc[b:b + 200_000] = X[perm[b:b + 200_000]]
log("corpus in cluster order", Xc.shape)
# trace of each cluster's covariance, of all rows and of each fixed set's visible rows
sq = np.einsum("ij,ij->i", Xc, Xc).astype(np.float64)


def trace_cov(mask):
    w = mask.astype(np.float64)
    n = np.add.reduceat(w, starts[:-1])
    s = np.zeros((K, Xc.shape[1]))
    for c in range(K):
        if n[c] > 0:
            s[c] = (Xc[starts[c]:starts[c + 1]] * w[starts[c]:starts[c + 1], None]).sum(0)
    ssq = np.add.reduceat(sq * w, starts[:-1])
    with np.errstate(invalid="ignore", divide="ignore"):
        return ssq / n - (s * s).sum(1) / n ** 2


tr_all = trace_cov(np.ones(N, bool))
res = {}
for f in FIXED:
    with np.errstate(invalid="ignore", divide="ignore"):
        res[f"tr2_{f}"] = trace_cov(visp[f]) / tr_all
log("traces")


def moments(s, m):
    """per cluster mean and sd of s where m (NaN where none)"""
    w = m.astype(np.float64)
    n = np.add.reduceat(w, starts[:-1])
    a = np.add.reduceat(s * w, starts[:-1])
    b = np.add.reduceat(s * s * w, starts[:-1])
    with np.errstate(invalid="ignore", divide="ignore"):
        mu = a / n
        sd = np.sqrt(np.maximum(b / n - mu * mu, 0))
    return mu.astype(np.float32), sd.astype(np.float32)


def top_ids(sv, depth):
    t = np.argpartition(-sv, depth)[:depth]
    t = t[np.argsort(-sv[t], kind="stable")]
    return np.where(np.isfinite(sv[t]), t, -1)


def run(role, selfid=None):
    Q = d[role][0].astype(np.float32)
    nq = len(Q)
    MU, RS = St[f"MU_{role}"], St[f"RS_{role}"]
    out = {f"{role}_deep": np.full((nq, DEEP), -1, np.int32)}
    for f in SETS:
        out[f"{role}_vm_{f}"] = np.zeros((nq, K), np.float32)
        out[f"{role}_vs_{f}"] = np.zeros((nq, K), np.float32)
        out[f"{role}_mtop_{f}"] = np.full((nq, MT), -np.inf, np.float32)
        if role == "train":
            out[f"train_truth_{f}"] = np.full((nq, 100), -1, np.int32)
    selfpos = None
    if selfid is not None:
        inv = np.empty(N, np.int64); inv[perm] = np.arange(N)
        selfpos = inv[selfid]
    B = 100
    for b in range(0, nq, B):
        S = Q[b:b + B] @ Xc.T
        for i in range(S.shape[0]):
            qi = b + i
            s = S[i].astype(np.float64)
            if selfpos is not None:
                s[selfpos[qi]] = -np.inf
            t = top_ids(s, DEEP)
            out[f"{role}_deep"][qi] = np.where(t >= 0, perm[np.maximum(t, 0)], -1)
            fin = np.isfinite(s)
            sf = np.where(fin, s, 0.0)
            lo, hi = sf.min(), sf.max()
            o = np.argsort(cl_of_perm * (hi - lo + 1.0) + (sf - lo))
            full = mq >= nc
            nb = np.minimum(starts[:-1] + mq, N - 1)
            tb = np.where(full, np.inf, 0.5 * (s[o[starts[:-1] + mq - 1]] + s[o[nb]]))
            nt = np.maximum(starts[1:] - mq - 1, 0)
            tt = np.where(full, -np.inf, 0.5 * (s[o[starts[1:] - mq]] + s[o[nt]]))
            masks = {"none": fin, "bottom-25": fin & (s <= tb[cl_of_perm]), "top-25": fin & (s >= tt[cl_of_perm])}
            for f in FIXED:
                masks[f] = fin & visp[f]
            key4 = MU[qi] + 4 * RS[qi]
            for f in SETS:
                m = masks[f]
                out[f"{role}_vm_{f}"][qi], out[f"{role}_vs_{f}"][qi] = moments(sf, m)
                sv = np.where(m, s, -np.inf)
                if role == "train":
                    tt_ = top_ids(sv, 100)
                    out[f"train_truth_{f}"][qi] = np.where(tt_ >= 0, perm[np.maximum(tt_, 0)], -1)
                live = nvis[f] > 0
                js = np.argsort(-np.where(live, key4, -np.inf), kind="stable")[:JM]
                v = np.concatenate([sv[starts[c]:starts[c + 1]] for c in js])
                v = np.sort(v[np.isfinite(v)])[::-1][:MT]
                out[f"{role}_mtop_{f}"][qi, :len(v)] = v
        log(role, b + S.shape[0], "of", nq)
    return out


res.update(run("test"))
res.update(run("train", d["train"][2]))
T1 = np.load(f"{W1}/{name}/truth_{kind}.npz")
for role in ("test", "train"):
    a = res[f"{role}_deep"][:, :100]; bb = T1[f"{role}_truth_none"]
    log(role, "agreement with filt1's top 100:", np.mean([len(np.intersect1d(a[i], bb[i])) / 100 for i in range(len(a))]))
for f in SETS:
    if f != "none":
        a = res[f"train_truth_{f}"][:, :10]
        log("train", f, "visible top 10 filled:", float((a >= 0).mean()))
os.makedirs(f"{W2}/{name}", exist_ok=True)
np.savez(f"{W2}/{name}/truth2_{kind}.npz", **res)
log("written")
