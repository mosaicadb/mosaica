# Cluster-law gate: shared paths and helpers. Copied from gate A's common.py (A-static-floor/common.py) and extended.
# IDEALISED READER: exact scores, exact mu_c and sigma_c(q) from every row of a cluster. Not the library's reader.
import json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
GA = "/home/user/liminal-data/work/gateA"          # gate A's work (read only: per-(q,c) mu, sigma; pseudo-query sample)
WORK = "/home/user/liminal-data/work/cluster-law"
HERE = os.path.dirname(os.path.abspath(__file__))
PCS = [1000, 2000, 4000, 8000]
SEEDS = [0, 1, 2]
K_ANS = 10
RECALLS = [0.9, 0.95, 0.99]
T0 = time.time()

# rank strata of a cluster for a query, by the static order mu + 3 sigma (0-based rank lower edges)
STRATA_EDGES = [1, 3, 10, 30, 100]
STRATA_NAMES = ["1", "2-3", "4-10", "11-30", "31-100", "101+"]
# histogram of standardised scores
ZLO, ZW, ZNB = -10.0, 0.05, 500
# variants of the per-row standardisation
VARIANTS = ["gauss", "key", "res", "qmetric", "p16"]
# grid of statistical widths for the law-driven in-order reader
GGRID = np.array([-2, -1, 0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5], np.float32)
GLO, GW, GNB = -8.0, 0.1, 300            # per-query histogram of the row gap g
GVARS = ["key", "qmetric", "p16"]


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def meta(name):
    return json.load(open(f"{PREP}/{name}/meta.json"))


def part_path(name, pc, seed):
    return f"{PREP}/{name}/part_pc{pc}_s{seed}.npz"


def rows(name, idx):
    mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    return np.asarray(mm[np.sort(idx)])


def query_sets(name):
    """{set: (Q, truth ids (nq, >=10), kind, role, self ids or None)} in gate A's order (its acc files use it).
    Training queries: qtrain_<kind> where prep has them; otherwise 1,000 corpus rows (gate A's sample_nn), with
    themselves excluded from their answers."""
    m = meta(name)
    out = {}
    for kind in m["kinds"]:
        Q = np.load(f"{PREP}/{name}/q_{kind}.npy")
        T = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["ids"]
        out[f"test_{kind}"] = (Q, T, kind, "test", None)
    samp = np.load(f"{GA}/{name}/sample_nn.npz")
    for kind in m["kinds"]:
        p = f"{PREP}/{name}/qtrain_{kind}.npy"
        if os.path.exists(p):
            Q = np.load(p)[:1000]
            T = np.load(f"{PREP}/{name}/truth_qtrain_{kind}.npz")["ids"][:1000]
            selfid = None
        else:
            r = samp["rows"][:1000]
            Q = rows(name, r)
            Q = Q[np.argsort(np.argsort(r))]          # rows() returns sorted; restore sample order
            T = samp["nn"][:1000]
            selfid = r.astype(np.int64)
        out[f"train_{kind}"] = (Q.astype(np.float32), T, kind, "train", selfid)
    qb = np.load(f"{GA}/{name}/qsets.npz")
    assert list(map(str, qb["names"])) == list(out), (list(qb["names"]), list(out))
    return out


def gauss_tau(mu, sig, n, kappa):
    """Plug-in threshold per query: sum_c n_c Phi-bar((t - mu_c)/sig_c) = kappa * k (gate A's gauss_lograte)."""
    from scipy.special import ndtr
    s = np.maximum(sig, 1e-6)
    lo = mu.min(1); hi = (mu + 12 * s).max(1)
    for _ in range(40):
        t = (lo + hi) / 2
        f = (n[None, :] * ndtr((mu - t[:, None]) / s)).sum(1) - kappa * K_ANS
        lo = np.where(f > 0, t, lo); hi = np.where(f > 0, hi, t)
    return (lo + hi) / 2


def ranks_of(key):
    """0-based rank of each cluster for each query under decreasing key."""
    order = np.argsort(-key, axis=1, kind="stable")
    rk = np.empty_like(order)
    np.put_along_axis(rk, order, np.arange(key.shape[1])[None, :].repeat(key.shape[0], 0), 1)
    return rk, order


def curves(key, nc, Nc):
    """Gate A's fixed count: mean rows and mean recall after m = 0..K clusters, in decreasing key."""
    order = np.argsort(-key, axis=1, kind="stable")
    rows_ = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    found = np.take_along_axis(Nc, order, 1)
    rec = np.concatenate([[0], np.cumsum(found, 1).mean(0) / K_ANS])
    return rows_, rec, order, found


def at(rows_, rec, r):
    """Gate A's interpolation to a mean recall: (rows, fractional units)."""
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan, np.nan
    if m == 0:
        return 0.0, 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows_[m - 1] + f * (rows_[m] - rows_[m - 1]), m - 1 + f


def at_xy(x, rec, r):
    """Interpolate any monotone cost x to mean recall r along a curve sorted by increasing cost."""
    o = np.argsort(x, kind="stable"); x = np.asarray(x)[o]; rec = np.maximum.accumulate(np.asarray(rec)[o])
    if rec[-1] < r - 1e-12:
        return np.nan
    m = int(np.argmax(rec >= r - 1e-12))
    if m == 0:
        return float(x[0])
    f = (r - rec[m - 1]) / max(rec[m] - rec[m - 1], 1e-12)
    return float(x[m - 1] + f * (x[m] - x[m - 1]))


def found_matrix(assign, T, K):
    L = assign[T[:, :K_ANS]]
    Nc = np.zeros((len(L), K)); np.add.at(Nc, (np.repeat(np.arange(len(L)), K_ANS), L.ravel()), 1)
    return Nc
