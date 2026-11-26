# The one-price stop's planning cost in the library (item 4, risk 2): with the cycle counters on
# (`Index.explain_profile`), per test query at each calibrated (gamma, kappa) of out/calib_<index>.json: the tau-hat
# solve's cycles (`tau_cyc`) and the whole plan's (P_PLAN centre scores + P_ORDER: sigmas, tau-hat, screen, sort) over
# the query's cycles (P_QUERY). Reported as the ratio of sums and the median per-query share. Today's reader alongside at
# the psi of the same recall from the harness counts (its P_PLAN + P_SPREAD + P_ORDER share). Run like lw.py's timing
# (TIME.lock, BUILD.lock exclusive, core 3, one thread): see run_lib.sh.
#   python3 tau_share.py <name> <index> [nq]  ->  out/tau_share_<index>.json
import json, os, sys
import numpy as np
from common4 import PREP, IDX, HERE, log

import pyliminal

P_PLAN, P_SPREAD, P_QUERY, P_ORDER = 11, 12, 15, 25
name, iname = sys.argv[1], sys.argv[2]
nq = int(sys.argv[3]) if len(sys.argv) > 3 else 300
ix = pyliminal.Index(f"{IDX}/{iname}", rebuild=False)
cal = json.load(open(f"{HERE}/out/calib_{iname}.json"))
out = {}
for kind, v in cal["kinds"].items():
    Q = np.load(f"{PREP}/{name}/q_{kind}.npy")[:nq].astype(np.float32)
    Qp = np.zeros((len(Q), ix.dim), np.float32); Qp[:, :Q.shape[1]] = Q
    rows = []
    for t in v["test"]:
        pyliminal.set_opts(2)
        ix.set_one_price(kappa=t["kappa"], m=t.get("m", 16), f=t.get("f", 1.15))
        for q in Qp[:20]:
            ix.knn_approx(q, 10, t["gamma"])                      # warm
        tau, plan, tot, sig, share = 0.0, 0.0, 0.0, 0.0, []
        for q in Qp:
            d = ix.explain_profile(q, 10, t["gamma"])
            c = d["cyc"]
            tau += d["tau_cyc"]; plan += c[P_PLAN] + c[P_ORDER]; tot += c[P_QUERY]; sig += d["spreads"]
            share.append(d["tau_cyc"] / max(c[P_QUERY], 1))
        pyliminal.set_opts(0)
        ix.set_one_price(kappa=16.0, m=16, f=1.15)
        r = dict(target=t["target"], gamma=t["gamma"], kappa=t["kappa"], tau_share=tau / tot, tau_share_median=float(np.median(share)),
                 plan_share=plan / tot, sigmas=sig / len(Qp), query_us=tot / len(Qp) / d["hz"] * 1e6)
        rows.append(r)
        log(kind, {a: round(b, 4) if isinstance(b, float) else b for a, b in r.items()})
    out[kind] = rows
json.dump(out, open(f"{HERE}/out/tau_share_{iname}.json", "w"), indent=1)
log("written")
