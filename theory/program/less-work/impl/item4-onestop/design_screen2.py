# Follow-up 2 (fewer sigmas), offline, library mu and sigma (stats.npz) and the stand-ins of proxy2.py: variants of the
# stop's plan that compute fewer exact sigmas, against the full rule (exact sigma everywhere, tau-hat over all K).
#   built:  M = 16 clusters of largest mu + 4 proxy priced, tau-hat over them (exact sigma), rho from them, screen f
#           (the library build of 26 Nov; proxy P0)
#   lean:   only E clusters priced first (largest mu + 4 proxy) for rho; tau-hat over the M of largest mu + 4 proxy
#           with sigma-hat (exact where priced, rho x proxy elsewhere); screen mu + gamma f rho proxy >= tau as before
# Rows over the full rule's at equal mean recall (gamma swept on test), sigmas computed a query, clusters read.
#   python3 design_screen2.py <name> <index>
import sys
import numpy as np
from common4 import WORK, RECALLS, K_ANS, query_sets, found_matrix, tau_bisect, top_mask

name, iname = sys.argv[1], sys.argv[2]
D = np.load(f"{WORK}/{name}/{iname}/stats.npz")
names = [str(x) for x in D["names"]]; nc = D["nc"].astype(np.float64); ecl = D["ecl"].astype(np.int64); K = len(nc)
G = np.arange(1.0, 7.0, 0.05)


def sweep(sel_fn, Nc):
    rows, rec, sig, rd = [], [], [], []
    for g in G:
        sel, ns = sel_fn(g)
        rows.append((sel * nc).sum(1).mean()); rec.append((sel * Nc).sum(1).mean() / K_ANS); sig.append(ns); rd.append(sel.sum(1).mean())
    rows, rec, sig, rd = map(np.array, (rows, rec, sig, rd))
    out = {}
    for r in RECALLS:
        i = int(np.argmax(rec >= r))
        if rec[i] < r:
            out[r] = (np.nan,) * 3; continue
        f = 0 if i == 0 else (r - rec[i - 1]) / (rec[i] - rec[i - 1])
        lin = lambda a: a[i - 1] + f * (a[i] - a[i - 1]) if i else a[0]
        out[r] = (lin(rows), lin(sig), lin(rd))
    return out


for kind, d in query_sets(name).items():
    m = D["sid"] == names.index(f"test_{kind}")
    MU, SD = D["MU_L"][m], np.maximum(D["SD_L"][m], 1e-9)
    PX = np.load(f"{WORK}/{name}/{iname}/proxy2_{kind}.npz")
    Nc = found_matrix(ecl, d["test"][1], K)
    kap = 16
    t = tau_bisect(MU, SD, nc, kap)[:, None]
    full = sweep(lambda g: (MU + g * SD >= t, float(K)), Nc)
    print(name, kind, "full rows", {r: round(v[0]) for r, v in full.items()}, "clusters", {r: round(v[2], 1) for r, v in full.items()})
    for pn in ("P0", "P2"):
        P = PX[pn]
        for E, M in ((16, 16), (8, 8), (4, 16), (4, 8), (2, 16)):
            Sx = top_mask(MU, P, E)                      # exact sigma, for rho (and tau where in the sum)
            rho = np.exp((np.log(SD / P) * Sx).sum(1, keepdims=True) / E)
            Sh = np.where(Sx, SD, rho * P)               # sigma-hat
            St = top_mask(MU, P, M)                      # tau's sum
            ts = tau_bisect(MU, Sh, nc, kap, mask=St)[:, None]
            for f in (1.0, 1.15, 1.3):
                def sel(g):
                    cand = Sx | (MU + g * f * rho * P >= ts)
                    return cand & (MU + g * SD >= ts), float(cand.sum(1).mean())
                o = sweep(sel, Nc)
                print(f"  {pn} E {E:2d} M {M:2d} f {f:.2f} " + " ".join(
                    f"{r}: rows {o[r][0] / full[r][0]:.3f} sig {o[r][1]:.0f} read {o[r][2]:.1f} |" for r in RECALLS))
