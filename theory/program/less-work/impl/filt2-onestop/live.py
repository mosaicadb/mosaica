# The live one-price stop, replayed (the owner's leads A to C). IDEALISED READER as rp.py (whole clusters, exact
# scores), the library's mu_c, sigma_c, rad s; the clusters priced first as the reader's (the m of largest mu + 4 rad s
# among those holding a visible row, grown to 2 kappa k visible rows; kappa scaled at the effective k as built).
# Per query one sequential run, reading the unread cluster of least LIVE zeta next:
#   after each read, delta-hat and rho-hat are the visible rows' z = (s - mu_c) / sigma_c moments so far, global
#   ("glob") or per unread cluster from the read clusters of most similar centroid, shrunk to the global ones ("loc",
#   lead B); tau-hat is re-solved with the read first-priced clusters' EXACT counts above t and the unread ones' model
#   terms n_c^vis Phi-bar((t - mu_c - delta_c sigma_c) / (rho_c sigma_c)) (lead A), floored by the running k-th best;
#   zeta_c = (tau - mu_c - delta_c sigma_c) / (rho_c sigma_c).
# The order does not depend on the dial, so one run gives every dial: the stop at gamma (lead A) is the first step
# whose least unread zeta exceeds gamma; the expected-miss stop at budget B (lead C) the first step whose
# E = sum_unread n_c^vis Phi-bar((kth - mu_c - delta_c sigma_c) / (rho_c sigma_c)) is at most B k. Both read on until
# k visible rows are held. Per step recorded: true top k found so far, visible rows, sigma'd clusters, least unread
# zeta, E, and the re-solve's work (clusters in the sum).
#   python3 live.py <name> <kind> <nq_test> <nq_train>  ->  W2/<name>/live_<kind>.npz
import os, sys, time
import numpy as np
from scipy.special import log_ndtr
from common2 import PREP, W1, W2, FIXED, INCL, log, query_sets

name, kind = sys.argv[1], sys.argv[2]
NQ, NT = int(sys.argv[3]), int(sys.argv[4])
import json
cal = json.load(open(f"{W1}/{name}/calib.json"))["kinds"][kind]["cal"]
KAPPA0 = float(cal["targets"][0][2]); M0 = int(cal["rules"][0][0])
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
N = X.shape[0]
St = np.load(f"{W1}/{name}/stats_{kind}.npz")
Tr = np.load(f"{W1}/{name}/truth_{kind}.npz")
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
TL = np.load(f"{W2}/{name}/tilt_{kind}.npz")
nc, ecl = St["nc"].astype(np.int64), St["ecl"].astype(np.int64)
K = len(nc)
perm = np.argsort(ecl, kind="stable")
starts = np.r_[0, np.cumsum(nc)]
cl_of_perm = np.repeat(np.arange(K), nc)
Xc = np.empty((N, X.shape[1]), np.float32)
for b in range(0, N, 200_000):
    Xc[b:b + 200_000] = X[perm[b:b + 200_000]]
cen = np.add.reduceat(Xc.astype(np.float64), starts[:-1]) / np.maximum(nc, 1)[:, None]
cen /= np.maximum(np.linalg.norm(cen, axis=1, keepdims=True), 1e-12)
SIM = cen @ cen.T                                 # centroid cosine, for the local shift
log("corpus in cluster order", Xc.shape)
# the sets: fixed (ids), tilted above dispersion 10, in-cluster (per query, by threshold)
vis_fixed = {}
for f in FIXED:
    v = np.zeros(N, bool); v[np.load(f"{W1}/{name}/vis_{f}.npy")] = True
    vis_fixed[f] = v[perm]
for f in ("tilt-0.25", "tilt-0.5", "tilt-1"):
    v = np.zeros(N, bool); v[TL[f"vis_{f}"]] = True
    vis_fixed[f] = v[perm]
SETS = ["none", "random-25", "random-1", "region-25", "region-1", "cap-1", "top-25", "bottom-25", "tilt-0.25", "tilt-0.5", "tilt-1"]
KAP = lambda keff: max(1.0, min(KAPPA0, KAPPA0 * 10 / keff))
CAP_READS, ZCAP = 400, 7.0
NCAND = 64         # the local shift is computed for the unread clusters of least global zeta only (the next read is among them)
LAM = 50.0          # shrinkage of the local shift: rows' worth of the global estimate
NB = 8              # read clusters of most similar centroid for the local shift


def tau_solve(read_sorted, mu, sg, n, target, lo, hi, it=40):
    """t with (count of read_sorted above t) + sum n Phi-bar((t - mu) / sg) = target; -inf if unreachable."""
    tot = len(read_sorted) + n.sum()
    if tot <= target:
        return -np.inf
    for _ in range(it):
        t = 0.5 * (lo + hi)
        c = len(read_sorted) - np.searchsorted(read_sorted, t, side="right")
        f = c + (n * np.exp(log_ndtr(-(t - mu) / sg))).sum() if len(n) else c
        if f > target:
            lo = t
        else:
            hi = t
    return 0.5 * (lo + hi)


def run(s, vmask, truth_k, k, keff, mu, sd, rs):
    """One query's live run under one visible set (vmask over the rows in cluster order). Returns per-step arrays for
    both shifts (glob, loc)."""
    vs = np.where(vmask, s, np.nan)
    nv = np.add.reduceat(vmask.astype(np.int64), starts[:-1]) * (nc > 0)
    live = np.flatnonzero(nv > 0)
    kappa = KAP(keff)
    # the clusters priced first (the reader's)
    key4 = mu + 4 * rs
    order = live[np.argsort(-key4[live], kind="stable")]
    cum = np.cumsum(nv[order])
    L = max(M0, 1 + int(np.argmax(cum >= 2 * kappa * k)) if cum[-1] >= 2 * kappa * k else len(order))
    Mset = np.zeros(K, bool); Mset[order[:min(L, len(order))]] = True
    # true top k per cluster
    tk = np.zeros(K); np.add.at(tk, truth_k, 1)
    out = {}
    for shift in ("glob", "loc"):
        unread = np.zeros(K, bool); unread[live] = True
        zn = np.zeros(K); zs = np.zeros(K); zss = np.zeros(K)     # per read cluster: n, sum z, sum z^2
        top = np.full(k, -np.inf)                                  # running k best (ascending)
        read_m = np.empty(0)                                       # read first-priced clusters' visible scores, sorted
        rec = dict(found=[], rows=[], minz=[], E=[], work=[])
        found = rows = 0
        lo0, hi0 = (mu - 10 * sd)[live].min(), (mu + 10 * sd)[live].max()
        tau_prev = -np.inf
        for step in range(CAP_READS + 1):
            # the moments and shifts
            Nz = zn.sum()
            if Nz >= 2:
                dg = zs.sum() / Nz
                rg = max(np.sqrt(max(zss.sum() / Nz - dg * dg, 0.0)), 0.05)
            else:
                dg, rg = 0.0, 1.0
            U = np.flatnonzero(unread)
            dU, rU = np.full(len(U), dg), np.full(len(U), rg)
            if shift == "loc" and Nz >= 2 and len(U):
                # candidates: least zeta under the global shift (tau from the last step)
                with np.errstate(divide="ignore", invalid="ignore"):
                    zg = (tau_prev - mu[U] - dg * sd[U]) / (rg * sd[U])
                ci = np.argsort(np.where(np.isfinite(zg), zg, -np.inf))[:NCAND] if len(U) > NCAND else np.arange(len(U))
                R = np.flatnonzero(zn > 0)
                S = SIM[np.ix_(U[ci], R)]
                if S.shape[1] > NB:
                    idx = np.argpartition(-S, NB - 1, axis=1)[:, :NB]
                    S = np.take_along_axis(S, idx, 1); RR = R[idx]
                else:
                    RR = np.broadcast_to(R, S.shape)
                w = np.maximum(S, 0) * zn[RR]
                m1 = (w * (zs[RR] / zn[RR])).sum(1)
                m2 = (w * (zss[RR] / zn[RR])).sum(1)
                W = w.sum(1)
                dl = (m1 + LAM * dg) / (W + LAM)
                e2 = (m2 + LAM * (rg * rg + dg * dg)) / (W + LAM)
                dU[ci] = dl
                rU[ci] = np.maximum(np.sqrt(np.maximum(e2 - dl * dl, 0.0)), 0.05)
            kth = top[0]
            # tau-hat: read first-priced clusters exact, unread first-priced modelled
            um = Mset[U]
            tau = tau_solve(read_m, mu[U[um]] + dU[um] * sd[U[um]], rU[um] * sd[U[um]], nv[U[um]].astype(float), kappa * k, lo0, hi0)
            tau = max(tau, kth)
            tau_prev = tau
            if len(U):
                with np.errstate(divide="ignore", invalid="ignore"):
                    zeta = (tau - mu[U] - dU * sd[U]) / (rU * sd[U])
                zeta = np.where(np.isfinite(zeta), zeta, -np.inf)
                j = int(np.argmin(zeta))
                minz = float(zeta[j])
                E = float((nv[U] * np.exp(log_ndtr(-(kth - mu[U] - dU * sd[U]) / (rU * sd[U])))).sum()) if np.isfinite(kth) else np.inf
            else:
                minz, E = np.inf, 0.0
            rec["found"].append(found); rec["rows"].append(rows); rec["minz"].append(minz); rec["E"].append(E)
            rec["work"].append(int(um.sum()))
            if not len(U) or step == CAP_READS or (minz > ZCAP and E < 1e-3 * k and rows >= k):
                break
            c = U[j]
            v = vs[starts[c]:starts[c + 1]]
            v = v[np.isfinite(v)]
            unread[c] = False
            found += tk[c]; rows += len(v)
            z = (v - mu[c]) / max(sd[c], 1e-12)
            zn[c], zs[c], zss[c] = len(z), z.sum(), (z * z).sum()
            top = np.sort(np.concatenate([top, v]))[-k:]
            if Mset[c]:
                read_m = np.sort(np.concatenate([read_m, v]))
        out[shift] = {key: np.array(val) for key, val in rec.items()}
    return out


def masks_for(qi, s, role):
    """The visible masks (cluster order) of the sets for this query."""
    m = {"none": np.ones(N, bool)}
    if role == "test":
        for f, v in vis_fixed.items():
            m[f] = v
        for f, hi_ in INCL.items():
            thr = Tr[f"test_thr_{f}"][qi]
            m[f] = s >= thr[cl_of_perm] if hi_ else s <= thr[cl_of_perm]
    return m


def truth_of(f, role, qi, k):
    if f == "none":
        t = T2[f"{role}_deep"][qi, :k]
    elif f.startswith("tilt"):
        t = TL[f"test_truth_{f}"][qi, :k]          # entity ids (tilt.py scores the corpus in entity order)
    else:
        t = Tr[f"test_truth_{f}"][qi, :k]
    t = t[t >= 0]
    return ecl[t]


def sweep(role, nq, sets, ks):
    d = query_sets(name)[kind]
    Q = d[role][0][:nq].astype(np.float32)
    selfid = d[role][2] if role == "train" else None
    inv = None
    if selfid is not None:
        inv = np.empty(N, np.int64); inv[perm] = np.arange(N)
    MU, SD, RS = St[f"MU_{role}"], St[f"SD_{role}"], St[f"RS_{role}"]
    res = {}
    t0 = time.time()
    for b in range(0, nq, 50):
        S = Q[b:b + 50] @ Xc.T
        for i in range(S.shape[0]):
            qi = b + i
            s = S[i].astype(np.float64)
            if inv is not None:
                s[inv[selfid[qi]]] = -np.inf
            ms = masks_for(qi, s, role)
            for f in sets:
                vm = ms[f] & np.isfinite(s)
                nvis = vm.sum()
                for k in ks:
                    keff = k * N / nvis
                    o = run(s, vm, truth_of(f, role, qi, k), k, keff, MU[qi], SD[qi], RS[qi])
                    for shift, r in o.items():
                        for key, val in r.items():
                            res.setdefault(f"{role}|{f}|{k}|{shift}|{key}", []).append(val)
        log(role, b + S.shape[0], "of", nq, f"{time.time() - t0:.0f}s")
    return res


if __name__ == "__main__":
    out = {}
    out.update(sweep("train", NT, ["none"], [10, 40]))
    out.update(sweep("test", NQ, SETS, [10]))
    # ragged per-query arrays into object arrays
    np.savez(f"{W2}/{name}/live_{kind}.npz", **{k: np.array(v, dtype=object) for k, v in out.items()})
    log("written")
