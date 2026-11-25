# Measurement 3a: the order. Clusters read whole, in decreasing expected true neighbours per row under each law,
# a fixed cluster count for every query (gate A's reader and interpolation). Every law's free parameter (kappa of the
# plug-in threshold, or psi) is chosen on the TRAINING queries; test-chosen values are reported alongside, marked.
#   python3 orders.py <name> <pc> <seed>  -> out/orders_<name>_pc<pc>_s<seed>.csv
import csv, sys
import numpy as np
from scipy.stats import norm
from scipy.special import log_ndtr
from common import WORK, HERE, RECALLS, K_ANS, log, part_path, query_sets, curves, at, found_matrix
from laws import EmpTail, Law, tau_hat, fit_scale, fit_nonpar, TS

name, pc, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
D = np.load(f"{WORK}/{name}/pass_pc{pc}_s{seed}.npz")
qs = query_sets(name)
names = [str(x) for x in D["names"]]; kinds = [str(x) for x in D["kinds"]]
sid = D["sid"]; nc = D["nc"].astype(np.float64); K = len(nc)
assign = np.load(part_path(name, pc, seed))["assign"]
MU, SD = D["MU"].astype(np.float64), D["SD"].astype(np.float64)
rank = D["rank"]; hist = D["hist"]; pe = D["pair_exc"]
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8]
KAPPAS = [1, 4, 16]
VI = {"gauss": 0, "key": 1, "res": 2, "qmetric": 3, "p16": 4}
out = []


def rows_at(key, Nc):
    rw, rec, _, _ = curves(key, nc, Nc)
    return {r: at(rw, rec, r) for r in RECALLS}


def oneprice(key, Nc):
    """Theorem 6.2.4's one price: read every (query, cluster) whose expected neighbours per row (the key) is above
    one threshold for all queries; a static, per-query cluster count. Rows at a mean recall; clusters read."""
    nq = key.shape[0]
    o = np.argsort(-key, axis=None, kind="stable")
    cr = np.cumsum(np.broadcast_to(nc[None, :], key.shape).ravel()[o]) / nq
    cf = np.cumsum(Nc.ravel()[o]) / (nq * K_ANS)
    out = {}
    for r in RECALLS:
        i = int(np.searchsorted(cf, r - 1e-12))
        out[r] = (float(cr[min(i, len(cr) - 1)]), (i + 1) / nq)
    return out


for kind in kinds:
    te, tr = names.index(f"test_{kind}"), names.index(f"train_{kind}")
    sets = {"test": sid == te, "train": sid == tr}
    Nc = {"test": found_matrix(assign, qs[f"test_{kind}"][1], K), "train": found_matrix(assign, qs[f"train_{kind}"][1], K)}
    # ---- laws fitted on training pairs whose cluster is among the query's 100 best (mu + 3 sigma)
    common = EmpTail(hist[0, tr, :5].sum(0))
    emp_key = EmpTail(hist[1, tr, :5].sum(0))
    emp_q = EmpTail(hist[3, tr, :5].sum(0))
    rel = rank[sets["train"]] < 100
    rowsK = rel.sum(0) * nc
    cnt = np.stack([(pe[0, ti][sets["train"]] * rel).sum(0) for ti in range(len(TS))]).astype(np.float64)
    a_c = fit_scale(common, cnt, rowsK)
    clt = fit_nonpar(common, cnt, rowsK)
    q16k = D["q16_key"].astype(np.float64); q16q = D[f"q16_qmetric_{kind}"].astype(np.float64)
    laws = {"normal": Law("normal"), "common": Law("common", base=common),
            "mix_key": Law("mix", nu16=q16k), "mix_key_emp": Law("mix", base=emp_key, nu16=q16k),
            "mix_qmetric": Law("mix", nu16=q16q), "mix_qmetric_emp": Law("mix", base=emp_q, nu16=q16q),
            "scale_fit": Law("scale", base=common, a_c=a_c), "nonpar_fit": Law("nonpar", base=common, cl_logsf=clt)}
    log(kind, "common decay 3-6 %.2f, a_c sd %.3f (median %.3f)" % (common.decay(), a_c.std(), np.median(a_c)))
    res = {}
    for role, m in sets.items():
        mu, sg = MU[m], SD[m]
        # mu + psi sigma, and clairvoyant
        for psi in PSIS:
            res[(role, "mupsi", psi)] = rows_at(mu + psi * sg, Nc[role])
        res[(role, "clairvoyant", "")] = rows_at(Nc[role] / nc[None, :] * 1e3 + (mu + 3 * sg) * 1e-3, Nc[role])
        # 06 test 3: mu + psi a_c(psi) sigma with a_c from the key scales (Proposition 1.2), and from upsilon
        for lab, nu in (("mupsi_ac_key", q16k), ("mupsi_ac_qmetric", q16q)):
            for psi in PSIS[1:]:
                p = np.exp(log_ndtr(-psi / nu)).mean(1)                    # E_c Phi-bar(psi / nu~)
                ac = psi / norm.isf(np.maximum(p, 1e-300))
                res[(role, lab, psi)] = rows_at(mu + psi * ac[None, :] * sg, Nc[role])
        for ln_, law in laws.items():
            for kap in KAPPAS:
                t = tau_hat(law, mu, sg, nc, kap)
                key = law.logsf((t[:, None] - mu) / np.maximum(sg, 1e-9))
                res[(role, ln_, kap)] = rows_at(key, Nc[role])
                res[(role, "oneprice:" + ln_, kap)] = oneprice(key, Nc[role])
        log(kind, role, "done")
    families = sorted({(o) for (_, o, _) in res})
    for fam in families:
        params = sorted({p for (rl, o, p) in res if o == fam and rl == "train"}, key=str)
        for r in RECALLS:
            def best(role):
                c = [(res[(role, fam, p)][r][0], p) for p in params if not np.isnan(res[(role, fam, p)][r][0])]
                return min(c)[1] if c else params[0]
            for how in ("train", "test"):
                p = best(how)
                rw, cl = res[("test", fam, p)][r]
                out.append(dict(dataset=name, kind=kind, pc=pc, seed=seed, order=fam, param=p, chosen_on=how,
                                recall=r, rows=rw, clusters=cl, centres=K))

with open(f"{HERE}/out/orders_{name}_pc{pc}_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
log("written")
