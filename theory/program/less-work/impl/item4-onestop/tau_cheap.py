# Handover item 4, risk 2 offline: cheap plug-in thresholds against the gate's full solve.
#   full    36 bisection steps of sum_c n_c Phi-bar((t - mu_c)/sigma_c) = kappa k over all K clusters (laws.py tau_hat).
#   cheap   Newton steps on f(t) = ln sum_S n_c Phi-bar(z_c) - ln(kappa k), z_c = (t - mu_c)/sigma_c,
#           f'(t) = -sum_S n_c phi(z_c)/sigma_c / sum_S n_c Phi-bar(z_c), kept inside the bracket the signs of f give
#           (a step leaving it is replaced by bisection), stopped when a step is below 1e-7 or after `maxit`, from
#           t0 = the k-th best mu_c + a sigma_c (a = 2, the handover's start, or a = 4). S is
#             all       every cluster;
#             topM      the M clusters of largest mu_c + 4 sigma_c (the handover's restriction), M in {32, 64, 128};
#             z6        {c: mu_c + 6 sigma_c >= t} at the start, and after the solve every cluster with
#                       mu_c + 6 sigma_c >= tau added and the solve resumed until none is missing (a comparison per
#                       cluster, no tail evaluation): the clusters left out contribute below n_c Phi-bar(6) each.
# Checked on every test query of the index's export, library mu and sigma (the arm the library would run), each kappa:
# |tau_cheap - tau_full| (max, p99, share within 1e-4), the share of (query, cluster) cut decisions zeta <= gamma that
# change (gamma 0.5 .. 3), Newton iterations, tail evaluations (iterations x |S|, the cost in the library's terms,
# against 36 K), and a per-query numpy time (one query at a time; an indication only, numpy overhead dominates).
#   python3 tau_cheap.py <name> <index name>  ->  out/tau_<index name>.csv
import csv, os, sys, time
import numpy as np
from scipy.special import log_ndtr
from common4 import WORK, HERE, KAPPAS, K_ANS, log, tau_bisect

name, iname = sys.argv[1], sys.argv[2]
D = np.load(f"{WORK}/{name}/{iname}/stats.npz")
names = [str(x) for x in D["names"]]; sid = D["sid"]
nc = D["nc"].astype(np.float64); K = len(nc)
LN2PI = 0.5 * np.log(2 * np.pi)
LNNC = np.log(nc)


def newton(mu, sg, lnn, target, t, maxit, tol=1e-7):
    lo, hi = -np.inf, np.inf
    it = 0
    for it in range(1, maxit + 1):
        z = (t - mu) / sg
        lf = log_ndtr(-z) + lnn
        mx = lf.max()
        w = np.exp(lf - mx)
        sw = w.sum()
        f = mx + np.log(sw) - target
        if f > 0:
            lo = t
        else:
            hi = t
        g = -np.exp(-0.5 * z * z - LN2PI + lnn - np.log(sg) - mx).sum() / sw
        tn = t - f / g if g < 0 else np.nan
        if not (lo <= tn <= hi):
            if np.isfinite(lo) and np.isfinite(hi):
                tn = (lo + hi) / 2
            else:
                tn = t + (0.05 if f > 0 else -0.05)
        step = abs(tn - t)
        t = tn
        if step < tol:
            break
    return t, it


def cheap(mu, sg, kappa, rule, a=2.0, maxit=8, k=K_ANS):
    target = np.log(kappa * k)
    t0 = np.partition(mu + a * sg, K - k)[K - k]
    if rule == "all":
        t, it = newton(mu, sg, LNNC, target, t0, maxit)
        return t, it, it * K
    if rule.startswith("top"):
        M = int(rule[3:])
        S = np.argpartition(-(mu + 4 * sg), M - 1)[:M]
        t, it = newton(mu[S], sg[S], LNNC[S], target, t0, maxit)
        return t, it, it * M
    # z6: grow S until every cluster within 6 sigma of tau is in it
    u6 = mu + 6 * sg
    S = u6 >= t0
    t, its, ev = t0, 0, 0
    while True:
        t, it = newton(mu[S], sg[S], LNNC[S], target, t, maxit)
        its += it; ev += it * int(S.sum())
        miss = (u6 >= t) & ~S
        if not miss.any():
            return t, its, ev
        S |= miss


out = []
for nm in names:
    if not nm.startswith("test_"):
        continue
    m = sid == names.index(nm)
    MU, SD = D["MU_L"][m], np.maximum(D["SD_L"][m], 1e-9)
    nq = len(MU)
    for kap in KAPPAS:
        full = tau_bisect(MU, SD, nc, kap)
        t1 = time.perf_counter()
        for i in range(nq):
            tau_bisect(MU[i:i + 1], SD[i:i + 1], nc, kap)
        us_full = (time.perf_counter() - t1) / nq * 1e6
        for rule in ["all", "z6"] + [f"top{M}" for M in (32, 64, 128) if M < K]:
            for a in (2.0, 4.0):
                for maxit in (3, 4, 8):
                    t1 = time.perf_counter()
                    res = [cheap(MU[i], SD[i], kap, rule, a, maxit) for i in range(nq)]
                    us = (time.perf_counter() - t1) / nq * 1e6
                    tc = np.array([r[0] for r in res]); its = np.array([r[1] for r in res])
                    ev = np.array([r[2] for r in res])
                    err = np.abs(tc - full)
                    zf = (full[:, None] - MU) / SD; zc = (tc[:, None] - MU) / SD
                    flips = np.mean([np.mean((zf <= g) != (zc <= g)) for g in (0.5, 1, 1.5, 2, 2.5, 3)])
                    out.append(dict(dataset=name, index=iname, queries=nm, K=K, kappa=kap, rule=rule, start_a=a,
                                    maxit=maxit, max_abs_err=float(err.max()),
                                    p99_abs_err=float(np.percentile(err, 99)),
                                    share_within_1e4=float(np.mean(err <= 1e-4)), cut_flip_share=float(flips),
                                    iters_mean=float(its.mean()), iters_max=int(its.max()),
                                    tail_evals_mean=float(ev.mean()), tail_evals_max=int(ev.max()),
                                    tail_evals_full=36 * K, us_cheap_numpy=us, us_full_numpy=us_full))
        log(nm, kap, "done")
os.makedirs(f"{HERE}/out", exist_ok=True)
with open(f"{HERE}/out/tau_{iname}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
log("written")
