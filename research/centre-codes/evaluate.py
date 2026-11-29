"""The centre-code study: every first stage of codes.py on one partition's statistics (stats.py), under replay A's
criterion (layered.md section 6): the clusters the exact order reads to recall t at k = 10 (m of them, the same number
for every query), and the number D of centres the first stage must pass to the full score so that the survivors hold
99% of those (pooled over queries and clusters). Then the order read through the survivors only: rows to recall t
against the exact order's. Counts are measured; times are modelled (codes.RATES).

The exact key is the stored int8 centre's score + 3 sigma_c (sigma_c the exact spread of the cluster's scores); a first
stage ranks by its estimate + the same 3 sigma_c.

usage: python3 -I evaluate.py NAME    (NAME: a stats.py cache, e.g. laion965, glove-S250)   -> results/NAME.json
"""
import json
import os
import sys

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "4"

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import codes  # noqa: E402
from stats import CACHE, scaling  # noqa: E402

TG = (0.9, 0.95)
log = scaling.log


def ranks(key):
    o = np.argsort(-key, axis=1, kind="stable")
    r = np.empty_like(o)
    np.put_along_axis(r, o, np.broadcast_to(np.arange(key.shape[1]), o.shape), 1)
    return r


def reach(key, cnt, hits, live):
    """Mean rows and clusters to each of scaling.TARGETS (0.9, 0.95, 0.99) at k = 10."""
    _, cr, ch = scaling.curve(key, cnt, {10: hits}, live=live)
    return scaling.at_targets(cr.mean(0), ch[10].mean(0) / 10)


def main():
    name = sys.argv[1]
    z = np.load(os.path.join(CACHE, name + ".npz"))
    K, cnt, C = int(z["K"]), z["cnt"], z["C"].astype(np.float64)
    Q, sd, hits, kinds = z["Q"].astype(np.float64), z["sd"].astype(np.float64), z["hits"].astype(np.float64), z["kinds"]
    n = C.shape[1]
    Mq = z["Mq"].astype(np.float64) if bool(z["fit"]) else codes.int8_rows(C).astype(np.float64)
    alive = cnt > 0
    sp = codes.Space(C, cnt)
    log(name, "K", K, "n", n, "queries", len(Q), "empty clusters", int((~alive).sum()))
    prof_data = ((z["Xd"].astype(np.float64) @ sp.Vt.T) ** 2).mean(0)
    prof_qs = ((z["Qs"].astype(np.float64) @ sp.Vt.T) ** 2).mean(0)

    exact_mu = Q @ Mq.T
    key_x = exact_mu + scaling.PSI * sd
    key_x[:, ~alive] = -np.inf
    tot_sd = exact_mu[:, alive].std(1)

    cands = [("int8 full scan", None, codes.full_cost(K, n), dict())]
    for r in (32, 64):
        if r < sp.P.shape[1]:
            cands.append((f"sketch r={r} (float)", *codes.sketch(sp, r, quant=False)))
    for r in (16, 32, 64):
        if r < sp.P.shape[1]:
            cands.append((f"sketch r={r}", *codes.sketch(sp, r)))
    for B in (8, 16, 32, 64):
        for pn, pr in (("iso", None), ("data", prof_data), ("qs", prof_qs)):
            cands.append((f"ours {B} B ({pn})", *codes.ours(sp, B, pr)))
        cands.append((f"pq4 {B} B", *codes.pq(sp, B, 4)))
        cands.append((f"pq4 {B} B (pca)", *codes.pq(sp, B, 4, "pca")))
        cands.append((f"pq8 {B} B", *codes.pq(sp, B, 8)))
        if B in (16, 32):
            cands.append((f"pq8 {B} B (pca)", *codes.pq(sp, B, 8, "pca")))
    log("candidates built:", len(cands))

    subsets = {"all": np.ones(len(Q), bool)}
    if "image" in set(kinds.tolist()):
        subsets.update(image=kinds == "image", text=kinds == "text")
    out = dict(name=name, K=K, n=n, N=int(z["N"]), S=int(z["S"]), nq=len(Q), fit=bool(z["fit"]), rates=codes.RATES,
               evr={str(r): float(sp.evr[r - 1]) for r in (8, 16, 32, 64) if r <= len(sp.evr)}, subsets={})
    for sname, sel in subsets.items():
        kx, h, s_sd = key_x[sel], hits[sel], sd[sel]
        live = np.broadcast_to(alive, kx.shape)
        base = reach(kx, cnt, h, live)  # [(rows, clusters)] at 0.9, 0.95, 0.99
        # the same order with the exact means (scaling.py's key) for reference
        kmu = z["mu"][sel].astype(np.float64) + scaling.PSI * s_sd
        kmu[:, ~alive] = -np.inf
        base_mu = reach(kmu, cnt, h, live)
        rx = ranks(kx)
        need = {t: rx < int(np.ceil(base[i][1])) for i, t in enumerate(TG)}
        res = dict(nq=int(sel.sum()), exact={str(t): dict(rows=base[i][0], m=base[i][1]) for i, t in enumerate(TG)},
                   exact_mean_key={str(t): dict(rows=base_mu[i][0], m=base_mu[i][1]) for i, t in enumerate(TG)}, rows=[])
        for label, M, cost, info in cands:
            if M is None:
                est = exact_mu[sel]
            else:
                est = Q[sel] @ (M + sp.mbar).T
            err = (est - exact_mu[sel])[:, alive].std(1)
            kc = est + scaling.PSI * s_sd
            kc[:, ~alive] = -np.inf
            rc = ranks(kc)
            row = dict(label=label, info=info, cost=cost, err_rel=float((err ** 2).mean() / (tot_sd[sel] ** 2).mean()))
            for i, t in enumerate(TG):
                rk = rc[need[t]]
                D = int(np.quantile(rk, 0.99)) + 1
                D999 = int(np.quantile(rk, 0.999)) + 1
                if M is None:
                    tot = dict(cost)
                    got = base
                else:
                    # a sketch is a prefix of centres stored in the principal basis: survivors read the other n - r
                    sv = codes.survivors_cost(D, n - info.get("r", 0))
                    tot = {k: cost.get(k, 0) + sv.get(k, 0) for k in set(cost) | {"int8_bytes", "bytes"}}
                    got = reach(kx, cnt, h, live & (rc < D))
                    got999 = reach(kx, cnt, h, live & (rc < D999))
                row[str(t)] = dict(D=D, D999=D999, share=D / K, bytes=tot["bytes"],
                                   ns_low=codes.price(tot, 0), ns_high=codes.price(tot, 1),
                                   rows=got[i][0], clusters=got[i][1],
                                   rows_ratio=None if got[i][0] is None else got[i][0] / base[i][0],
                                   rows_ratio999=None if M is None or got999[i][0] is None else got999[i][0] / base[i][0])
            res["rows"].append(row)
            log(f"{sname:5s} {label:22s} rel.err {row['err_rel']:.3f}  " + "  ".join(
                f"t={t}: D {row[str(t)]['D']:5d} ({row[str(t)]['share']:.3f})  {row[str(t)]['ns_low'] / 1e3:6.1f}-"
                f"{row[str(t)]['ns_high'] / 1e3:6.1f} us  rows x{row[str(t)]['rows_ratio'] or float('nan'):.3f}"
                for t in TG))
        out["subsets"][sname] = res
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", name + ".json"), "w") as f:
        json.dump(out, f, indent=1)
    log("wrote", name)


if __name__ == "__main__":
    main()
