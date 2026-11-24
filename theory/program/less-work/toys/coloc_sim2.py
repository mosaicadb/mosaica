"""Toy check for proposal 05 (proximity / co-location), second version.

Synthetic unit vectors in n = 64, spherical k-means with about 1,000 rows a cluster, exact sigma_c(q), k = 10,
exact search inside a read cluster. Three data models:

  filament   many classes, each a thin (d_loc = 2) sheet that crosses cluster boundaries
  clumped    many classes, each a d_loc = 8 blob
  smooth     one anisotropic Gaussian, no clumps at any scale (the control)

Orders (cluster granularity):
  static     mu_c + 3 sigma_c(q)
  clair      realised N_c / n_c
  rowlist    static share + beta * votes of the current top-k rows' cluster lists (clusters of each row's J nearest rows)
  subW       the same with a (sub-cluster x cluster) flow table estimated from a row sample
  clusW      the same with the K x K flow matrix W estimated from a row sample
  f4         no stored state: static share + beta * the static share computed with the best row found as the query
  oracle     votes of true neighbours found only (lists of length J), all other clusters in static order

Rows to a mean recall are read off the curve "same number of clusters for every query" (chapter 6, section 6.11).
numpy only.   usage: coloc_sim2.py MODEL SEED N [key=value ...]
"""
import sys, time, math
import numpy as np

MODEL = sys.argv[1]
SEED = int(sys.argv[2])
N = int(sys.argv[3])
rng = np.random.default_rng(SEED)
n, k, NQ, SUB = 64, 10, 300, 16
K = N // 1000
P = dict(krig=0, gran=1, short=0, J=32, n_sup=3, n_cls=300, s1=0.5, s2=0.4, d_loc=8, s3=1.2, s4=0.3, sample=20000, ood=0.0)
for a in sys.argv[4:]:
    kk, vv = a.split("=")
    P[kk] = type(P[kk])(vv)
J = P["J"]
erfc = np.vectorize(math.erfc)


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def phibar(z):
    return 0.5 * erfc(np.asarray(z) / math.sqrt(2.0))


def make(count, state=None):
    if MODEL in ("clumped", "filament"):
        if state is None:
            n_sup, n_cls = P["n_sup"], P["n_cls"]
            sup = rng.normal(size=(n_sup, n)) * P["s1"]
            cls = np.repeat(sup, n_cls, axis=0) + rng.normal(size=(n_sup * n_cls, n)) * P["s2"]
            basis = rng.normal(size=(n_sup * n_cls, n, P["d_loc"])) / math.sqrt(n)
            w = rng.lognormal(0.0, 0.8, size=n_sup * n_cls)
            state = (cls, basis, w / w.sum())
        cls, basis, w = state
        lab = rng.choice(len(w), size=count, p=w)
        u = rng.normal(size=(count, basis.shape[2]))
        x = cls[lab] + np.einsum("ind,id->in", basis[lab], u) * P["s3"] + rng.normal(size=(count, n)) * P["s4"]
        return unit(x).astype(np.float32), lab, state
    if MODEL == "smooth":
        if state is None:
            state = ((1.0 + np.arange(n)) ** -0.5,)
        x = rng.normal(size=(count, n)) * state[0]
        return unit(x).astype(np.float32), np.zeros(count, dtype=int), state
    raise SystemExit("model?")


t0 = time.time()
X, lab, state = make(N)
Q, qlab, _ = make(NQ, state)
if P["ood"] > 0:
    # an OOD query of the "class prompt" kind: the class centre, not a member, plus a component the rows do not have
    cls = state[0]
    Q = unit(unit(cls[qlab]) + P["ood"] * unit(rng.normal(size=(NQ, n)))).astype(np.float32)

cent = X[rng.choice(N, K, replace=False)].copy()
for it in range(25):
    a = np.argmax(X @ cent.T, axis=1)
    for c in range(K):
        m = X[a == c]
        cent[c] = unit(m.sum(0)) if len(m) else X[rng.integers(N)]
assign = np.argmax(X @ cent.T, axis=1)
n_c = np.bincount(assign, minlength=K)
M = np.zeros((K, n))
Sig = np.zeros((K, n, n))
sub = np.zeros(N, dtype=np.int32)
rows_of = []
for c in range(K):
    idx = np.where(assign == c)[0]
    rows_of.append(idx)
    m = X[idx].astype(np.float64)
    M[c] = m.mean(0)
    r = m - M[c]
    Sig[c] = r.T @ r / len(m)
    mm = X[idx]
    sc = mm[rng.choice(len(idx), min(SUB, len(idx)), replace=False)].copy()
    for it in range(8):
        aa = np.argmax(mm @ sc.T, axis=1)
        for s in range(len(sc)):
            if (aa == s).any():
                sc[s] = unit(mm[aa == s].sum(0))
    sub[idx] = c * SUB + np.argmax(mm @ sc.T, axis=1)

if P["gran"] > 1:
    # the unit of reading becomes the sub-cluster: relabel and recompute the unit statistics
    ids, assign = np.unique(sub, return_inverse=True)
    K = len(ids)
    n_c = np.bincount(assign, minlength=K)
    M = np.zeros((K, n))
    Sig = np.zeros((K, n, n))
    rows_of = []
    for c in range(K):
        idx = np.where(assign == c)[0]
        rows_of.append(idx)
        m = X[idx].astype(np.float64)
        M[c] = m.mean(0)
        r = m - M[c]
        Sig[c] = r.T @ r / len(m) + 1e-6 * np.eye(n)
    sub = assign.copy()
    SUB = 1
    print(f"units are sub-clusters: {K} units, mean size {n_c.mean():.0f}")

_cache = {}


def lists(rows, jmax=None):
    """Clusters of the J nearest rows of each given row (brute force, cached)."""
    jmax = jmax or J
    need = [r for r in rows if (r, jmax) not in _cache]
    if need:
        need = np.array(need)
        Sx = X[need] @ X.T
        Sx[np.arange(len(need)), need] = -2.0
        p = np.argpartition(-Sx, jmax, axis=1)[:, :jmax]
        sv = np.take_along_axis(Sx, p, axis=1)
        o = np.argsort(-sv, axis=1)
        p = np.take_along_axis(p, o, axis=1)
        for r, row in zip(need, p):
            _cache[(int(r), jmax)] = assign[row]
    return np.stack([_cache[(int(r), jmax)] for r in rows])


samp = rng.choice(N, min(P["sample"], N), replace=False)
L = np.concatenate([lists(samp[i:i + 400]) for i in range(0, len(samp), 400)])
own10 = (L[:, :10] == assign[samp][:, None]).mean()
fan = np.mean([len(set(r)) for r in L])
W = np.zeros((K, K))
np.add.at(W, (np.repeat(assign[samp], J), L.ravel()), 1.0)
W /= np.maximum(W.sum(1, keepdims=True), 1.0)
Wsub = np.zeros((K * SUB if P['gran'] == 1 else K, K))
np.add.at(Wsub, (np.repeat(sub[samp], J), L.ravel()), 1.0)
Wsub /= np.maximum(Wsub.sum(1, keepdims=True), 1.0)
print(f"model {MODEL} {P}  N {N} K {K} n {n}  setup {time.time() - t0:.0f}s")
print(f"own-cluster share of a row's 10 nearest rows {own10:.3f}; distinct clusters among its {J} nearest {fan:.2f} "
      f"(list about {2 * (fan - 1):.1f} B/row); flow matrix entries above 1%: {(W > 0.01).sum() / K:.1f} a row")

S = Q @ X.T
top = np.argpartition(-S, k, axis=1)[:, :k]
tau = np.take_along_axis(S, top, axis=1).min(1)
Nc = np.zeros((NQ, K), dtype=np.int32)
for i in range(NQ):
    np.add.at(Nc[i], assign[top[i]], 1)
Qd = Q.astype(np.float64)
mu = Qd @ M.T
sig = np.sqrt(np.einsum("qi,cij,qj->qc", Qd, Sig, Qd))
kappa = (Nc * (Nc - 1)).sum(1).mean() / (k * (k - 1))
print(f"tau_k mean {tau.mean():.3f}; clusters holding the answer {(Nc > 0).sum(1).mean():.2f}; kappa {kappa:.3f}; "
      f"footprint floor at r = .9: {0.81 * k / (1 + (k - 1) * kappa):.2f} clusters")
key0 = mu + 3.0 * sig
srank = np.argsort(np.argsort(-key0, axis=1), axis=1)

# share of the standardised score variance of a cluster's rows explained by ... the mean pairwise cosine of answer rows
pc = []
for i in range(NQ):
    A = X[top[i]]
    G = A @ A.T
    pc.append((G.sum() - k) / (k * (k - 1)))
print(f"mean cosine between two answer rows {np.mean(pc):.3f}; product law tau_k^2 would give about {np.mean(tau ** 2):.3f}")


def router_roc():
    Js = [8, 32, 128, 512]
    out = {j: ([], [], []) for j in Js}
    cnt = 0
    for i in range(NQ):
        rows = top[i]
        x = rows[int(np.argmin(srank[i][assign[rows]]))]
        others = [r for r in rows if assign[r] != assign[x]]
        if not others:
            continue
        cnt += 1
        oc = lists([x], Js[-1])[0]
        for j in Js:
            named = set(oc[:j].tolist()) - {int(assign[x])}
            f = len(named)
            base = srank[i][assign[x]]
            out[j][0].append(f)
            out[j][1].append(np.mean([assign[r] in named for r in others]))
            out[j][2].append(np.mean([srank[i][assign[r]] <= base + f for r in others]))
    print(f"router ROC for one found answer row x (the first the static order reaches); {cnt} of {NQ} queries "
          f"have answer rows outside x's cluster")
    print("     J  clusters named  covered by x's list  covered by as many further static clusters")
    for j in Js:
        print(f"  {j:4d}  {np.mean(out[j][0]):8.2f}      {np.mean(out[j][1]):.3f}                {np.mean(out[j][2]):.3f}")


router_roc()
sys.stdout.flush()


def kriging_check():
    """Posterior exceedance of rows named by a found answer row's list, against the count observed.

    For a found answer row x and an unread cluster c' holding some of x's J nearest rows y, the bivariate normal model
    of (q.r_y, x.r_y) over the rows of c' gives  Pr(q.y >= tau | x.r_y) = Phibar((zeta - rho z)/sqrt(1 - rho^2)),
    zeta = (tau - mu_c')/sigma_c'(q), z = x.(y - m_c')/sigma_c'(x), rho = q' Sigma_c' x / (sigma_c'(q) sigma_c'(x)).
    """
    obs = pred_k = pred_s = 0.0
    npt = 0
    rhos = []
    bins = {}
    for i in range(NQ):
        rows = top[i]
        x = rows[int(np.argmin(srank[i][assign[rows]]))]
        xv = X[x].astype(np.float64)
        sx = X[x] @ X.T
        sx[x] = -2
        nb = np.argsort(-sx)[:J]
        truth = set(rows.tolist())
        for c in set(assign[nb].tolist()) - {int(assign[x])}:
            ys = nb[assign[nb] == c]
            sq = sig[i, c]
            sxc = math.sqrt(xv @ Sig[c] @ xv)
            rho = float(Qd[i] @ Sig[c] @ xv) / (sq * sxc)
            zeta = (tau[i] - mu[i, c]) / sq
            z = (X[ys].astype(np.float64) - M[c]) @ xv / sxc
            pk = phibar((zeta - rho * z) / math.sqrt(max(1 - rho * rho, 1e-9)))
            ps = phibar(zeta) * np.ones(len(ys))
            hit = np.array([y in truth for y in ys], dtype=float)
            obs += hit.sum(); pred_k += pk.sum(); pred_s += ps.sum(); npt += len(ys)
            rhos.append(rho)
            for p, h in zip(pk, hit):
                b = min(int(p * 5), 4)
                bins.setdefault(b, [0.0, 0.0, 0])
                bins[b][0] += p; bins[b][1] += h; bins[b][2] += 1
    print(f"kriging check: {npt} rows named in unread clusters by one found answer row's list (J = {J}); "
          f"answer rows among them {obs:.0f}; predicted by the static per-row chance {pred_s:.1f}; "
          f"by the kriged chance {pred_k:.1f}; rho mean {np.mean(rhos):.3f} (10% {np.quantile(rhos, .1):.3f}, "
          f"90% {np.quantile(rhos, .9):.3f})")
    for b in sorted(bins):
        p, h, c = bins[b]
        print(f"   kriged chance in [{b / 5:.1f}, {(b + 1) / 5:.1f}): rows {c:6d}  predicted {p:8.1f}  observed {h:6.0f}")


if P["krig"]:
    kriging_check()
    raise SystemExit


def static_share(mu_q, sig_q):
    lo, hi = mu_q.min() - 1, mu_q.max() + 8 * sig_q.max()
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if (n_c * phibar((mid - mu_q) / sig_q)).sum() > k:
            lo = mid
        else:
            hi = mid
    v = n_c * phibar((0.5 * (lo + hi) - mu_q) / sig_q)
    return v / v.sum()


STEPS = min(K, 400)


def run(order, beta=1.0):
    rec = np.zeros((NQ, STEPS))
    rws = np.zeros((NQ, STEPS))
    for i in range(NQ):
        if order == "static":
            seq = np.argsort(-key0[i])[:STEPS]
        elif order == "clair":
            seq = np.argsort(-(Nc[i] / n_c + 1e-9 * key0[i]))[:STEPS]
        else:
            sh = static_share(mu[i], sig[i])
            unread = np.ones(K, dtype=bool)
            seq = []
            fr = np.zeros(0, dtype=np.int64)
            fs = np.zeros(0)
            truth = set(top[i].tolist())
            for step in range(STEPS):
                votes = np.zeros(K)
                if len(fr):
                    best = fr[np.argsort(-fs)[:k]]
                    if order == "oracle":
                        best = np.array([b for b in best if b in truth], dtype=np.int64)
                    if len(best):
                        if order in ("rowlist", "oracle"):
                            np.add.at(votes, lists(best).ravel(), 1.0)
                        elif order == "rowtop2":
                            # each row stores only the two foreign clusters holding most of its J nearest rows
                            for b, row in zip(best, lists(best)):
                                cnt = np.bincount(row[row != assign[b]], minlength=K)
                                for c2 in np.argsort(-cnt)[:2]:
                                    if cnt[c2] > 0:
                                        votes[c2] += cnt[c2]
                        elif order == "clusW":
                            votes = W[assign[best]].sum(0)
                        elif order == "subW":
                            votes = Wsub[sub[best]].sum(0)
                        elif order == "f4":
                            xb = X[best[0]].astype(np.float64)
                            votes = static_share(M @ xb, np.sqrt(np.einsum("i,cij,j->c", xb, Sig, xb)))
                        votes = votes * unread
                        if votes.sum() > 0:
                            votes = votes / votes.sum()
                if votes.max() > 0:
                    val = (sh + beta * votes) / n_c
                    val[~unread] = -1.0
                    c = int(np.argmax(val))
                else:
                    c = int(np.argmax(np.where(unread, key0[i], -9)))
                unread[c] = False
                seq.append(c)
                rr = rows_of[c]
                fr = np.concatenate([fr, rr])
                fs = np.concatenate([fs, S[i, rr]])
                keep = np.argsort(-fs)[:k]
                fr, fs = fr[keep], fs[keep]
            seq = np.array(seq)
        rec[i] = np.cumsum(Nc[i][seq]) / k
        rws[i] = np.cumsum(n_c[seq])
    return rec, rws


def rows_at(rec, rws, r):
    mr, mw = rec.mean(0), rws.mean(0)
    j = int(np.argmax(mr >= r))
    if j == 0:
        return mw[0], 1.0
    f = (r - mr[j - 1]) / (mr[j] - mr[j - 1])
    return mw[j - 1] + f * (mw[j] - mw[j - 1]), j + f


res = {}
plan = (("static", [0]), ("clair", [0]), ("oracle", [1e3]), ("rowlist", [1, 3, 10, 1e3]), ("subW", [1, 3, 10]),
        ("clusW", [1, 3, 10]), ("f4", [0.3, 1, 3]))
if P["short"] == 1:
    plan = (("static", [0]), ("clair", [0]), ("oracle", [1e3]), ("rowlist", [1, 3]))
if P["short"] == 2:
    plan = (("static", [0]), ("rowlist", [1]), ("rowtop2", [1]))
if P["short"] == 3:
    plan = (("static", [0]), ("subW", [0.1, 0.3]), ("clusW", [0.1, 0.3]), ("f4", [0.1]))
for order, betas in plan:
    for b in betas:
        rec, rws = run(order, b)
        res[(order, b)] = [rows_at(rec, rws, r) for r in (0.9, 0.95, 0.99)]
        sys.stdout.flush()
base = res[("static", 0)]
print("order     beta    rows (clusters) to mean recall .90 / .95 / .99              static rows / this order's rows")
for key, out in res.items():
    print(f"{key[0]:8s} {key[1]:<6g}  " + "  ".join(f"{o[0]:7.0f} ({o[1]:5.1f})" for o in out) + "     "
          + "  ".join(f"{base[j][0] / out[j][0]:5.2f}" for j in range(3)))
print(f"total {time.time() - t0:.0f}s")
