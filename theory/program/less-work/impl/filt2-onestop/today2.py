# Today's stop on a filt2 index (`opts::ONE_PRICE_OFF`), psi swept, as filt1's `today_f.py` (same layout and counting:
# the clusters it read, `read` + the direct batch; idealised recall; visible rows in those clusters), over more runs:
# every set at k = 10; unfiltered at every k of KS_UNF (test queries; the training queries at k = 10 only, for the
# unfiltered psi of each target: what a user has today at any k); the quarter sets at k = 1 and 100.
# Sharded: shard i of n runs every n-th run (one process each, one thread; three under one heavy command), then
# `today2.py <name> <kind> merge n` joins them.
#   python3 today2.py <name> <kind> <i> <n>  ->  W2/<name>/today2_<kind>.s<i>.npz
#   python3 today2.py <name> <kind> merge <n>  ->  W2/<name>/today2_<kind>.npz
import os, sys
import numpy as np
from common2 import PREP, W1, W2, IDX, INDEX, SETS, INCL, log, query_sets, pad

name, kind = sys.argv[1], sys.argv[2]
# "tilt" (a last argument): the tilted sets of tilt.py at k = 10 instead, into today2t_<kind>
TILT = sys.argv[-1] == "tilt"
STEM = "today2t" if TILT else "today2"
if sys.argv[3] == "merge":
    n = int(sys.argv[4])
    res = {}
    for i in range(n):
        z = np.load(f"{W2}/{name}/{STEM}_{kind}.s{i}.npz")
        res.update({k: z[k] for k in z.files})
    np.savez(f"{W2}/{name}/{STEM}_{kind}.npz", **res)
    log("merged", len(res), "arrays")
    sys.exit(0)
shard, nshard = int(sys.argv[3]), int(sys.argv[4])
import pyliminal  # noqa: E402

PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 9, 10, 12]
KS_UNF = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
KRUNS = [("train", "none", 10)] + [("test", f, 10) for f in SETS] + [("test", "none", k) for k in KS_UNF if k != 10] + \
        [("test", f, k) for f in ("random-25", "region-25", "top-25", "bottom-25") for k in (1, 100)]
if TILT:
    TL = np.load(f"{W2}/{name}/tilt_{kind}.npz")
    KRUNS = [("test", x[len("disp_"):], 10) for x in TL.files if x.startswith("disp_")]
MINE = KRUNS[shard::nshard]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(2)                 # ONE_PRICE_OFF
dim = ix.dim
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
ecl, nc = St["ecl"].astype(np.int64), St["nc"]
assert (np.asarray(ix.entity_clusters(), np.int64) == ecl).all(), "partition differs from filt1's"
K = len(nc)
Tr = np.load(f"{W1}/{name}/truth_{kind}.npz")
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
d = query_sets(name)[kind]
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")


def truth_of(f, role):
    if f == "none":
        return T2[f"{role}_deep"]
    if f.startswith("tilt"):
        return TL[f"{role}_truth_{f}"]
    return Tr[f"{role}_truth_{f}"]


def sweep(Q, truth, nvis, k, setvis=None, exclude=None):
    nq = len(Q)
    out = {m: np.zeros((len(PSIS), nq), np.float32) for m in ("found", "found_ans", "rows", "clusters", "sigmas", "touched")}
    paths = {}
    for qi, q in enumerate(Q):
        if setvis is not None:
            setvis(qi)
        tk = truth[qi, :k]
        tk = tk[tk >= 0]
        cnt = np.bincount(ecl[tk], minlength=K)
        kk = k + (exclude is not None)
        for j, psi in enumerate(PSIS):
            e = ix.explain_approx(q, kk, psi)
            rd = np.concatenate([np.asarray(e["read"], np.int64), np.asarray(e["batch"], np.int64)])
            ids = np.asarray(e["ids"], np.int64)
            if exclude is not None:
                ids = ids[ids != exclude[qi]][:k]
            out["found"][j, qi] = cnt[rd].sum()
            out["found_ans"][j, qi] = len(np.intersect1d(ids, tk))
            out["rows"][j, qi] = nvis[rd].sum()
            out["clusters"][j, qi] = len(rd)
            out["sigmas"][j, qi] = e["spreads"]
            out["touched"][j, qi] = e["touched"]
            paths[e["path"]] = paths.get(e["path"], 0) + 1
            assert e["fallback"] in ("switched off", "no calibration"), e["fallback"]
    return out, paths


res = {"psis": np.array(PSIS)}
out = f"{W2}/{name}/{STEM}_{kind}.s{shard}.npz"
ix.set_visible(None)
Qe = pad(d["test"][0], dim)
for role, f, k in MINE:
    if role == "train":
        ix.set_visible(None)
        Qt, sid = pad(d["train"][0], dim), d["train"][2]
        o, p = sweep(Qt, T2["train_deep"], nc, k, exclude=sid)
        res.update({f"train_none_{k}_{m}": v for m, v in o.items()})
        log("train k", k, p, np.round(o["found"].mean(1) / k, 3))
        np.savez(out, **res)
        continue
    nvis = TL[f"nvis_{f}"] if f.startswith("tilt") else Tr[f"nvis_{f}"]
    setvis = None
    if f in INCL:
        thr = Tr[f"test_thr_{f}"]
        Q32 = d["test"][0].astype(np.float32)
        cache = {}

        def setvis(qi, thr=thr, f=f, Q32=Q32, cache=cache):
            b = qi // 100 * 100
            if cache.get("b") != b:
                cache["b"] = b
                cache["S"] = np.concatenate([Q32[b:b + 100] @ np.asarray(X[i:i + 200_000], np.float32).T
                                             for i in range(0, X.shape[0], 200_000)], 1)
            s = cache["S"][qi - b]
            mk = s >= thr[qi][ecl] if INCL[f] else s <= thr[qi][ecl]
            ix.set_visible(np.flatnonzero(mk).astype(np.int64))
    elif f == "none":
        ix.set_visible(None)
    elif f.startswith("tilt"):
        ix.set_visible(TL[f"vis_{f}"].astype(np.int64))
    else:
        ix.set_visible(np.load(f"{W1}/{name}/vis_{f}.npy").astype(np.int64))
    o, p = sweep(Qe, truth_of(f, "test"), nvis, k, setvis)
    res.update({f"test_{f}_{k}_{m}": v for m, v in o.items()})
    log(f, k, p, "recall@k by psi", np.round(o["found"].mean(1) / k, 3))
    np.savez(out, **res)
ix.set_visible(None)
np.savez(out, **res)
log("written", out)
