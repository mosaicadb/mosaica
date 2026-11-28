# The filtered one-price replay: the stop's read set per query under every visible set, IDEALISED READER (whole
# clusters read, exact scores inside them; recall@k = the true visible top k in the clusters read), library mu_c,
# sigma_c(q) and cheap spread rad_c s (export_f.py), at the rule (kappa, m, f) of the index's unfiltered calibration
# (calib_f.py). Arms:
#   stage1   the reader's rule with n_c -> n_c^vis: the m clusters holding a visible row of largest mu + 4 rad s priced
#            first, tau-hat from sum n_c^vis Phi-bar((t - mu_c) / sigma_c) = kappa k over them (no root: tau = -inf,
#            every priced cluster read), rho_s the geometric mean of sigma / (rad s) over them, every other cluster
#            holding a visible row with mu + gamma f rho_s rad s >= tau priced, the priced with zeta <= gamma read (and
#            clusters by mu + 4 rad s until k visible rows); gamma per target from the same rule's idealised calibration
#            on the unfiltered training queries (as `Adaptive::calibrate` before its refinement).
#   stage2_j the j first of those clusters read first; delta, rho the mean and sd of their visible rows' z = (s - mu_c) /
#            sigma_c (today's reader's moments; 0 and 1 below two rows, rho at least 0.05); tau-hat from
#            sum n_c^vis Phi-bar((t - mu_c - delta sigma_c) / (rho sigma_c)) = kappa k over the m; tau = max(tau-hat, the
#            k-th best visible score of the j read); screen mu + (delta + gamma rho) f rho_s rad s >= tau; cut
#            zeta' = (tau - mu_c - delta sigma_c) / (rho sigma_c) <= gamma. gamma calibrated by this rule unfiltered.
#   stage3   stage1 with gamma set on the test queries of each visible set at the target (the best a per-filter
#            calibration can do); also stage2_j so (stage2_j+3).
#   stage3_random  stage1 at random-25's gamma of stage3, on every set of a quarter's share (a gamma per share, as a
#            calibration could fit it on randomly thinned example queries).
#   today    the library's own stop (today_f.py) at the psi meeting each target on the unfiltered training queries
#            (idealised recall), and at the psi meeting it on each set's test queries (interpolated, rows at the target).
#   python3 replay_f.py <name> <kind>  ->  out/replay_<name>_<kind>.json
import json, os, sys
import numpy as np
from scipy.special import log_ndtr
from common_f import WORK, HERE, SETS, TARGETS, log, scan_first

name, kind = sys.argv[1], sys.argv[2]
St = np.load(f"{WORK}/{name}/stats_{kind}.npz")
Tr = np.load(f"{WORK}/{name}/truth_{kind}.npz")
Td = np.load(f"{WORK}/{name}/today_{kind}.npz")
cal = json.load(open(f"{WORK}/{name}/calib.json"))["kinds"][kind]["cal"]
nc, ecl = St["nc"].astype(np.float64), St["ecl"].astype(np.int64)
K = len(nc)
kappa = float(cal["targets"][0][2]); m_first = int(cal["rules"][0][0]); f_scr = float(cal["rules"][0][1])
gam_lib = {float(t[0]): float(t[1]) for t in cal["targets"]}
psi_lib = dict(zip([float(t[0]) for t in cal["targets"]], cal["psi_today"]))
log(name, kind, "rule kappa", kappa, "m", m_first, "f", f_scr, "library gamma", gam_lib, "today psi", psi_lib)
JS = [2, 4, 8]


def found_of(truth, k):
    """Nc[q, c]: the true visible top k of each query in each cluster."""
    t = truth[:, :k]
    q = np.repeat(np.arange(len(t)), k)[t.ravel() >= 0]
    Nc = np.zeros((len(t), K))
    np.add.at(Nc, (q, ecl[t.ravel()[t.ravel() >= 0]]), 1)
    return Nc


def tau_solve(mu, sg, n, target, it=80):
    """sum_j n_j Phi-bar((t - mu_j) / sg_j) = target per row (n 0 or sg <= 0: left out); -inf where even t -> -inf
    gives less (every priced cluster then read)."""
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


def plan(MU, SD, RS, nv, k, stage2=None):
    """Per query and cluster: the least gamma at which the rule reads the cluster (g) and at which it prices it (gs),
    inf for a cluster holding no visible row; and the clusters read whatever gamma (first)."""
    nq = MU.shape[0]
    live = nv > 0
    key4 = np.where(live[None, :], MU + 4 * RS, -np.inf)
    order = np.argsort(-key4, axis=1, kind="stable")
    M = order[:, :m_first]
    rows = np.arange(nq)[:, None]
    muM, sgM, nM = MU[rows, M], SD[rows, M], np.broadcast_to(nv[M], M.shape).astype(np.float64)
    nM = np.where(np.isfinite(key4[rows, M]), nM, 0.0)
    delta = np.zeros(nq); rho = np.ones(nq); kth = np.full(nq, -np.inf); first = np.zeros((nq, K), bool)
    if stage2 is not None:
        J, zm, top, j = stage2
        z = zm[:, :j].sum(1)
        two = z[:, 0] >= 2
        delta = np.where(two, z[:, 1] / np.maximum(z[:, 0], 1), 0.0)
        rho = np.where(two, np.sqrt(np.maximum(z[:, 2] / np.maximum(z[:, 0], 1) - delta ** 2, 0)), 1.0)
        rho = np.maximum(rho, 0.05)
        best = np.sort(top[:, :j].reshape(nq, -1), 1)[:, ::-1]
        kth = best[:, k - 1] if k <= best.shape[1] else np.full(nq, -np.inf)
        Jj = J[:, :j]
        first[rows, Jj] = live[Jj]
    tau = tau_solve(muM + delta[:, None] * sgM, rho[:, None] * sgM, nM, kappa * k)
    tau = np.maximum(tau, kth)
    ok = (sgM > 0) & (RS[rows, M] > 0) & (nM > 0)
    lr = np.where(ok, np.log(np.where(ok, sgM / np.where(RS[rows, M] > 0, RS[rows, M], 1), 1)), 0).sum(1)
    rho_s = np.where(ok.sum(1) > 0, np.exp(lr / np.maximum(ok.sum(1), 1)), 1.0)
    t = tau[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        zeta = np.where(SD > 0, (t - MU - delta[:, None] * SD) / (rho[:, None] * SD), np.where(MU >= t, -np.inf, np.inf))
        d = f_scr * rho_s[:, None] * RS
        zs = np.where(d > 0, ((t - MU) / d - delta[:, None]) / rho[:, None], np.where(MU >= t, -np.inf, np.inf))
    isM = np.zeros((nq, K), bool)
    isM[rows, M] = np.isfinite(key4[rows, M])
    zs = np.where(isM, -np.inf, zs)
    zeta = np.where(np.isnan(zeta), np.inf, zeta)
    g = np.maximum(zeta, zs)
    g = np.where(first, -np.inf, g)
    g = np.where(live[None, :], g, np.inf)
    gs = np.where(live[None, :], np.where(first, -np.inf, zs), np.inf)
    return dict(g=g, gs=gs, key4=key4, order=order)


def calibrate(g, Nc, k, target):
    """The least gamma whose mean recall (clusters with g <= gamma read) reaches the target, idealised, no top-up."""
    o = np.argsort(g, axis=None, kind="stable")
    gf, nf = g.ravel()[o], Nc.ravel()[o]
    cf = np.cumsum(nf) / (g.shape[0] * k)
    i = int(np.searchsorted(cf, target - 1e-12))
    return float(gf[min(i, len(gf) - 1)]) if i < len(gf) else np.inf


def deliver(P, gamma, Nc, nv, k):
    """Mean recall@k, visible rows, clusters and sigmas at gamma (with the top-up to k visible rows)."""
    sel = P["g"] <= gamma
    have = (sel * nv[None, :]).sum(1)
    short = np.flatnonzero(have < k)
    for q in short:                                   # clusters by mu + 4 rad s until k visible rows
        for c in P["order"][q]:
            if have[q] >= k or not np.isfinite(P["key4"][q, c]):
                break
            if not sel[q, c]:
                sel[q, c] = True; have[q] += nv[c]
    sig = (P["gs"] <= gamma).sum(1)
    return dict(recall=float((sel * Nc).sum(1).mean() / k), rows=float(have.mean()), clusters=float(sel.sum(1).mean()),
                sigmas=float(sig.mean()), short=len(short))


def today_at_psi(f, k, psi):
    """Today's stop interpolated (linearly in psi) to psi on set f's test queries."""
    P = Td["psis"]
    if not np.isfinite(psi) or psi > P[-1]:
        return None
    i = min(int(np.searchsorted(P, psi)), len(P) - 1)
    w = 0.0 if i == 0 else (psi - P[i - 1]) / (P[i] - P[i - 1])
    v = lambda m: float((1 - w) * Td[f"test_{f}_{k}_{m}"][i - 1].mean() + w * Td[f"test_{f}_{k}_{m}"][i].mean()) if i else float(Td[f"test_{f}_{k}_{m}"][0].mean())
    return dict(psi=float(psi), recall=v("found") / k, recall_ans=v("found_ans") / k, rows=v("rows"), clusters=v("clusters"), sigmas=v("sigmas"))


def psi_for(rec, target):
    """The least psi (linear between grid points) at which the mean recall curve rec (over Td['psis']) reaches target."""
    P = Td["psis"]
    i = int(np.argmax(rec >= target - 1e-12))
    if rec[i] < target - 1e-12:
        return np.inf
    if i == 0:
        return float(P[0])
    return float(P[i - 1] + (target - rec[i - 1]) / (rec[i] - rec[i - 1]) * (P[i] - P[i - 1]))


# the calibrations, unfiltered training queries
MUt, SDt, RSt = St["MU_train"], St["SD_train"], St["RS_train"]
Nct = found_of(Tr["train_truth_none"], 10)
gam = {}
Pt = plan(MUt, SDt, RSt, nc, 10)
gam["stage1"] = {r: calibrate(Pt["g"], Nct, 10, r) for r in TARGETS}
for j in JS:
    Pj = plan(MUt, SDt, RSt, nc, 10, (Tr["train_J_none"], Tr["train_zm_none"], Tr["train_top_none"], j))
    gam[f"stage2_{j}"] = {r: calibrate(Pj["g"], Nct, 10, r) for r in TARGETS}
psi_unf = {r: psi_for(Td["train_none_10_found"].mean(1) / 10, r) for r in TARGETS}
log("gamma (idealised, unfiltered training)", gam, "today's psi (idealised, training)", psi_unf)

MU, SD, RS = St["MU_test"], St["SD_test"], St["RS_test"]
res = dict(name=name, kind=kind, rule=dict(kappa=kappa, m=m_first, f=f_scr), gamma=gam, gamma_lib=gam_lib, psi_unf=psi_unf,
           psi_lib=psi_lib, sets={})
g_rand = {}
runs = [(f, 10) for f in SETS] + [("none", 1), ("none", 100), ("region-25", 1), ("region-25", 100)]
for f, k in runs:
    nv = Tr[f"nvis_{f}"].astype(np.float64)
    Nc = found_of(Tr[f"test_truth_{f}"], k)
    sf, nvis, lim = scan_first(nv, nc)
    row = dict(set=f, k=k, nvis=nvis, scan_first=sf, scan_lim=lim, live=int((nv > 0).sum()), targets={})
    P1 = plan(MU, SD, RS, nv, k)
    P2 = {j: plan(MU, SD, RS, nv, k, (Tr[f"test_J_{f}"], Tr[f"test_zm_{f}"], Tr[f"test_top_{f}"], j)) for j in JS} if k == 10 else {}
    rec_today = Td[f"test_{f}_{k}_found"].mean(1) / k
    for r in TARGETS:
        e = {}
        e["stage1"] = dict(gamma=gam["stage1"][r], **deliver(P1, gam["stage1"][r], Nc, nv, k))
        e["stage1_libgamma"] = dict(gamma=gam_lib[r], **deliver(P1, gam_lib[r], Nc, nv, k))
        g3 = calibrate(P1["g"], Nc, k, r)
        e["stage3"] = dict(gamma=g3, **deliver(P1, g3, Nc, nv, k))
        # the gamma of a random set of the same share (what a calibration could make itself, thinning its example
        # queries' index at random), carried to every set of that share
        if k == 10 and f == "random-25":
            g_rand[r] = g3
        if k == 10 and f in ("random-25", "region-25", "bottom-25", "top-25"):
            e["stage3_random"] = dict(gamma=g_rand[r], **deliver(P1, g_rand[r], Nc, nv, k))
        for j, Pj in P2.items():
            e[f"stage2_{j}"] = dict(gamma=gam[f"stage2_{j}"][r], **deliver(Pj, gam[f"stage2_{j}"][r], Nc, nv, k))
            g3 = calibrate(Pj["g"], Nc, k, r)
            e[f"stage2_{j}+3"] = dict(gamma=g3, **deliver(Pj, g3, Nc, nv, k))
        e["today_unf"] = today_at_psi(f, k, psi_unf[r])
        e["today_set"] = today_at_psi(f, k, psi_for(rec_today, r))
        row["targets"][str(r)] = e
        s1, t1, ts = e["stage1"], e["today_unf"], e["today_set"]
        log(f"{f:<10} k {k:<3} {r}: stage1 rec {s1['recall']:.3f} rows {s1['rows']:.0f} cl {s1['clusters']:.1f} | "
            f"stage3 g {e['stage3']['gamma']:.2f} rows {e['stage3']['rows']:.0f} | "
            + (" ".join(f"s2_{j} {e[f'stage2_{j}']['recall']:.3f}/{e[f'stage2_{j}']['rows']:.0f}" for j in P2) + " | ")
            + (f"today@unf {t1['recall']:.3f}/{t1['rows']:.0f} " if t1 else "today@unf - ")
            + (f"today@set psi {ts['psi']:.2f} rows {ts['rows']:.0f}" if ts else "today@set -"))
    res["sets"][f"{f}@{k}"] = row
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/replay_{name}_{kind}.json", "w"), indent=1)
log("written")
