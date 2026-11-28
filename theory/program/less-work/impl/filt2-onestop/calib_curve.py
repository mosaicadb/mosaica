# The library's calibration across k on a filt2 index (`Index.calibrate_one_price(..., ks=curve_ks())`: the k = 10
# calibration, then k = 1, 3, 30, 100, 300, 1,000 with its rule), from the 1,000 training queries of each kind with
# their true 1,000 nearest (truth2.py), stored as "<kind>-curve"; and the k = 10 calibration alone ("<kind>") for
# comparison. Records each one's time and stored size. Also writes the truth files lw.py reads (--truth): the test
# queries' true ids unfiltered to depth 1,000 and under each fixed visible set, and the visible sets' ids (--vis).
#   python3 calib_curve.py <name>  ->  W2/<name>/calib_curve.json, W2/<name>/lw/*.npy
import json, os, sys, time
import numpy as np
from common2 import W1, W2, IDX, INDEX, TARGETS, FIXED, log, query_sets, pad, kinds
import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(0)
d_ = query_sets(name)
os.makedirs(f"{W2}/{name}/lw", exist_ok=True)
for f in FIXED:
    np.save(f"{W2}/{name}/lw/vis_{f}.npy", np.load(f"{W1}/{name}/vis_{f}.npy").astype(np.int64))
res = {"index": INDEX[name], "kinds": {}, "ks": pyliminal.Index.curve_ks()}
for kind in kinds(name):
    T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
    Tr = np.load(f"{W1}/{name}/truth_{kind}.npz")
    np.save(f"{W2}/{name}/lw/truth_none_{kind}.npy", T2["test_deep"].astype(np.int64))
    for f in FIXED:
        np.save(f"{W2}/{name}/lw/truth_{f}_{kind}.npy", Tr[f"test_truth_{f}"].astype(np.int64))
    Qt, _, selfid = d_[kind]["train"]
    ex = None if selfid is None else selfid.astype(np.int64)
    out = {}
    for nm, ks in ((kind, None), (f"{kind}-curve", pyliminal.Index.curve_ks())):
        t0 = time.time()
        cal = ix.calibrate_one_price(pad(Qt, ix.dim), recalls=TARGETS, truth=T2["train_deep"].astype(np.int64), source=d_[kind]["train_src"],
                                     exclude=ex, name=nm, ks=ks)
        s = time.time() - t0
        cal = {k: v for k, v in cal.items()}
        size = os.path.getsize(f"{IDX}/{INDEX[name]}/oneprice-calibration-{nm}.json")
        log(kind, nm, f"{s:.0f}s", size, "bytes", cal["targets"], cal["rules"], "curve", cal["curve"])
        out[nm] = dict(cal=cal, seconds=s, bytes=size)
    res["kinds"][kind] = out
json.dump(res, open(f"{W2}/{name}/calib_curve.json", "w"), indent=1, default=str)
log("written")
