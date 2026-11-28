# The one-price rule replayed, IDEALISED READER (whole clusters read, exact scores inside them; recall@k = the true
# visible top k in the clusters read), generalised from filt1's `replay_f.py` `plan`:
#   - the first-priced set: the m clusters holding a visible row of largest mu + 4 rad s, grown in that order while
#     their visible rows number less than `grow` kappa k (direction 4; grow 0: exactly m, as the reader is built);
#   - tau-hat from sum_M n_c^vis Phi-bar((t - mu_c) / sigma_c) = kappa k (no root: -inf, every priced cluster read);
#   - rho_s the geometric mean of sigma / (rad s) over M; every other cluster holding a visible row priced when
#     mu + gamma f rho_s rad s >= tau; the priced read when zeta = (tau - mu) / sigma <= gamma;
#   - (mu, sigma) the library's, or any per (query, cluster) pair given (direction 2: the visible rows' own).
# `plan` returns per query and cluster the least gamma at which the cluster is read (g; inf where no visible row) and
# at which it is priced (gs). `calibrate` gives the least gamma reaching a mean recall; `deliver` what a gamma reads
# (one gamma, or one per query).
import numpy as np
from scipy.special import log_ndtr


def found_of(ids, k, ecl, K):
    """Nc[q, c]: the first k of each row of ids (entity ids, -1 none) in each cluster."""
    t = ids[:, :k]
    ok = t >= 0
    q = np.repeat(np.arange(len(t)), k)[ok.ravel()]
    Nc = np.zeros((len(t), K))
    np.add.at(Nc, (q, ecl[t[ok]]), 1)
    return Nc


def tau_solve(mu, sg, n, target, it=70):
    """sum_j n_j Phi-bar((t - mu_j) / sg_j) = target per row (n 0 or sg <= 0 left out); -inf where the rows given are at
    most the target. target: scalar or per row."""
    target = np.broadcast_to(np.asarray(target, np.float64), (mu.shape[0],))
    ok = (n > 0) & (sg > 0)
    s = np.where(ok, sg, 1.0)
    ln = np.where(ok, np.log(np.maximum(n, 1e-300)), -np.inf)
    tot = np.where(ok, n, 0).sum(1)
    lo = np.where(ok, mu - 40 * s, np.inf).min(1)
    hi = np.where(ok, mu + 40 * s, -np.inf).max(1)
    has = tot > target
    lo = np.where(has, lo, 0.0); hi = np.where(has, hi, 1.0)
    lt = np.log(target)
    for _ in range(it):
        t = (lo + hi) / 2
        lf = log_ndtr(-(t[:, None] - mu) / s) + ln
        mx = lf.max(1)
        f = mx + np.log(np.exp(lf - mx[:, None]).sum(1)) - lt
        lo = np.where(f > 0, t, lo); hi = np.where(f > 0, hi, t)
    return np.where(has, (lo + hi) / 2, -np.inf)


def shift_of(MU, SD, nv, J, top, j, k):
    """Direction 3, per query: the observed k-th best visible score among the first j clusters read (J: their ids, top:
    their 10 best visible scores each, filt1's truth.py) less the k-th best the normal model predicts over them
    (sum n_c^vis Phi-bar((t - mu_c) / sigma_c) = k); 0 where they hold fewer than k visible rows."""
    nq = MU.shape[0]
    rows = np.arange(nq)[:, None]
    Jj = J[:, :j]
    nv2 = np.broadcast_to(nv, MU.shape)
    t_pred = tau_solve(MU[rows, Jj], SD[rows, Jj], nv2[rows, Jj].astype(np.float64), float(k))
    best = np.sort(top[:, :j].reshape(nq, -1), 1)[:, ::-1]
    kth = best[:, k - 1] if k <= best.shape[1] else np.full(nq, -np.inf)
    ok = np.isfinite(kth) & np.isfinite(t_pred)
    return np.where(ok, kth - t_pred, 0.0)


def plan(MU, SD, RS, nv, k, kappa, m, f, grow=0.0, MUv=None, SDv=None, NCt=None, screen_lib=False, tau_shift=None):
    """nv: visible rows per cluster (K,) or per query (nq, K). MUv, SDv: (mu, sigma) the tau-hat solve and the cut use
    instead of the library's (NaN where no visible row); screen_lib: the screen still with the library's mu (the reader
    then needs the visible rows' mu only for the clusters it prices). NCt: the clusters' total rows (K,), for the local
    share.
    Returns dict(g, gs, key4, order, nM, share): share = visible / all rows over the first-priced set."""
    nq, K = MU.shape
    nv2 = np.broadcast_to(nv, (nq, K)).astype(np.float64)
    live = nv2 > 0
    key4 = np.where(live, MU + 4 * RS, -np.inf)
    order = np.argsort(-key4, axis=1, kind="stable")
    rows = np.arange(nq)[:, None]
    nvo = np.where(np.isfinite(np.take_along_axis(key4, order, 1)), np.take_along_axis(nv2, order, 1), 0.0)
    cum = np.cumsum(nvo, 1)
    L = np.full(nq, m)
    if grow > 0:
        need = grow * kappa * k
        L = np.maximum(L, 1 + np.argmax(cum >= need, 1) + np.where(cum[:, -1] >= need, 0, K))
    L = np.minimum(L, live.sum(1))
    Lmax = int(L.max())
    M = order[:, :Lmax]
    inM = np.arange(Lmax)[None, :] < L[:, None]
    mu_c = MU if MUv is None else np.where(np.isfinite(MUv), MUv, MU)
    sg_c = SD if SDv is None else np.where(np.isfinite(SDv), SDv, 0.0)
    muM, sgM = mu_c[rows, M], sg_c[rows, M]
    nM = np.where(inM, nv2[rows, M], 0.0)
    tau = tau_solve(muM, sgM, nM, kappa * k)
    if tau_shift is not None:
        tau = tau + tau_shift
    sdl, rsM = SD[rows, M], RS[rows, M]
    ok = inM & (sdl > 0) & (rsM > 0)
    lr = np.where(ok, np.log(np.where(ok, sdl / np.where(rsM > 0, rsM, 1), 1)), 0).sum(1)
    rho_s = np.where(ok.sum(1) > 0, np.exp(lr / np.maximum(ok.sum(1), 1)), 1.0)
    t = tau[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        zeta = np.where(sg_c > 0, (t - mu_c) / sg_c, np.where(mu_c >= t, -np.inf, np.inf))
        dd = f * rho_s[:, None] * RS
        mu_s = MU if screen_lib else mu_c
        zs = np.where(dd > 0, (t - mu_s) / dd, np.where(mu_s >= t, -np.inf, np.inf))
    isM = np.zeros((nq, K), bool)
    isM[rows, M] = inM
    zs = np.where(isM, -np.inf, zs)
    zeta = np.where(np.isnan(zeta), np.inf, zeta)
    g = np.where(live, np.maximum(zeta, zs), np.inf)
    gs = np.where(live, zs, np.inf)
    share = None
    if NCt is not None:
        share = nM.sum(1) / np.maximum(np.where(inM, NCt[M], 0).sum(1), 1)
    return dict(g=g, gs=gs, key4=key4, order=order, nv=nv2, tau=tau, L=L, share=share)


def calibrate(g, Nc, k, target):
    """The least gamma whose mean recall (clusters with g <= gamma read) reaches the target (idealised, no top-up)."""
    o = np.argsort(g, axis=None, kind="stable")
    gf, nf = g.ravel()[o], Nc.ravel()[o]
    cf = np.cumsum(nf) / (g.shape[0] * k)
    i = int(np.searchsorted(cf, target - 1e-12))
    return float(gf[min(i, len(gf) - 1)]) if i < len(gf) else np.inf


def deliver(P, gamma, Nc, k, perq=False):
    """Mean recall@k, visible rows, clusters and sigmas at gamma (scalar or per query), with the reader's top-up to k
    visible rows (clusters by mu + 4 rad s)."""
    gam = np.broadcast_to(np.asarray(gamma, np.float64), (P["g"].shape[0],))[:, None]
    sel = P["g"] <= gam
    nv = P["nv"]
    have = (sel * nv).sum(1)
    short = np.flatnonzero(have < k)
    for q in short:
        for c in P["order"][q]:
            if have[q] >= k or not np.isfinite(P["key4"][q, c]):
                break
            if not sel[q, c]:
                sel[q, c] = True; have[q] += nv[q, c]
    rq = (sel * Nc).sum(1) / k
    if perq:
        return rq, have
    return dict(recall=float(rq.mean()), rows=float(have.mean()), clusters=float(sel.sum(1).mean()),
                sigmas=float((P["gs"] <= gam).sum(1).mean()), short=int(len(short)), noroot=float(np.mean(~np.isfinite(P["tau"]))))


def deliver_sel(sel, nv, Nc, k):
    have = (sel * nv).sum(1)
    return dict(recall=float(((sel * Nc).sum(1) / k).mean()), rows=float(have.mean()), clusters=float(sel.sum(1).mean()))


class Today:
    """Today's stop swept over psi (a today*.npz of filt1's `today_f.py` layout): per (set, k) the idealised recall and
    the visible rows in the clusters read, interpolated in psi."""

    def __init__(self, path):
        self.T = np.load(path)
        self.P = self.T["psis"]

    def has(self, f, k, role="test"):
        return f"{role}_{f}_{k}_found" in self.T

    def curve(self, f, k, role="test"):
        return self.T[f"{role}_{f}_{k}_found"].mean(1) / k

    def psi_for(self, f, k, target, role="test"):
        rec = self.curve(f, k, role)
        P = self.P
        i = int(np.argmax(rec >= target - 1e-12))
        if rec[i] < target - 1e-12:
            return np.inf
        if i == 0:
            return float(P[0])
        return float(P[i - 1] + (target - rec[i - 1]) / (rec[i] - rec[i - 1]) * (P[i] - P[i - 1]))

    def at(self, f, k, psi, role="test"):
        P = self.P
        if not np.isfinite(psi) or psi > P[-1]:
            return None
        i = min(int(np.searchsorted(P, psi)), len(P) - 1)
        w = 0.0 if i == 0 else (psi - P[i - 1]) / (P[i] - P[i - 1])
        T = self.T

        def v(m):
            a = T[f"{role}_{f}_{k}_{m}"]
            return float((1 - w) * a[i - 1].mean() + w * a[i].mean()) if i else float(a[0].mean())
        return dict(psi=float(psi), recall=v("found") / k, rows=v("rows"), clusters=v("clusters"), sigmas=v("sigmas"))

    def at_q(self, f, k, psi, role="test"):
        """Per query (recall, rows) at psi, linear in psi between the grid points."""
        P = self.P
        i = min(max(int(np.searchsorted(P, psi)), 1), len(P) - 1)
        w = min(max((psi - P[i - 1]) / (P[i] - P[i - 1]), 0.0), 1.0)
        a = lambda m: (1 - w) * self.T[f"{role}_{f}_{k}_{m}"][i - 1] + w * self.T[f"{role}_{f}_{k}_{m}"][i]
        return a("found") / k, a("rows")
