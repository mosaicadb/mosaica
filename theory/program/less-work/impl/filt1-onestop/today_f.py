# Today's stop (the library's approximate k-NN, `opts::ONE_PRICE_OFF`: no one-price stop even unfiltered) under every
# visible set, psi swept: per (set, k, psi, query) the clusters it read (`read` and the direct batch, from
# `explain_approx`), counted as the replay counts the stop: the true visible top k in the clusters read (idealised
# recall: whole clusters), the visible rows those clusters hold, the clusters, the sigmas computed; and the reader's
# own answer's recall and rows touched. Training queries unfiltered (for the unfiltered psi of each target).
# In-cluster sets are set per query (truth.py's thresholds on the exact scores).
#   python3 today_f.py <name> <kind>  ->  WORK/<name>/today_<kind>.npz
import os, sys
import numpy as np
from common_f import PREP, WORK, IDX, INDEX, SETS, INCL, log, query_sets, pad

import pyliminal

name, kind = sys.argv[1], sys.argv[2]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 9, 10, 12]
KRUNS = [(f, 10) for f in SETS] + [("none", 1), ("none", 100), ("region-25", 1), ("region-25", 100)]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(2)                 # ONE_PRICE_OFF
dim = ix.dim
St = np.load(f"{WORK}/{name}/stats_{kind}.npz")
ecl, nc = St["ecl"].astype(np.int64), St["nc"]
K = len(nc)
Tr = np.load(f"{WORK}/{name}/truth_{kind}.npz")
d = query_sets(name)[kind]
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")


def counts(ids, k):
    ids = ids[:k]
    ids = ids[ids >= 0]
    return np.bincount(ecl[ids], minlength=K)


def sweep(Q, truth, nvis, k, setvis=None):
    """arrays (len(PSIS), nq): found (idealised), found by the answer, visible rows in the clusters read, clusters,
    sigmas, rows touched, and the paths seen."""
    nq = len(Q)
    out = {m: np.zeros((len(PSIS), nq)) for m in ("found", "found_ans", "rows", "clusters", "sigmas", "touched")}
    paths = {}
    for qi, q in enumerate(Q):
        if setvis is not None:
            setvis(qi)
        cnt = counts(truth[qi], k)
        tset = truth[qi, :k][truth[qi, :k] >= 0]
        for j, psi in enumerate(PSIS):
            e = ix.explain_approx(q, k, psi)
            rd = np.concatenate([np.asarray(e["read"], np.int64), np.asarray(e["batch"], np.int64)])
            out["found"][j, qi] = cnt[rd].sum()
            out["found_ans"][j, qi] = len(np.intersect1d(e["ids"], tset))
            out["rows"][j, qi] = nvis[rd].sum()
            out["clusters"][j, qi] = len(rd)
            out["sigmas"][j, qi] = e["spreads"]
            out["touched"][j, qi] = e["touched"]
            paths[e["path"]] = paths.get(e["path"], 0) + 1
            assert e["fallback"] in ("switched off", "no calibration"), e["fallback"]
    return out, paths


res = {"psis": np.array(PSIS)}
# training queries, unfiltered, k 10 (the unfiltered psi of each target, idealised recall)
ix.set_visible(None)
o, p = sweep(pad(d["train"][0], dim), Tr["train_truth_none"], nc, 10)
res.update({f"train_none_10_{m}": v for m, v in o.items()})
log("train", p)
Qe = pad(d["test"][0], dim)
for f, k in KRUNS:
    nvis = Tr[f"nvis_{f}"]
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
            m = s >= thr[qi][ecl] if INCL[f] else s <= thr[qi][ecl]
            ix.set_visible(np.flatnonzero(m).astype(np.int64))
    elif f == "none":
        ix.set_visible(None)
    else:
        ix.set_visible(np.load(f"{WORK}/{name}/vis_{f}.npy").astype(np.int64))
    o, p = sweep(Qe, Tr[f"test_truth_{f}"], nvis, k, setvis)
    res.update({f"test_{f}_{k}_{m}": v for m, v in o.items()})
    log(f, k, p, "recall@k by psi", np.round(o["found"].mean(1) / k, 3))
ix.set_visible(None)
np.savez(f"{WORK}/{name}/today_{kind}.npz", **res)
log("written")
