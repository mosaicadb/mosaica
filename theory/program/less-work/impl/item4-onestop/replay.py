# Offline replay of the static one-price stop (handover item 4, risk 1) on a library index, with the library's own
# sigma_c(q) against the exact one. IDEALISED READER: whole clusters, exact scores inside them; rows counted to a mean
# recall@10 against exact truth.
#
# Arms (mu, sigma): exact (corpus rows), lib (the library's int8 centres and 16-direction sigma), and the two mixes
# libmu_exsd / exmu_libsd to say which of the two moves the result.
# Readers, per arm (oneprice_topM: tau-hat summed over the top M clusters by mu + 4 sigma only):
#   fixed    today's fixed cluster count in mu + psi sigma order (psi chosen on training queries at each recall); the
#            gate's baseline. Also `fixed_normal`: the gate's own baseline order (normal-law key at the plug-in tau,
#            kappa from training), for the cross-check against the cluster-law gate.
#   oneprice tau-hat by 36-step bisection over all K (normal law), kappa in {1, 4, 16} chosen on training queries; one
#            cut zeta_c <= gamma over all queries; rows at equal mean recall on test (gamma set on test, as the gate
#            counts it), and separately gamma chosen on training queries and carried to test (delivered recall).
#   muonly   sigma replaced by a per-cluster constant (its mean over the training queries, hardness gate's variant):
#            the same one-price cut.
#   python3 replay.py <name> <index name>  ->  out/replay_<index name>.csv
import csv, os, sys
import numpy as np
from common4 import (WORK, HERE, RECALLS, KAPPAS, PSIS, log, query_sets, found_matrix, fixed_rows, oneprice,
                     apply_cut, tau_bisect, zeta_key, top_mask)

name, iname = sys.argv[1], sys.argv[2]
D = np.load(f"{WORK}/{name}/{iname}/stats.npz")
names = [str(x) for x in D["names"]]; sid = D["sid"]
nc = D["nc"].astype(np.float64); ecl = D["ecl"].astype(np.int64); K = len(nc)
qs = query_sets(name)
ARMS = {"exact": ("MU_E", "SD_E"), "lib": ("MU_L", "SD_L"), "libmu_exsd": ("MU_L", "SD_E"), "exmu_libsd": ("MU_E", "SD_L")}
rows_out = []


def emit(**kw):
    rows_out.append(dict(dataset=name, index=iname, K=K, **kw))


for kind, d in qs.items():
    m = {role: sid == names.index(f"{role}_{kind}") for role in ("test", "train")}
    Nc = {role: found_matrix(ecl, d[role][1], K) for role in ("test", "train")}
    # corpus-row training queries: each row excluded from its own answers already (train_sample.py)
    # agreement of the library's statistics with the exact ones, test queries, over every cluster and over each
    # query's 30 clusters of largest exact mu + 3 sigma (where the cut is decided): mu as (mu_lib - mu_exact) /
    # sigma_exact, sigma as sigma_lib / sigma_exact; p10 (param), median (rows), p90 (clusters)
    te = m["test"]
    ME, SE, ML, SL = D["MU_E"][te], D["SD_E"][te], D["MU_L"][te], D["SD_L"][te]
    top = np.zeros(ME.shape, bool)
    np.put_along_axis(top, np.argsort(-(ME + 3 * SE), 1)[:, :30], True, 1)
    for lab, v in (("mu_err_in_sigmas", (ML - ME) / np.maximum(SE, 1e-12)), ("sigma_ratio", SL / np.maximum(SE, 1e-12))):
        for where, sel in (("all", np.ones_like(top)), ("top30", top)):
            x = v[sel]
            emit(kind=kind, arm="diag", reader=f"{lab} {where}", param=float(np.percentile(x, 10)), recall="",
                 rows=float(np.median(x)), clusters=float(np.percentile(x, 90)), delivered="", chosen_on="")
    for arm, (mk, sk) in ARMS.items():
        MU = {role: D[mk][m[role]] for role in m}
        SD = {role: D[sk][m[role]] for role in m}
        sbar = SD["train"].mean(0)
        SDmu = {role: np.broadcast_to(sbar[None, :], SD[role].shape) for role in m}
        res = {}
        for role in m:
            for psi in PSIS:
                res[(role, "fixed", psi)] = fixed_rows(MU[role] + psi * SD[role], nc, Nc[role])
            for kap in KAPPAS:
                for lab, S in (("oneprice", SD[role]), ("muonly", SDmu[role])):
                    t = tau_bisect(MU[role], S, nc, kap)
                    key = zeta_key(MU[role], S, t)
                    res[(role, lab, kap)] = oneprice(key, nc, Nc[role])
                    res[(role, lab + "_key", kap)] = key
                    if lab == "oneprice":
                        res[(role, "fixed_normal", kap)] = fixed_rows(key, nc, Nc[role])
                # tau-hat with its sum restricted to the top M clusters by mu + 4 sigma (risk 2's cheap solve), the
                # same rule on training and test: does the cut care?
                for M in (32, 64):
                    if M < K:
                        t = tau_bisect(MU[role], SD[role], nc, kap, mask=top_mask(MU[role], SD[role], M))
                        key = zeta_key(MU[role], SD[role], t)
                        res[(role, f"oneprice_top{M}", kap)] = oneprice(key, nc, Nc[role])
                        res[(role, f"oneprice_top{M}_key", kap)] = key
        for r in RECALLS:
            # fixed count, psi from training
            for fam, params in (("fixed", PSIS), ("fixed_normal", KAPPAS)):
                p = min(params, key=lambda p: (np.nan_to_num(res[("train", fam, p)][r], nan=np.inf), p))
                emit(kind=kind, arm=arm, reader=fam, param=p, recall=r, rows=res[("test", fam, p)][r], clusters="",
                     delivered="", chosen_on="train")
            for fam in ("oneprice", "muonly", "oneprice_top32", "oneprice_top64"):
                if ("train", fam, 1) not in res:
                    continue
                p = min(KAPPAS, key=lambda p: res[("train", fam, p)][r][0])
                rw, cl, _ = res[("test", fam, p)][r]
                emit(kind=kind, arm=arm, reader=fam, param=p, recall=r, rows=rw, clusters=cl, delivered=r,
                     chosen_on="train(kappa); gamma at equal test recall")
                # gamma (the key threshold) from training, carried to test
                g = res[("train", fam, p)][r][2]
                rw, cl, rec = apply_cut(res[("test", fam + "_key", p)], g, nc, Nc["test"])
                emit(kind=kind, arm=arm, reader=fam + "_carried", param=p, recall=r, rows=rw, clusters=cl,
                     delivered=rec, chosen_on="train(kappa, gamma)")
                # kappa chosen on test too (reference)
                pt = min(KAPPAS, key=lambda p: res[("test", fam, p)][r][0])
                rw, cl, _ = res[("test", fam, pt)][r]
                emit(kind=kind, arm=arm, reader=fam + "_testkappa", param=pt, recall=r, rows=rw, clusters=cl,
                     delivered=r, chosen_on="test")
        log(kind, arm, "done")

os.makedirs(f"{HERE}/out", exist_ok=True)
with open(f"{HERE}/out/replay_{iname}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows_out[0])); w.writeheader(); w.writerows(rows_out)
log("written", f"out/replay_{iname}.csv")
