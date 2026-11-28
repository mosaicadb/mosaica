# What a calibration's truth costs when the caller gives none (`truth=None`: the library finds each example query's
# true nearest by its exact query): the exact query at k = 10 (a calibration of one k) and at k = 1,000 (across k),
# single-threaded, on the first 100 training queries of each query set; times 10 for the 1,000 example queries.
#   python3 truthcost.py <name>  ->  W2/<name>/truthcost.json
import json, sys, time
from common2 import W2, IDX, INDEX, log, query_sets, pad, kinds
import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
ix.set_visible(None)
res = {}
for kind in kinds(name):
    Q = pad(query_sets(name)[kind]["train"][0][:100], ix.dim)
    for k in (10, 1000):
        ix.knn(Q[0], k)
        t0 = time.time()
        for q in Q:
            ix.knn(q, k)
        s = (time.time() - t0) * 10
        res[f"{kind}|{k}"] = s
        log(kind, k, f"{s:.1f}s for 1,000 queries")
json.dump(res, open(f"{W2}/{name}/truthcost.json", "w"), indent=1)
