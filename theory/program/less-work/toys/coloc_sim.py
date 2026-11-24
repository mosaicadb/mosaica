"""Toy check for proposal 05 (proximity / co-location).

Synthetic unit vectors from a hierarchical mixture ("clumped") or from a single smooth blob ("smooth", the control),
spherical k-means, exact sigma_c(q); orders compared at cluster granularity with exact search inside a read cluster:

  static     mu_c + 3 sigma_c(q)
  clair      realised N_c / n_c
  rowlist    static share + beta * votes of the current top-k rows' stored cluster lists (J nearest rows of each row)
  subW       the same with a (sub-cluster x cluster) flow table in place of per-row lists
  clusW      the same with the K x K flow matrix W
  f4         no stored state: static share + beta * static share computed for the best row found, as the query
  oracle     static until the first true neighbour is found, then votes of true neighbours found only

Rows to a mean recall are read off the curve "same number of clusters for every query", as in chapter 6, section 6.11.
numpy only.
"""
import sys, time, math
import numpy as np

rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
MODE = sys.argv[1] if len(sys.argv) > 1 else "clumped"
N = int(sys.argv[3]) if len(sys.argv) > 3 else 100_000
K = N // 1000
n = 64
P = dict(n_sup=40, n_cls=15, s1=1.0, s2=0.55, d_loc=8, s3=2.2, s4=0.22)
for a in sys.argv[4:]:
    kk, vv = a.split("=")
    P[kk] = type(P[kk])(vv) if kk in P else float(vv)
QUICK = "quick" in P
k = 10
J = 32
NQ = 300
SUB = 16


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def phibar(z):
    return 0.5 * np.vectorize(math.erfc)(z / math.sqrt(2.0))


# ---------------------------------------------------------------- data
def make(mode, count, state=None):
    """Rows (or held-out queries) from the model. state carries the model's centres between calls."""
    if mode == "clumped":
        if state is None:
            n_sup, n_cls = P["n_sup"], P["n_cls"]
            sup = rng.normal(size=(n_sup, n)) * P["s1"]
            cls = np.repeat(sup, n_cls, axis=0) + rng.normal(size=(n_sup * n_cls, n)) * P["s2"]
            d_loc = P["d_loc"]
            basis = rng.normal(size=(n_sup * n_cls, n, d_loc)) / math.sqrt(n)
            w = rng.lognormal(0.0, 0.8, size=n_sup * n_cls)
            state = (cls, basis, w / w.sum())
        cls, basis, w = state
        lab = rng.choice(len(w), size=count, p=w)
        u = rng.normal(size=(count, basis.shape[2]))
        x = cls[lab] + np.einsum("ind,id->in", basis[lab], u) * P["s3"] + rng.normal(size=(count, n)) * P["s4"]
        return unit(x).astype(np.float32), lab, state
    if mode == "smooth":
        # one anisotropic Gaussian blob with a power-law spectrum: no clumps at any scale
        if state is None:
            spec = (1.0 + np.arange(n)) ** -0.5
            state = (spec,)
        (spec,) = state
        x = rng.normal(size=(count, n)) * spec + 0.0
        x[:, 0] += 0.0
        return unit(x).astype(np.float32), np.zeros(count, dtype=int), state
    raise SystemExit("mode?")


t0 = time.time()
X, lab, state = make(MODE, N)
Q, qlab, _ = make(MODE, NQ, state)

# ---------------------------------------------------------------- spherical k-means
cent = X[rng.choice(N, K, replace=False)].copy()
for it in range(25):
    a = np.argmax(X @ cent.T, axis=1)
    for c in range(K):
        m = X[a == c]
        if len(m):
            cent[c] = unit(m.sum(0))
        else:
            cent[c] = X[rng.integers(N)]
assign = np.argmax(X @ cent.T, axis=1)
n_c = np.bincount(assign, minlength=K)
M = np.zeros((K, n), dtype=np.float64)
Sig = np.zeros((K, n, n), dtype=np.float64)
for c in range(K):
    m = X[assign == c].astype(np.float64)
    M[c] = m.mean(0)
    r = m - M[c]
    Sig[c] = r.T @ r / len(m)

# sub-clusters (k-means inside each cluster), used only as a coarser key for the flow table
sub = np.zeros(N, dtype=np.int32)
for c in range(K):
    idx = np.where(assign == c)[0]
    m = X[idx]
    sc = m[rng.choice(len(idx), min(SUB, len(idx)), replace=False)].copy()
    for it in range(8):
        aa = np.argmax(m @ sc.T, axis=1)
        for s in range(len(sc)):
            mm = m[aa == s]
            if len(mm):
                sc[s] = unit(mm.sum(0))
    sub[idx] = c * SUB + np.argmax(m @ sc.T, axis=1)

# ---------------------------------------------------------------- J nearest rows of every row (brute force)
nbr = np.zeros((N, J), dtype=np.int32)
B = 4000
for s in range(0, N, B):
    S = X[s:s + B] @ X.T
    S[np.arange(S.shape[0]), np.arange(s, s + S.shape[0])] = -2.0
    p = np.argpartition(-S, J, axis=1)[:, :J]
    sv = np.take_along_axis(S, p, axis=1)
    o = np.argsort(-sv, axis=1)
    nbr[s:s + B] = np.take_along_axis(p, o, axis=1)
nbr_c = assign[nbr]                                   # cluster of each stored neighbour
own10 = (nbr_c[:, :10] == assign[:, None]).mean()
fan = np.mean([len(set(row)) for row in nbr_c[rng.choice(N, 3000, replace=False)]])

# per-row list as a dense K-vector of counts is too big; keep nbr_c and count on the fly.
W = np.zeros((K, K))
np.add.at(W, (np.repeat(assign, J), nbr_c.ravel()), 1.0)
W /= W.sum(1, keepdims=True)
Wsub = np.zeros((K * SUB, K))
np.add.at(Wsub, (np.repeat(sub, J), nbr_c.ravel()), 1.0)
Wsub /= np.maximum(Wsub.sum(1, keepdims=True), 1.0)

print(f"mode {MODE}  N {N}  K {K}  n {n}  J {J}  build {time.time() - t0:.0f}s")
print(f"share of a row's 10 nearest rows in its own cluster: {own10:.3f}")
print(f"distinct clusters among a row's {J} nearest rows (mean): {fan:.2f}")
print(f"bytes of per-row lists if stored as (cluster, count) pairs for foreign clusters: "
      f"{2 * (fan - 1):.1f} B/row;  K x K flow matrix nonzeros >1%: {(W > 0.01).sum() / K:.1f} per row")

# ---------------------------------------------------------------- queries
S = Q @ X.T                                            # NQ x N exact scores
top = np.argpartition(-S, k, axis=1)[:, :k]
tau = np.take_along_axis(S, top, axis=1).min(1)
Nc = np.zeros((NQ, K), dtype=np.int32)
for i in range(NQ):
    np.add.at(Nc[i], assign[top[i]], 1)
mu = Q.astype(np.float64) @ M.T
sig = np.sqrt(np.einsum("qi,cij,qj->qc", Q.astype(np.float64), Sig, Q.astype(np.float64)))

pair = (Nc * (Nc - 1)).sum(1).mean() / (k * (k - 1))
foot = (Nc > 0).sum(1).mean()
print(f"queries {NQ}: tau_k mean {tau.mean():.3f}; clusters holding the answer (mean) {foot:.2f}; "
      f"kappa (two answer rows share a cluster) {pair:.3f}; footprint floor r^2 k/(1+(k-1)kappa) at r=.9: "
      f"{0.81 * k / (1 + (k - 1) * pair):.2f} clusters")

rows_of = [np.where(assign == c)[0] for c in range(K)]
# ---------------------------------------------------------------- router ROC: lists of the answer's rows against the static order
def router_roc():
    key0 = mu + 3.0 * sig
    srank = np.argsort(np.argsort(-key0, axis=1), axis=1)          # static rank of every cluster, per query
    Js = [8, 16, 32, 64, 128, 256, 512, 1024]
    cov = {j: [] for j in Js}; fanout = {j: [] for j in Js}; stat_at_fan = {j: [] for j in Js}
    union_cov = {j: [] for j in Js}; union_fan = {j: [] for j in Js}; stat_union = {j: [] for j in Js}
    for i in range(NQ):
        rows = top[i][np.argsort(-S[i, top[i]])]
        c_rows = assign[rows]
        first = int(np.argmin(srank[i][c_rows]))                 # the answer row whose cluster the static order reads first
        x = rows[first]
        sx = X[x] @ X.T
        sx[x] = -2
        order = np.argsort(-sx)[:Js[-1]]
        oc = assign[order]
        others = [r for r in rows if assign[r] != assign[x]]
        if not others:
            continue
        for j in Js:
            named = set(oc[:j].tolist()) - {int(assign[x])}
            hit = np.mean([assign[r] in named for r in others])
            cov[j].append(hit); fanout[j].append(len(named))
            # the static order given the same number of further clusters (after x's own)
            f = len(named)
            base = srank[i][assign[x]]
            stat_at_fan[j].append(np.mean([srank[i][assign[r]] <= base + f for r in others]))
    print("router ROC, one found answer row x (the first the static order reaches); answer rows outside x's cluster:")
    print("   J   clusters named   covered by x's list   covered by the next same number of static clusters")
    for j in Js:
        print(f"{j:5d}   {np.mean(fanout[j]):8.2f}        {np.mean(cov[j]):.3f}                 {np.mean(stat_at_fan[j]):.3f}")
    print(f"   queries with an answer row outside the first-reached cluster: {len(cov[Js[0]])} of {NQ}")

router_roc()
sys.stdout.flush()



def static_share(qv, mu_q, sig_q):
    """Shares n_c * Phibar((tau* - mu)/sigma) with tau* the root of the model's count = k (bisection)."""
    lo, hi = mu_q.min() - 1, mu_q.max() + 8 * sig_q.max()
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        cnt = (n_c * phibar((mid - mu_q) / sig_q)).sum()
        if cnt > k:
            lo = mid
        else:
            hi = mid
    v = n_c * phibar((0.5 * (lo + hi) - mu_q) / sig_q)
    return v / v.sum()


def run(order, beta=1.0):
    """Returns recall[NQ, K] and rows[NQ, K] after each probe."""
    rec = np.zeros((NQ, K))
    rws = np.zeros((NQ, K))
    for i in range(NQ):
        q = Q[i]
        key0 = mu[i] + 3.0 * sig[i]
        if order == "static":
            seq = np.argsort(-key0)
        elif order == "clair":
            seq = np.argsort(-(Nc[i] / n_c + 1e-9 * key0))
        else:
            sh = static_share(q, mu[i], sig[i])
            unread = np.ones(K, dtype=bool)
            seq = []
            found_rows = np.zeros(0, dtype=np.int64)
            found_sc = np.zeros(0)
            truth = set(top[i].tolist())
            for step in range(K):
                votes = np.zeros(K)
                if len(found_rows):
                    best = found_rows[np.argsort(-found_sc)[:k]]
                    if order == "oracle":
                        best = np.array([b for b in best if b in truth], dtype=np.int64)
                    if len(best):
                        if order in ("rowlist", "oracle"):
                            np.add.at(votes, nbr_c[best].ravel(), 1.0)
                        elif order == "clusW":
                            votes = W[assign[best]].sum(0)
                        elif order == "subW":
                            votes = Wsub[sub[best]].sum(0)
                        elif order == "f4":
                            xb = X[best[0]].astype(np.float64)
                            mx = M @ xb
                            sx = np.sqrt(np.einsum("i,cij,j->c", xb, Sig, xb))
                            votes = static_share(xb, mx, sx)
                        votes = votes * unread
                        if votes.sum() > 0:
                            votes = votes / votes.sum()
                val = (sh + beta * votes) / n_c
                val[~unread] = -1.0
                if step == 0 or (beta == 0):
                    c = int(np.argmax(np.where(unread, key0, -9)))
                else:
                    # the static part keeps the mu + 3 sigma order; votes lift a cluster above it
                    rank_static = np.where(unread, key0, -9)
                    if votes.max() > 0 and (beta * votes / n_c).max() > 0:
                        c = int(np.argmax(val))
                    else:
                        c = int(np.argmax(rank_static))
                unread[c] = False
                seq.append(c)
                rr = rows_of[c]
                found_rows = np.concatenate([found_rows, rr])
                found_sc = np.concatenate([found_sc, S[i, rr]])
                if len(found_rows) > 4 * k:
                    keep = np.argsort(-found_sc)[:2 * k]
                    found_rows, found_sc = found_rows[keep], found_sc[keep]
            seq = np.array(seq)
        rec[i] = np.cumsum(Nc[i][seq]) / k
        rws[i] = np.cumsum(n_c[seq])
    return rec, rws


def rows_at(rec, rws, r):
    mr, mw = rec.mean(0), rws.mean(0)
    j = int(np.argmax(mr >= r))
    if mr[j] < r:
        return float("nan"), float("nan")
    if j == 0:
        return mw[0], 1
    f = (r - mr[j - 1]) / (mr[j] - mr[j - 1])
    return mw[j - 1] + f * (mw[j] - mw[j - 1]), j + f


res = {}
if QUICK:
    for order, b in (("static", 0), ("clair", 0), ("oracle", 1e3), ("rowlist", 3)):
        rec, rws = run(order, b)
        print(order, [f"{rows_at(rec, rws, r)[0]:.0f} ({rows_at(rec, rws, r)[1]:.1f})" for r in (0.9, 0.95, 0.99)])
    raise SystemExit
for order, betas in (("static", [0]), ("clair", [0]), ("oracle", [1e3]), ("rowlist", [0.3, 1, 3, 10]),
                     ("subW", [1, 3, 10]), ("clusW", [1, 3, 10]), ("f4", [0.3, 1, 3])):
    for b in betas:
        t1 = time.time()
        rec, rws = run(order, b)
        out = [rows_at(rec, rws, r) for r in (0.9, 0.95, 0.99)]
        res[(order, b)] = out
        print(f"{order:8s} beta {b:<6g} rows (clusters) to mean recall .90/.95/.99: "
              + "  ".join(f"{o[0]:8.0f} ({o[1]:5.1f})" for o in out) + f"   [{time.time() - t1:.0f}s]")
        sys.stdout.flush()

base = res[("static", 0)]
print("ratio static / order, rows at .90 / .95 / .99:")
for key, out in res.items():
    print(f"  {key[0]:8s} beta {key[1]:<6g} " + "  ".join(f"{base[j][0] / out[j][0]:5.2f}" for j in range(3)))
