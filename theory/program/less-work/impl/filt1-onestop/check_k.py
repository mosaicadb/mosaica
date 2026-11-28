# Side check through the library's own reader (no visible set): the stop at its stored unfiltered calibration (k = 10)
# asked for k = 1 and k = 100, as main runs it for any k; delivered mean recall@k on the test queries (exact truth to
# depth 100 from truth.py) and mean rows touched, against k = 10.
#   python3 check_k.py <name>  ->  out/check_k_<name>.json
import json, sys
import numpy as np
from common_f import WORK, IDX, INDEX, HERE, TARGETS, log, query_sets, pad, kinds

import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(0)
res = {}
for kind in kinds(name):
    ix.use_one_price(kind)
    Q = pad(query_sets(name)[kind]["test"][0], ix.dim)
    T = np.load(f"{WORK}/{name}/truth_{kind}.npz")["test_truth_none"]
    for r in TARGETS:
        g = ix.one_price_dial(r)[0]
        for k in (1, 10, 100):
            rec, rows, fb = 0.0, 0.0, 0
            for q, t in zip(Q, T):
                e = ix.explain_approx(q, k, g)
                rec += len(np.intersect1d(e["ids"], t[:k])) / k
                rows += e["touched"]; fb += bool(e["fallback"])
            res[f"{kind} {r} {k}"] = dict(gamma=g, recall=rec / len(Q), touched=rows / len(Q), fallbacks=fb)
            log(kind, r, "k", k, res[f"{kind} {r} {k}"])
json.dump(res, open(f"{HERE}/out/check_k_{name}.json", "w"), indent=1)
