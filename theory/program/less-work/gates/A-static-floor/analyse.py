# Gate A analysis for one dataset: the idealised static reader (Measurement 1), the footprint (2), the laws'
# inputs (3), the realisation tests (4) and the per-partition functionals (5). Reads WORK/<name>/acc_*.npz.
# IDEALISED READER: whole clusters, exact mean score and exact spread from every row, exact search inside a read
# cluster, the same number of clusters for every query. Not the library's reader.
#   python3 analyse.py <name>  -> CSVs in WORK/<name>/ (copied to the gate directory by tables.py)
import csv, glob, os, re, sys
from collections import defaultdict
import numpy as np
from scipy.stats import norm
from common import WORK, PREP, PCS, K_ANS, log, part_path, query_sets

name = sys.argv[1]
W = f"{WORK}/{name}"
RECALLS = [0.9, 0.95, 0.99]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
qs = query_sets(name)
qb = np.load(f"{W}/qsets.npz")
bounds = {str(k): tuple(b) for k, b in zip(qb["names"], qb["bounds"])}
N = None


# ---------------------------------------------------------------------------------------------- reader curves
def curves(key, nc, Nc):
    """Fixed count: mean rows and mean recall after m = 0..K clusters, in decreasing key."""
    order = np.argsort(-key, axis=1, kind="stable")
    rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
    found = np.take_along_axis(Nc, order, 1)
    rec = np.concatenate([[0], np.cumsum(found, 1).mean(0) / K_ANS])
    return rows, rec, order, found


def at(rows, rec, r):
    m = int(np.argmax(rec >= r - 1e-12))
    if rec[m] < r - 1e-12:
        return np.nan, np.nan
    if m == 0:
        return 0.0, 0.0
    f = (r - rec[m - 1]) / (rec[m] - rec[m - 1])
    return rows[m - 1] + f * (rows[m] - rows[m - 1]), m - 1 + f


def qstop(order, found, nc, r):
    """Per-query oracle stop for a MEAN recall r: least mean rows over per-query stopping points (the LP relaxation of
    the knapsack over queries, filled greedily along each query's concave hull; fractional at one query)."""
    segs = []
    Q = order.shape[0]
    for q in range(Q):
        pos = np.nonzero(found[q])[0]
        R = np.cumsum(nc[order[q]])[pos]; F = np.cumsum(found[q][pos]) / K_ANS
        pts = [(0.0, 0.0, 0)] + [(R[j], F[j], pos[j] + 1) for j in range(len(pos))]
        hull = [pts[0]]
        for p in pts[1:]:
            while len(hull) >= 2:
                (x1, y1, _), (x2, y2, _) = hull[-2], hull[-1]
                if (y2 - y1) * (p[0] - x1) <= (p[1] - y1) * (x2 - x1):
                    hull.pop()
                else:
                    break
            hull.append(p)
        for a, b in zip(hull[:-1], hull[1:]):
            segs.append(((b[1] - a[1]) / max(b[0] - a[0], 1e-9), b[1] - a[1], b[0] - a[0], b[2] - a[2]))
    segs.sort(key=lambda s: -s[0])
    need = r * Q; got = rows = cl = 0.0
    for sl, dr, dx, dc in segs:
        if got + dr >= need:
            f = (need - got) / dr
            return (rows + f * dx) / Q, (cl + f * dc) / Q
        got += dr; rows += dx; cl += dc
    return np.nan, np.nan


def qstop_each(order, found, nc, r):
    """Per-query stop at the first cluster where the query's own recall reaches r (every query >= r; as I6)."""
    cf = np.cumsum(found, 1) / K_ANS
    m = np.argmax(cf >= r - 1e-12, 1)
    rows = np.take_along_axis(np.cumsum(nc[order], 1), m[:, None], 1)[:, 0]
    return rows.mean(), (m + 1).mean()


def gauss_lograte(mu, sig, n, kappa):
    """log of the expected count of rows above t in each cell if a cell's scores were normal (mu, sig), with t per query
    solving sum_c n_c Phi-bar((t - mu_c)/sig_c) = kappa * k. Computable before any row is read."""
    from scipy.special import ndtr, log_ndtr
    s = np.maximum(sig, 1e-6)
    lo = mu.min(1); hi = (mu + 12 * s).max(1)
    for _ in range(36):
        t = (lo + hi) / 2
        f = (n[None, :] * ndtr((mu - t[:, None]) / s)).sum(1) - kappa * K_ANS
        lo = np.where(f > 0, t, lo); hi = np.where(f > 0, hi, t)
    t = (lo + hi) / 2
    return np.log(n)[None, :] + log_ndtr((mu - t[:, None]) / s)


# ---------------------------------------------------------------------------------------------- laws
def a_K(K):
    return norm.isf(1.0 / K)


def floor_share(K, rho, r):
    """Theorem 1.3's floor Sh_fl: Phi-bar(b), b the root of Pr[G2 >= b | G1 >= a_K] = r (equal cells)."""
    a = a_K(K)
    g = np.linspace(a, a + 12, 4001); w = norm.pdf(g); w /= w.sum()
    f = lambda b: (w * norm.sf((b - rho * g) / np.sqrt(1 - rho ** 2))).sum() - r
    lo, hi = -15.0, 15.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return norm.sf((lo + hi) / 2)


def law12(K, rho, r):
    return norm.sf(rho * a_K(K) - norm.ppf(r) * np.sqrt(1 - rho ** 2))


def zstats(key, nc, L):
    """Conjecture 1.5: Z of each (query, answer) pair, mean and spread over cells weighted by n_c."""
    w = nc / nc.sum()
    m = key @ w
    sd = np.sqrt(((key - m[:, None]) ** 2) @ w)
    Z = (np.take_along_axis(key, L, 1) - m[:, None]) / sd[:, None]
    return Z.ravel()


def M_r(key, nc, L, r):
    """The seed functional: the r-quantile over pairs of the row share of cells whose key >= the answer cell's key."""
    w = nc / nc.sum()
    ka = np.take_along_axis(key, L, 1)                              # Q x 10
    share = np.stack([(key >= ka[:, j:j + 1]) @ w for j in range(L.shape[1])], 1)
    return float(np.quantile(share.ravel(), r))


def tworadius_pred(mu, sig, nc, tau, order_mu, rows_mu, r):
    """Proposal 02's general form, nothing fitted: per query, theta = explained share of the score variance,
    z_N = height of tau_k, the empirical law of standardised centre scores; a neighbour's standardised centre score is
    N(sqrt(theta) z_N, 1 - theta). Predicted mean recall after m clusters read in centre order; rows at recall r are
    the measured rows of the centre order at that m."""
    w = nc / nc.sum()
    sbar = mu @ w
    tot = ((sig ** 2 + mu ** 2) @ w) - sbar ** 2
    btw = ((mu - sbar[:, None]) ** 2) @ w
    th = btw / tot
    zN = (tau - sbar) / np.sqrt(tot)
    y = (np.take_along_axis(mu, order_mu, 1) - sbar[:, None]) / np.sqrt(btw)[:, None]   # sorted decreasing
    # recall if reading the m best clusters: Pr[ neighbour's y >= y_(m) ] (fractional via the m-th value)
    pr = norm.sf((y - (np.sqrt(th) * zN)[:, None]) / np.sqrt(1 - th)[:, None])
    rec = np.concatenate([[0], pr.mean(0)])
    rec = np.maximum.accumulate(rec)
    return at(rows_mu, rec, r), float(th.mean()), float(zN.mean())


# ---------------------------------------------------------------------------------------------- Poisson GLM
def glm_fit(F, y, ridge=1.0, it=40):
    X = np.column_stack([np.ones(len(F)), F])
    b = np.zeros(X.shape[1]); b[0] = np.log(max(y.mean(), 1e-6))
    for _ in range(it):
        eta = np.clip(X @ b, -30, 10); mu = np.exp(eta)
        H = X.T @ (X * mu[:, None]) + ridge * np.eye(X.shape[1])
        g = X.T @ (y - mu) - ridge * b
        step = np.linalg.solve(H, g)
        ll0 = (y * eta - mu).sum() - 0.5 * ridge * b @ b
        for _h in range(30):                                          # step halving: never lower the likelihood
            nb = b + step; ne = np.clip(X @ nb, -30, 10)
            if (y * ne - np.exp(ne)).sum() - 0.5 * ridge * nb @ nb >= ll0 - 1e-9:
                break
            step = step / 2
        b = b + step
        if np.abs(step).max() < 1e-7:
            break
    return b


def glm_order_key(feats, Nc, cand, base_key, lognc, folds=2):
    """Fit log E[N_c] on candidate (query, cluster) pairs, two-fold over queries; key = predicted N_c / n_c inside
    the candidate set, base key (shifted below) outside."""
    Q = Nc.shape[0]
    key = base_key - (base_key.max() - base_key.min() + 10)          # everything outside the candidates last
    fold = np.arange(Q) % folds
    for f in range(folds):
        tr = fold != f; te = fold == f
        Ft = feats[tr].reshape(-1, feats.shape[2]); yt = np.take_along_axis(Nc[tr], cand[tr], 1).ravel()
        mu_, sd_ = Ft.mean(0), Ft.std(0) + 1e-9
        b = glm_fit((Ft - mu_) / sd_, yt)
        Fe = (feats[te] - mu_) / sd_
        pred = b[0] + Fe @ b[1:]                                       # log E N_c
        k = key[te]
        np.put_along_axis(k, cand[te], pred - lognc[cand[te]] + 1e6, 1)   # candidates first, by predicted density
        key[te] = k
    return key


# ---------------------------------------------------------------------------------------------- main
out_reader, out_fp, out_law, out_part = [], [], [], []
test_sets = [k for k in qs if qs[k][3] == "test"]
train_of = {qs[k][2]: k for k in qs if qs[k][3] == "train"}
samp = np.load(f"{W}/sample_nn.npz")

# propensity counts from training answers disjoint from every set used below (rows >= 1000 of the training source)
def prop_answers(kind):
    p = f"{PREP}/{name}/truth_qtrain_{kind}.npz"
    if os.path.exists(p):
        return np.load(p)["ids"][1000:, :10].ravel()
    return samp["nn"][1000:, :10].ravel()

accs = sorted(glob.glob(f"{W}/acc_pc*_s*.npz"), key=lambda f: tuple(map(int, re.findall(r"pc(\d+)_s(\d+)", f)[0])))
for f in accs:
    pc, seed = map(int, re.findall(r"pc(\d+)_s(\d+)", f)[0])
    A = np.load(f)
    assign = np.load(part_path(name, pc, seed))["assign"]
    nc = A["nc"]; K = len(nc); N = int(nc.sum())
    mu_all, sig_all = A["mu"], A["sig"]
    # ---- build-time functionals (Measurement 5), no test queries
    xbar = A["xbar"]
    trT = 1 - xbar @ xbar
    trB = (nc / N) @ A["mnorm2"] - xbar @ xbar
    sse = N - nc @ A["mnorm2"]
    sph = float(nc @ A["mdotC"])
    nnshare = float((assign[samp["nn"]] == assign[samp["rows"]][:, None]).mean())
    cv = float(nc.std() / nc.mean())
    pinfo = dict(dataset=name, pc=pc, seed=seed, K=K, sse=sse, sph_obj=sph, expl_noq=trB / trT, nn10_own=nnshare,
                 size_cv=cv, size_max_over_mean=float(nc.max() / nc.mean()))
    sub = None
    if seed == 0 and os.path.exists(f"{W}/acc_sub_pc{pc}.npz"):
        sub = np.load(f"{W}/acc_sub_pc{pc}.npz")
    for sname in list(qs):
        Q, T, kind, role = qs[sname]
        b0, b1 = bounds[sname]
        mu, sig = mu_all[b0:b1].astype(np.float64), sig_all[b0:b1].astype(np.float64)
        L = assign[T[:, :K_ANS]]
        Nc = np.zeros((len(L), K)); np.add.at(Nc, (np.repeat(np.arange(len(L)), K_ANS), L.ravel()), 1)
        tau = np.einsum("ij,ij->i", Q, np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")[T[:, K_ANS - 1]])
        w = nc / N
        sbar = mu @ w; tot = ((sig ** 2 + mu ** 2) @ w) - sbar ** 2; btw = ((mu - sbar[:, None]) ** 2) @ w
        # ---- orders
        res = {}
        best_psi = {}
        cur = {}
        for psi in PSIS:
            rows, rec, order, found = curves(mu + psi * sig, nc, Nc)
            cur[psi] = (rows, rec, order, found)
        for r in RECALLS:
            cand = [(at(cur[p][0], cur[p][1], r)[0], p) for p in PSIS]
            best_psi[r] = min(cand)[1]
        if role == "train":   # functionals that use a query sample (training queries only)
            psi_tr = best_psi[0.95]
            Zm = zstats(mu, nc, L); Zp = zstats(mu + psi_tr * sig, nc, L)
            pinfo.update({f"{kind}_expl_q": float(btw.sum() / tot.sum()), f"{kind}_Mr_mu": M_r(mu, nc, L, 0.95),
                          f"{kind}_Mr_mupsi": M_r(mu + psi_tr * sig, nc, L, 0.95),
                          f"{kind}_mZ": float(Zp.mean()), f"{kind}_sZ": float(Zp.std()),
                          f"{kind}_rhohat_m": float(Zp.mean() / a_K(K)), f"{kind}_psi_train": psi_tr})
            continue
        # footprint (Measurement 2)
        fp = np.array([len(np.unique(l)) for l in L])
        hist = np.bincount(fp, minlength=11)[1:11]
        out_fp.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, K=K, mean=fp.mean(),
                           p10=np.quantile(fp, .1), p50=np.median(fp), p90=np.quantile(fp, .9),
                           **{f"h{i + 1}": int(hist[i]) for i in range(10)},
                           max_in_one=float(np.mean([np.bincount(l).max() for l in L]))))
        # clairvoyant: true neighbours per row; ties by mu + psi sigma
        clair_key = Nc / nc[None, :] * 1e3 + (mu + 3 * sig) * 1e-3
        cl = curves(clair_key, nc, Nc)
        # pseudo-rate: neighbours ranked 11..100 per row (a diagnostic: the tail of the cluster towards q)
        L2 = assign[T[:, K_ANS:100]]
        N2 = np.zeros((len(L), K)); np.add.at(N2, (np.repeat(np.arange(len(L)), L2.shape[1]), L2.ravel()), 1)
        pr = curves(N2 / nc[None, :] * 1e3 + (mu + 3 * sig) * 1e-3, nc, Nc)
        orders = {"mu": cur[0], "clairvoyant": cl, "pseudo_rate_11_100": pr}
        centres = {"mu": K, "clairvoyant": K, "pseudo_rate_11_100": K}
        # split-half test of realisation: the true top 20 split by rank parity into two sets of ten. If the answers'
        # cells were chance draws given q (the pair model), one half's cells would tell nothing about the other's
        # beyond what q tells. Orders are scored against one half; averaged over both directions.
        L20 = assign[T[:, :20]]
        halves = []
        for h in (0, 1):
            M = np.zeros((len(L), K)); np.add.at(M, (np.repeat(np.arange(len(L)), 10), L20[:, h::2].ravel()), 1)
            halves.append(M)
        tie = mu + best_psi[0.95] * sig
        for r in RECALLS:
            acc = defaultdict(list)
            for tgt, inf in ((halves[1], halves[0]), (halves[0], halves[1])):
                for oname, key in (("half_mupsi", tie), ("half_split", inf / nc * 1e3 + tie * 1e-3),
                                   ("half_clairvoyant", tgt / nc * 1e3 + tie * 1e-3)):
                    rw, cl_ = at(*curves(key, nc, tgt)[:2], r)
                    acc[oname].append((rw, cl_))
            for oname, v in acc.items():
                out_reader.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, K=K, order=oname, recall=r,
                                       psi=best_psi[0.95], centres_scored=K, clusters_read=np.mean([x[1] for x in v]),
                                       rows_read=np.mean([x[0] for x in v]), stop="fixed"))
        for r in RECALLS:
            orders[f"mupsi@{r}"] = cur[best_psi[r]]; centres[f"mupsi@{r}"] = K
        # expected true neighbours per row under within-cluster normality (a likelihood-ratio order from mu, sigma)
        glr = {kap: gauss_lograte(mu, sig, nc, kap) for kap in (1, 4, 16)}
        gcur = {kap: curves(glr[kap] - np.log(nc)[None, :], nc, Nc) for kap in glr}
        for r in RECALLS:
            kb = min((at(*gcur[kap][:2], r)[0], kap) for kap in gcur)[1]
            orders[f"gauss_rate@{r}"] = gcur[kb]; centres[f"gauss_rate@{r}"] = K
        # ---- Measurement 4: a richer summary (16 sub-centres a cluster) and learned orders (seed 0 only)
        if sub is not None:
            sel = np.searchsorted(sub["test_rows"], np.arange(b0, b1))
            smu, ssig, spar = sub["mu"][sel].astype(np.float64), sub["sig"][sel].astype(np.float64), sub["parent"]
            S = len(spar)
            subkeys = {}
            for psi in [0, 1, 2, 3, 4, 6]:
                kk = np.full((len(L), K), -np.inf)
                np.maximum.at(kk.T, spar, (smu + psi * ssig).T)
                subkeys[psi] = kk
            for r in RECALLS:
                bestp = min((at(*curves(subkeys[p], nc, Nc)[:2], r)[0], p) for p in subkeys)[1]
                orders[f"sub16max@{r}"] = curves(subkeys[bestp], nc, Nc); centres[f"sub16max@{r}"] = S
            # sub-cells' normal-tail rates summed to their cluster
            srate = {}
            for kap in (1, 4, 16):
                lr = gauss_lograte(smu, ssig, sub["nc"], kap)
                agg = np.zeros((len(L), K)); np.add.at(agg.T, spar, np.exp(lr - lr.max(1, keepdims=True)).T)
                srate[kap] = np.log(agg + 1e-300) - np.log(nc)[None, :]
            scur = {kap: curves(srate[kap], nc, Nc) for kap in srate}
            for r in RECALLS:
                kb = min((at(*scur[kap][:2], r)[0], kap) for kap in scur)[1]
                orders[f"sub16_gauss_rate@{r}"] = scur[kb]; centres[f"sub16_gauss_rate@{r}"] = S
            # learned orders: Poisson GLM on candidate clusters (top 256 by mu + psi* sigma), two-fold over queries
            base = mu + best_psi[0.95] * sig
            Lc = min(K, 256)
            cand = np.argsort(-base, 1)[:, :Lc]
            g = lambda M: np.take_along_axis(M, cand, 1)
            y = (g(mu) - sbar[:, None]) / np.sqrt(btw)[:, None]
            s_ = g(sig) / np.sqrt(tot)[:, None]
            ytop = y[:, :1]
            prop = np.bincount(assign[prop_answers(kind)], minlength=K) + 0.5
            lp = np.log(prop / nc); lp = lp - lp.mean()
            ys = (g(subkeys[0]) - sbar[:, None]) / np.sqrt(btw)[:, None]
            ys2 = (g(subkeys[2]) - sbar[:, None]) / np.sqrt(btw)[:, None]
            lnc = np.log(g(np.broadcast_to(nc, mu.shape)))
            gr = np.maximum(g(glr[4]) - lnc, -50); sr = np.maximum(g(srate[4]), -50)
            basef = [y, y - ytop, np.log(np.maximum(s_, 1e-6)), y * s_, (y - ytop) ** 2, lnc, gr]
            variants = {"glm_mu_sigma": basef, "glm_+prop": basef + [g(np.broadcast_to(lp, mu.shape))],
                        "glm_+sub16": basef + [ys, ys2, ys - y, sr],
                        "glm_+prop+sub16": basef + [g(np.broadcast_to(lp, mu.shape)), ys, ys2, ys - y,
                                                    sr]}
            for vname, fl in variants.items():
                key = glm_order_key(np.stack(fl, 2), Nc, cand, base, np.log(nc))
                orders[vname] = curves(key, nc, Nc)
                centres[vname] = S if "sub" in vname else K
            # propensity alone added to mu + psi sigma, best weight
            for r in RECALLS:
                bb = min((at(*curves(base + beta * np.sqrt(btw)[:, None] * lp[None, :], nc, Nc)[:2], r)[0], beta)
                         for beta in [0, 0.05, 0.1, 0.2, 0.4, 0.8])
                orders[f"mupsi+prop@{r}"] = curves(base + bb[1] * np.sqrt(btw)[:, None] * lp[None, :], nc, Nc)
                centres[f"mupsi+prop@{r}"] = K
        for oname, (rows, rec, order, found) in orders.items():
            for r in RECALLS:
                if "@" in oname and float(oname.split("@")[1]) != r:
                    continue
                rw, clu = at(rows, rec, r)
                psi = best_psi[r] if oname.startswith("mupsi") else ""
                rec_ = dict(dataset=name, kind=kind, pc=pc, seed=seed, K=K, order=oname.split("@")[0], recall=r,
                            psi=psi, centres_scored=centres[oname], clusters_read=clu, rows_read=rw, stop="fixed")
                out_reader.append(rec_)
                if oname in ("mu", "clairvoyant") or oname.startswith("mupsi@"):
                    qr, qc = qstop(order, found, nc, r)
                    out_reader.append({**rec_, "clusters_read": qc, "rows_read": qr, "stop": "per-query oracle"})
                    er, ec = qstop_each(order, found, nc, r)
                    out_reader.append({**rec_, "clusters_read": ec, "rows_read": er, "stop": "each query >= r"})
        # ---- Measurement 3: laws (inputs per partition)
        for oname, key in (("mu", mu), ("mupsi", mu + best_psi[0.95] * sig)):
            Z = zstats(key, nc, L)
            mZ, sZ = Z.mean(), Z.std()
            km = key @ w; ksd = np.sqrt(((key - km[:, None]) ** 2) @ w)
            yk = (key - km[:, None]) / ksd[:, None]                 # standardised keys over cells, row-weighted
            tails = {f"cells_ge{t}": float(((yk >= t) @ w).mean()) for t in (2, 3, 4)}
            for r in RECALLS:
                rows, rec = (cur[0] if oname == "mu" else cur[best_psi[0.95]])[:2]
                meas = at(rows, rec, r)[0]
                d = dict(dataset=name, kind=kind, pc=pc, seed=seed, K=K, order=oname, recall=r, measured_rows=meas,
                         mZ=mZ, sZ=sZ, rho_from_mZ=mZ / a_K(K), rho_from_sZ=np.sqrt(max(0, 1 - sZ ** 2)),
                         Z_skew=float(((Z - mZ) ** 3).mean() / sZ ** 3),
                         pred_Z_rows=N * norm.sf(mZ - norm.ppf(r) * sZ), Mr=M_r(key, nc, L, r) * N, **tails)
                if oname == "mu":
                    (p2, _), th, zN = tworadius_pred(mu, sig, nc, tau, cur[0][2], cur[0][0], r)
                    d.update(pred_2radius_rows=p2, theta=th, zN=zN)
                out_law.append(d)
    out_part.append(pinfo)
    log(name, pc, seed, "done")


def dump(rowsl, fn):
    keys = []
    for r in rowsl:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(fn, "w", newline="") as fh:
        wr = csv.DictWriter(fh, keys); wr.writeheader(); wr.writerows(rowsl)


dump(out_reader, f"{W}/reader.csv"); dump(out_fp, f"{W}/footprint.csv")
dump(out_law, f"{W}/laws.csv"); dump(out_part, f"{W}/partitions.csv")
log("written")
