# Design check for the library build (offline, idealised reader, library mu and sigma): the one-price cut when exact
# sigma is computed only for a screened set of clusters, the rest judged by a cheap proxy (the stream's spread
# rad_c sqrt(q'Cq / tr C), C the pooled within-cluster covariance, as adaptive.rs's stream uses; here C is estimated from
# 200,000 corpus rows, `proxy_<kind>.npy` written by the scratch script described in NOTEBOOK.md).
#   rule "full":   tau-hat over every cluster with exact sigma; read zeta_c <= gamma (the replay's rule).
#   rule "screen": tau-hat over the M clusters of largest mu + 4 proxy (exact sigma for them); the proxy scaled per query by
#                  the geometric mean of sigma / proxy over those M; then every cluster with mu + gamma f rho proxy >= tau-hat
#                  gets its exact sigma and is read if mu + gamma sigma >= tau-hat.
# Rows at mean recall by a gamma sweep (linear interpolation between grid points), sigma computed a query.
#   python3 design_screen.py <name> <index>
import sys
import numpy as np
from scipy.special import log_ndtr
from common4 import WORK, RECALLS, K_ANS, query_sets, found_matrix, tau_bisect, top_mask

name, iname = sys.argv[1], sys.argv[2]
D = np.load(f"{WORK}/{name}/{iname}/stats.npz")
names = [str(x) for x in D["names"]]; nc = D["nc"].astype(np.float64); ecl = D["ecl"].astype(np.int64); K = len(nc)
G = np.arange(0.0, 7.0, 0.05)


def sweep(sel_fn, Nc):
    rows, rec, sig = [], [], []
    for g in G:
        sel, ns = sel_fn(g)
        rows.append((sel * nc).sum(1).mean()); rec.append((sel * Nc).sum(1).mean() / K_ANS); sig.append(ns)
    rows, rec, sig = map(np.array, (rows, rec, sig))
    out = {}
    for r in RECALLS:
        i = int(np.argmax(rec >= r))
        if rec[i] < r:
            out[r] = (np.nan, np.nan); continue
        f = 0 if i == 0 else (r - rec[i - 1]) / (rec[i] - rec[i - 1])
        lin = lambda a: a[i - 1] + f * (a[i] - a[i - 1]) if i else a[0]
        out[r] = (lin(rows), lin(sig))
    return out


for kind, d in query_sets(name).items():
    m = D["sid"] == names.index(f"test_{kind}")
    MU, SD = D["MU_L"][m], np.maximum(D["SD_L"][m], 1e-9)
    P = np.load(f"{WORK}/{name}/{iname}/proxy_{kind}.npy")
    Nc = found_matrix(ecl, d["test"][1], K)
    for kap in (16,):
        t = tau_bisect(MU, SD, nc, kap)[:, None]
        full = sweep(lambda g: (MU + g * SD >= t, float(K)), Nc)
        print(name, kind, "kappa", kap, "full", {r: round(v[0]) for r, v in full.items()})
        for M in (8, 16, 32):
            S = top_mask(MU, P, M)
            ts = tau_bisect(MU, SD, nc, kap, mask=S)[:, None]
            # per-query correction of the proxy from the exact sigmas of S (geometric mean of the ratio)
            rho = np.exp((np.log(SD / P) * S).sum(1, keepdims=True) / M)
            for f in (1.0, 1.15, 1.3, 1.5):
                def sel(g):
                    cand = S | (MU + g * f * rho * P >= ts)
                    return cand & (MU + g * SD >= ts), float(cand.sum(1).mean())
                o = sweep(sel, Nc)
                print("   M %3d f %.2f" % (M, f), " ".join("%.2f: rows %.3f sig %.0f" % (r, o[r][0] / full[r][0], o[r][1]) for r in RECALLS))
