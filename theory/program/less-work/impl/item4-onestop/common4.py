# Item 4 (static one-price stop), offline replay: shared paths and helpers.
# IDEALISED READER over the LIBRARY's partition: clusters read whole, exact scores inside a read cluster; the cut is
# decided from mu_c and sigma_c(q), either the library's own (int8 centres; 16 stored directions and a rest) or the
# exact ones from the corpus rows of the same clusters. Rows are counted, nothing is timed (except the tau-hat solve,
# as an indication only).
import os, time
import numpy as np
from scipy.special import log_ndtr

PREP = "/home/user/liminal-data/prep"
WORK = "/home/user/liminal-data/work/item4"
IDX = "/home/user/liminal-data/idx"
HERE = os.path.dirname(os.path.abspath(__file__))
K_ANS = 10
RECALLS = [0.9, 0.95, 0.99]
KAPPAS = [1, 4, 16]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def query_sets(name):
    """{kind: {"test": (Q, truth10, None), "train": (Q, truth10, self ids or None), "train_src": str}}.
    Training: qtrain_<kind>[:1000] where prep has it (glove item, LAION text), else 1,000 corpus rows
    (train_sample.py: yahoo, LAION image), each excluded from its own answers."""
    import json
    m = json.load(open(f"{PREP}/{name}/meta.json")) if os.path.exists(f"{PREP}/{name}/meta.json") else None
    kinds = list(m["kinds"]) if m else (["image", "text"] if name == "laion" else ["item"])
    out = {}
    for kind in kinds:
        Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32)
        T = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["ids"][:, :K_ANS].astype(np.int64)
        p = f"{PREP}/{name}/qtrain_{kind}.npy"
        if os.path.exists(p):
            Qt = np.load(p)[:1000].astype(np.float32)
            Tt = np.load(f"{PREP}/{name}/truth_qtrain_{kind}.npz")["ids"][:1000, :K_ANS].astype(np.int64)
            sid, src = None, f"qtrain_{kind}[:1000]"
        else:
            d = np.load(f"{WORK}/{name}/train_corpus.npz")
            Qt, Tt, sid = d["Q"].astype(np.float32), d["T"][:, :K_ANS].astype(np.int64), d["rows"].astype(np.int64)
            src = "1,000 corpus rows (self excluded)"
        out[kind] = {"test": (Q, T, None), "train": (Qt, Tt, sid), "train_src": src}
    return out


def found_matrix(ecl, T, K):
    """Nc[q, c]: how many of query q's true top-10 lie in cluster c (ecl: entity -> cluster)."""
    L = ecl[T[:, :K_ANS]]
    Nc = np.zeros((len(L), K))
    np.add.at(Nc, (np.repeat(np.arange(len(L)), K_ANS), L.ravel()), 1)
    return Nc


def curves(key, nc, Nc):
    """Fixed cluster count (the gate's): mean rows and mean recall after m = 0..K clusters, in decreasing key."""
    order = np.argsort(-key, axis=1, kind="stable")
    rows_ = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    found = np.take_along_axis(Nc, order, 1)
    rec = np.concatenate([[0], np.cumsum(found, 1).mean(0) / K_ANS])
    return rows_, rec


def at(rows_, rec, r):
    """The gate's interpolation to a mean recall: rows."""
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan
    if m == 0:
        return 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows_[m - 1] + f * (rows_[m] - rows_[m - 1])


def fixed_rows(key, nc, Nc):
    rw, rec = curves(key, nc, Nc)
    return {r: at(rw, rec, r) for r in RECALLS}


def oneprice(key, nc, Nc):
    """Theorem 6.2.4's one price as the gate counts it (cluster-law orders.py `oneprice`): one threshold on the key
    over every (query, cluster) pair, set so the mean recall is r. Rows and clusters a query at each r, and the key
    threshold (gamma on the key's scale)."""
    nq = key.shape[0]
    o = np.argsort(-key, axis=None, kind="stable")
    cr = np.cumsum(np.broadcast_to(nc[None, :], key.shape).ravel()[o]) / nq
    cf = np.cumsum(Nc.ravel()[o]) / (nq * K_ANS)
    ks = key.ravel()[o]
    out = {}
    for r in RECALLS:
        i = min(int(np.searchsorted(cf, r - 1e-12)), len(cr) - 1)
        out[r] = (float(cr[i]), (i + 1) / nq, float(ks[i]))
    return out


def apply_cut(key, thr, nc, Nc):
    """A threshold carried from elsewhere: mean rows, clusters and recall reading every pair with key >= thr."""
    sel = key >= thr
    return float((sel * nc[None, :]).sum(1).mean()), float(sel.sum(1).mean()), float((sel * Nc).sum(1).mean() / K_ANS)


def tau_bisect(mu, sig, nc, kappa, k=K_ANS, it=36, mask=None):
    """The gate's plug-in threshold (cluster-law laws.py `tau_hat`, normal law): sum_c n_c Phi-bar((t - mu_c)/sig_c)
    = kappa k, 36 bisection steps over all K, per query (rows of mu). `mask` (nq x K, optional): the sum restricted to
    the clusters it marks."""
    s = np.maximum(sig, 1e-9)
    lo = mu.min(1); hi = (mu + 30 * s).max(1)
    ln = np.log(nc)[None, :]
    if mask is not None:
        ln = np.where(mask, ln, -np.inf)
    for _ in range(it):
        t = (lo + hi) / 2
        lf = log_ndtr(-(t[:, None] - mu) / s) + ln
        m = lf.max(1)
        f = m + np.log(np.exp(lf - m[:, None]).sum(1)) - np.log(kappa * k)
        lo = np.where(f > 0, t, lo); hi = np.where(f > 0, hi, t)
    return (lo + hi) / 2


def zeta_key(mu, sig, tau):
    """The one-price key: log Phi-bar(zeta_c), zeta_c = (tau - mu_c) / sigma_c (decreasing in zeta, so key >= g is
    zeta <= gamma)."""
    return log_ndtr(-(tau[:, None] - mu) / np.maximum(sig, 1e-9))


def top_mask(mu, sig, M):
    """The M clusters of largest mu + 4 sigma per query (the handover's restriction of the tau-hat sum)."""
    u = mu + 4 * sig
    idx = np.argpartition(-u, M - 1, axis=1)[:, :M]
    m = np.zeros(mu.shape, bool)
    np.put_along_axis(m, idx, True, 1)
    return m
