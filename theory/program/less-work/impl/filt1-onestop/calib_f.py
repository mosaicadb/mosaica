# The unfiltered one-price calibration of a filt1 index (the library's `Index.calibrate_one_price`, as item 4's
# calib.py: 1,000 example queries of the served kind, unfiltered), stored in the index directory under the kind's
# name, and what it delivers on the unfiltered test queries through the library's reader (recall@10, mean counts).
#   python3 calib_f.py <name>  ->  WORK/<name>/calib.json
import json, sys, time
import numpy as np
from common_f import WORK, IDX, INDEX, TARGETS, log, query_sets, pad

import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(0)
dim = ix.dim
res = {"index": INDEX[name], "min_queries": pyliminal.Index.min_queries(), "kinds": {}}
for kind, d in query_sets(name).items():
    Qt, Tt, selfid = d["train"]
    t0 = time.time()
    cal = ix.calibrate_one_price(pad(Qt, dim), recalls=TARGETS, truth=Tt.astype(np.int64), source=d["train_src"],
                                 exclude=None if selfid is None else selfid.astype(np.int64), name=kind)
    cal = {k: v for k, v in cal.items()}
    log(kind, "calibration", cal["targets"], cal["rules"], "psi today", cal["psi_today"], f"{time.time() - t0:.0f}s")
    Qe, Te = pad(d["test"][0], dim), d["test"][1]
    test = []
    for (r, g, kap, rows) in cal["targets"]:
        rec, n = 0.0, len(Qe)
        acc = {}
        for q, t in zip(Qe, Te):
            e = ix.explain_approx(q, 10, g)
            rec += len(np.intersect1d(e["ids"], t[:10])) / 10
            for key in ("visited", "spreads", "touched"):
                acc[key] = acc.get(key, 0) + e[key]
            acc["fallback"] = acc.get("fallback", 0) + bool(e["fallback"])
        test.append(dict(target=r, gamma=g, delivered=rec / n, **{k: v / n for k, v in acc.items()}))
        log(kind, "target", r, "gamma", g, "delivered", rec / n, {k: round(v / n, 1) for k, v in acc.items()})
    res["kinds"][kind] = dict(train_src=d["train_src"], cal=cal, test=test)
json.dump(res, open(f"{WORK}/{name}/calib.json", "w"), indent=1, default=str)
log("written")
