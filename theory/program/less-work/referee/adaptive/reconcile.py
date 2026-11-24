"""Referee's reconciliation of two toys: proposal 03 (D4, sim_planted.py) and proposal 05 (coloc_sim2.py).

Both corpora, both kinds of query, and both readers in one harness, so that every cell of the 2 x 2 x 2 design
(corpus x query law x reader) is filled. The generators are transcribed from the two scripts with their defaults; the
readers are transcribed from them too. Nothing here is real data.

Corpora
  planted    proposal 03: 2,000 classes in a 3-level hierarchy, low-rank within-class shape, three global "views",
             n = 48, about 220k rows, K = 200 spherical k-means cells
  filament   proposal 05: 1,200 classes, each a thin 2-dimensional sheet plus isotropic noise, n = 64, K = N / 1000
  clumped    proposal 05: 900 classes, each an 8-dimensional blob
  smooth     proposal 05: one anisotropic Gaussian (the control)
Queries
  in         held-out rows from the corpus's own law
  ood        planted: b * class mean + 0.7 * gap + isotropic noise (proposal 03); the others: the class centre plus
             1.5 times a random unit vector (proposal 05's "class prompts")
Readers (units are clusters, exact Sigma_c, exact search inside a read cluster)
  static     mu_c + 3 sigma_c(q)
  clair      realised N_c / n_c
  steer03    proposal 03's steering: read 2 cells by static, take the best row found x_b, re-rank the rest ONCE by
             std(static key) + w * std(mu_c(x_b) + 3 sigma_c(x_b)); a key recomputed from the centres' statistics
  f4         proposal 05's stateless form: static share + beta * static share with the best found row as the query,
             re-made after every read
  list_once  the stored lists, on proposal 03's schedule: after 2 cells, votes of the lists of the k best rows, once
  rowlist    proposal 05's row lists: static share + beta * votes of the lists (clusters of the J = 32 nearest rows)
             of the k best rows found, re-made after every read
  oracle     as rowlist with votes from true answer rows only and beta = 1000
Statistics of the data, per (corpus, query law): see the header printed with each block.

usage: reconcile.py CORPUS SEED [N] [NQ] [classes per super-class] [short]
The last two arguments serve the scaling check: classes in proportion to N, so that a class keeps its size.
"""
import sys, math, time
import numpy as np

CORPUS = sys.argv[1]
SEED = int(sys.argv[2])
N_ARG = int(sys.argv[3]) if len(sys.argv) > 3 else 100_000
NQ = int(sys.argv[4]) if len(sys.argv) > 4 else 200
NCLS = int(sys.argv[5]) if len(sys.argv) > 5 else 0          # classes per super-class (0: the proposal's value)
SHORT = len(sys.argv) > 6 and sys.argv[6] == "short"        # static, clair, rowlist, oracle only
rng = np.random.default_rng(SEED)
k, J = 10, 32
erfc = np.vectorize(math.erfc)


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def phibar(z):
    return 0.5 * erfc(np.asarray(z) / math.sqrt(2.0))


# ---- corpora ---------------------------------------------------------------------------------------------------
if CORPUS == "planted":
    n = 48
    F1, F2, F3 = 20, 10, 10
    B_OOD, S_XI, W_LOW, W_ISO, RW = 0.45, 0.3, 1.0, 0.38, 4
    gap = np.zeros(n); gap[0] = 1.0

    def rnd(*shape):
        a = rng.standard_normal(shape + (n,)); a[..., 0] = 0.0
        return a / np.sqrt(n - 1)

    common = unit(rnd()) * 0.9
    h1 = rnd(F1) * 0.55; h2 = rnd(F1, F2) * 0.45; h3 = rnd(F1, F2, F3) * 0.40
    cls_mean = (common + h1[:, None, None] + h2[:, :, None] + h3).reshape(-1, n)
    C = cls_mean.shape[0]
    genus_of = np.repeat(np.arange(F1 * F2), F3)
    gdirs = unit(rnd(F1 * F2, RW) * np.sqrt(n - 1))
    gvar = (rng.uniform(0.02, 0.12, size=(F1 * F2, RW)) * 2 * W_LOW) ** 2
    views = rnd(3) * 0.55
    sizes = np.maximum(10, rng.lognormal(np.log(80), 0.8, size=C).astype(int))
    labels = np.repeat(np.arange(C), sizes)

    def draw_rows(lab):
        m = lab.size
        g = genus_of[lab]
        z = rng.standard_normal((m, RW)) * np.sqrt(gvar[g])
        w = np.einsum('mi,mij->mj', z, gdirs[g]) + rnd(m) * W_ISO
        v = views[rng.integers(0, 3, size=m)] + rnd(m) * 0.10
        return unit(cls_mean[lab] + w + v)

    X = draw_rows(labels).astype(np.float32)
    N = X.shape[0]
    K = 200
    qlab = rng.choice(C, NQ, p=sizes / sizes.sum())
    Q_in = draw_rows(qlab).astype(np.float32)
    qlab2 = rng.choice(C, NQ, p=sizes / sizes.sum())
    xi = rng.standard_normal((NQ, n)) / np.sqrt(n) * S_XI
    Q_ood = unit(B_OOD * unit(cls_mean[qlab2]) + 0.7 * gap + xi).astype(np.float32)
else:
    n = 64
    N = N_ARG
    K = N // 1000
    P = dict(n_sup=3, n_cls=300, s1=0.5, s2=0.4, d_loc=8, s3=1.2, s4=0.3)
    if CORPUS == "filament":
        P.update(d_loc=2, s3=2.5, n_cls=400)
    if NCLS:
        P["n_cls"] = NCLS
    state = None

    def make(count):
        global state
        if CORPUS == "smooth":
            if state is None:
                state = ((1.0 + np.arange(n)) ** -0.5,)
            return unit(rng.normal(size=(count, n)) * state[0]).astype(np.float32), np.zeros(count, dtype=int)
        if state is None:
            sup = rng.normal(size=(P["n_sup"], n)) * P["s1"]
            cls = np.repeat(sup, P["n_cls"], axis=0) + rng.normal(size=(P["n_sup"] * P["n_cls"], n)) * P["s2"]
            basis = rng.normal(size=(P["n_sup"] * P["n_cls"], n, P["d_loc"])) / math.sqrt(n)
            w = rng.lognormal(0.0, 0.8, size=P["n_sup"] * P["n_cls"])
            state = (cls, basis, w / w.sum())
        cls, basis, w = state
        lab = rng.choice(len(w), size=count, p=w)
        u = rng.normal(size=(count, basis.shape[2]))
        x = cls[lab] + np.einsum("ind,id->in", basis[lab], u) * P["s3"] + rng.normal(size=(count, n)) * P["s4"]
        return unit(x).astype(np.float32), lab

    X, lab = make(N)
    Q_in, qlab = make(NQ)
    Q_ood = None
    if CORPUS != "smooth":
        Q_ood = unit(unit(state[0][qlab]) + 1.5 * unit(rng.normal(size=(NQ, n)))).astype(np.float32)

# ---- spherical k-means, as in both scripts --------------------------------------------------------------------
t0 = time.time()
cent = X[rng.choice(N, K, replace=False)].copy()
for it in range(25):
    a = np.argmax(X @ cent.T, axis=1)
    for c in range(K):
        m = X[a == c]
        cent[c] = unit(m.sum(0)) if len(m) else X[rng.integers(N)]
assign = np.argmax(X @ cent.T, axis=1)
n_c = np.bincount(assign, minlength=K)
M = np.zeros((K, n)); Sig = np.zeros((K, n, n)); rows_of = []
for c in range(K):
    idx = np.where(assign == c)[0]
    rows_of.append(idx)
    mm = X[idx].astype(np.float64)
    M[c] = mm.mean(0)
    rr = mm - M[c]
    Sig[c] = rr.T @ rr / max(len(mm), 1) + 1e-9 * np.eye(n)
print(f"corpus {CORPUS} seed {SEED}: N {N} n {n} K {K} (mean cluster {n_c.mean():.0f} rows), {NQ} queries a kind, "
      f"classes per super-class {NCLS or 'default'}, "
      f"k = {k}, J = {J}; set-up {time.time() - t0:.0f}s")

_cache = {}


def nn_sorted(rows, jmax):
    """The jmax nearest rows of each given row, nearest first (brute force, cached)."""
    need = [r for r in rows if (int(r), jmax) not in _cache]
    if need:
        need = np.array(need)
        Sx = X[need] @ X.T
        Sx[np.arange(len(need)), need] = -2.0
        p = np.argpartition(-Sx, jmax, axis=1)[:, :jmax]
        sv = np.take_along_axis(Sx, p, axis=1)
        p = np.take_along_axis(p, np.argsort(-sv, axis=1), axis=1)
        for r, row in zip(need, p):
            _cache[(int(r), jmax)] = row
    return np.stack([_cache[(int(r), jmax)] for r in rows])


def lists(rows, jmax=J):
    return assign[nn_sorted(rows, jmax)]


samp = rng.choice(N, 3000, replace=False)
own10 = np.concatenate([(lists(samp[i:i + 200], 10) == assign[samp[i:i + 200]][:, None]).ravel()
                        for i in range(0, 3000, 200)]).mean()
print(f"own-cluster share of a row's 10 nearest rows {own10:.3f}")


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


def block(name, Q):
    S = Q @ X.T
    top = np.argpartition(-S, k, axis=1)[:, :k]
    tau = np.take_along_axis(S, top, axis=1).min(1)
    Nc = np.zeros((NQ, K), dtype=np.int32)
    for i in range(NQ):
        np.add.at(Nc[i], assign[top[i]], 1)
    Qd = Q.astype(np.float64)
    mu = Qd @ M.T
    sig = np.sqrt(np.einsum("qi,cij,qj->qc", Qd, Sig, Qd))
    key0 = mu + 3.0 * sig
    srank = np.argsort(np.argsort(-key0, axis=1), axis=1)
    kap = (Nc * (Nc - 1)).sum(1).mean() / (k * (k - 1))
    # the null of "answers placed independently given q": each answer row falls in cluster c with the static share
    # s_c = n_c Phibar(zeta_c(tau_k)) / sum (Proposition 6.10.6), independently of the others
    shq = n_c * phibar((tau[:, None] - mu) / sig)
    shq = shq / shq.sum(1, keepdims=True)
    null_fp = (1 - (1 - shq) ** k).sum(1).mean()
    null_kap = (shq ** 2).sum(1).mean()

    # ---- statistics of the data that might decide the sign ----
    paircos, ranks, in8, in32 = [], [], [], []
    cov = {j: [[], [], []] for j in (8, 32)}
    fl = {j: [] for j in (8, 32)}
    for i in range(NQ):
        rows = top[i]
        A = X[rows]
        G = A @ A.T
        paircos.append((G.sum() - k) / (k * (k - 1)))
        Sx = A @ X.T                                   # (k, N)
        for a_ in range(k):
            for b_ in range(k):
                if a_ != b_:
                    rk = int((Sx[a_] > Sx[a_, rows[b_]]).sum()) - 1     # rows nearer to x than y is, x itself removed
                    ranks.append(rk); in8.append(rk < 8); in32.append(rk < 32)
        x = rows[int(np.argmin(srank[i][assign[rows]]))]                  # the answer row the static order reaches first
        others = [r for r in rows if assign[r] != assign[x]]
        if not others:
            continue
        xv = X[x].astype(np.float64)
        key2 = M @ xv + 3.0 * np.sqrt(np.einsum("i,cij,j->c", xv, Sig, xv))
        key2[assign[x]] = -np.inf
        order2 = np.argsort(-key2)
        base = srank[i][assign[x]]
        full = lists([x], 32)[0]
        for j in (8, 32):
            named = set(full[:j].tolist()) - {int(assign[x])}
            f = len(named)
            fl[j].append(f)
            cov[j][0].append(np.mean([assign[r] in named for r in others]))
            cov[j][1].append(np.mean([srank[i][assign[r]] <= base + f for r in others]))
            cov[j][2].append(np.mean([assign[r] in set(order2[:f].tolist()) for r in others]))
    ranks = np.array(ranks)
    print(f"=== {CORPUS} / {name}: tau_k {tau.mean():.3f}; clusters holding the answer {(Nc > 0).sum(1).mean():.2f}; "
          f"kappa_co {kap:.3f}")
    print(f"    under independent placement by the static shares at tau_k: clusters holding the answer {null_fp:.2f}, "
          f"kappa_co {null_kap:.3f}   [footprint / null {(Nc > 0).sum(1).mean() / null_fp:.2f}]")
    print(f"    answer pairs: mean cosine {np.mean(paircos):.3f} (tau_k {tau.mean():.3f}, product law tau_k^2 "
          f"{np.mean(tau ** 2):.3f}); rank of one answer row among another's neighbours: median {np.median(ranks):.0f} "
          f"= {np.median(ranks) / k:.1f} k; share within its 8 nearest {np.mean(in8):.3f}, within its 32 nearest {np.mean(in32):.3f}")
    for j in (8, 32):
        print(f"    coverage of the answer's other clusters from the first answer row found, J = {j}: its list names "
              f"{np.mean(fl[j]):.2f} clusters and covers {np.mean(cov[j][0]):.3f}; as many further static clusters cover "
              f"{np.mean(cov[j][1]):.3f}; as many clusters by the centre key of the found row cover {np.mean(cov[j][2]):.3f}"
              f"   [list/static {np.mean(cov[j][0]) / max(np.mean(cov[j][1]), 1e-9):.2f}]")
    sys.stdout.flush()

    # ---- readers ----
    STEPS = min(K, 70)

    def run(order, par=1.0):
        rec = np.zeros((NQ, STEPS)); rws = np.zeros((NQ, STEPS))
        for i in range(NQ):
            if order == "static":
                seq = np.argsort(-key0[i])[:STEPS]
            elif order == "clair":
                seq = np.argsort(-(Nc[i] / n_c + 1e-9 * key0[i]))[:STEPS]
            elif order in ("steer03", "list_once"):
                first = np.argsort(-key0[i])[:2]
                mask = np.isin(assign, first)
                idx = np.where(mask)[0]
                if order == "steer03":
                    xb = X[idx[np.argmax(S[i, idx])]].astype(np.float64)
                    k1 = (key0[i] - key0[i].mean()) / key0[i].std()
                    k2 = M @ xb + 3.0 * np.sqrt(np.einsum("i,cij,j->c", xb, Sig, xb))
                    k2 = (k2 - k2.mean()) / k2.std()
                    key = k1 + par * k2
                else:
                    best = idx[np.argsort(-S[i, idx])[:k]]
                    votes = np.zeros(K)
                    np.add.at(votes, lists(best).ravel(), 1.0)
                    votes[first] = 0
                    sh = static_share(mu[i], sig[i])
                    key = (sh + par * votes / max(votes.sum(), 1.0)) / n_c
                key[first] = np.inf
                od = np.argsort(-key)
                seq = np.concatenate([first, od[2:]])[:STEPS]
            else:
                sh = static_share(mu[i], sig[i])
                unread = np.ones(K, dtype=bool)
                seq = []
                fr = np.zeros(0, dtype=np.int64); fs = np.zeros(0)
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
                            elif order == "f4":
                                xb = X[best[0]].astype(np.float64)
                                votes = static_share(M @ xb, np.sqrt(np.einsum("i,cij,j->c", xb, Sig, xb)))
                            votes = votes * unread
                            if votes.sum() > 0:
                                votes = votes / votes.sum()
                    if votes.max() > 0:
                        val = (sh + par * votes) / n_c
                        val[~unread] = -1.0
                        c = int(np.argmax(val))
                    else:
                        c = int(np.argmax(np.where(unread, key0[i], -9)))
                    unread[c] = False
                    seq.append(c)
                    rr = rows_of[c]
                    fr = np.concatenate([fr, rr]); fs = np.concatenate([fs, S[i, rr]])
                    keep = np.argsort(-fs)[:k]
                    fr, fs = fr[keep], fs[keep]
                seq = np.array(seq)
            rec[i] = np.cumsum(Nc[i][seq]) / k
            rws[i] = np.cumsum(n_c[seq])
        return rec, rws

    def rows_at(rec, rws, r):
        mr, mw = rec.mean(0), rws.mean(0)
        if mr[-1] < r:
            return float("nan")
        j = int(np.argmax(mr >= r))
        if j == 0:
            return mw[0]
        f = (r - mr[j - 1]) / (mr[j] - mr[j - 1])
        return mw[j - 1] + f * (mw[j] - mw[j - 1])

    def rec_at(rec, rws, share):
        j = (rws <= share * N).sum(1)
        return np.where(j > 0, np.take_along_axis(rec, np.maximum(j - 1, 0)[:, None], axis=1)[:, 0], 0.0).mean()

    plan = (("static", 0), ("clair", 0), ("steer03", 1.0), ("steer03", 2.0), ("f4", 0.3), ("f4", 1.0),
            ("list_once", 1.0), ("rowlist", 1.0), ("oracle", 1e3))
    if SHORT:
        plan = (("static", 0), ("clair", 0), ("rowlist", 1.0), ("oracle", 1e3))
    res = {}
    for order, par in plan:
        rec, rws = run(order, par)
        res[(order, par)] = (rows_at(rec, rws, 0.9), rows_at(rec, rws, 0.95), rec_at(rec, rws, 0.03), rec_at(rec, rws, 0.05))
    b = res[("static", 0)]
    print("    reader     par     rows to mean recall .90 / .95     static rows over this reader's     recall at 3% / 5% of rows (minus static)")
    for (order, par), o in res.items():
        print(f"    {order:9s} {par:<6g}  {o[0]:9.0f} {o[1]:9.0f}            {b[0] / o[0]:5.2f}  {b[1] / o[1]:5.2f}"
              f"                 {o[2]:.3f} ({o[2] - b[2]:+.3f})  {o[3]:.3f} ({o[3] - b[3]:+.3f})")
    sys.stdout.flush()


block("in-distribution", Q_in)
if Q_ood is not None:
    block("OOD", Q_ood)
print(f"total {time.time() - t0:.0f}s")
