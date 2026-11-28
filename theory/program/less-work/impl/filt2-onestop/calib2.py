# The library's unfiltered one-price calibration of a filt2 index at k = 10 (as filt1's calib_f.py: 1,000 example
# queries of the served kind), stored under the kind's name, against filt1's: the same rule (kappa, m, f) and gammas
# show the replay's rule (taken from filt1's calib.json) is this index's.
#   python3 calib2.py <name>  ->  W2/<name>/calib.json
import json, os, sys, time
import numpy as np
from common2 import W1, W2, IDX, INDEX, TARGETS, log, query_sets, pad
import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(0)
res = {"index": INDEX[name], "kinds": {}}
old = json.load(open(f"{W1}/{name}/calib.json"))["kinds"]
for kind, d in query_sets(name).items():
    Qt, Tt, selfid = d["train"]
    t0 = time.time()
    cal = ix.calibrate_one_price(pad(Qt, ix.dim), recalls=TARGETS, truth=Tt.astype(np.int64), source=d["train_src"],
                                 exclude=None if selfid is None else selfid.astype(np.int64), name=kind)
    cal = {k: v for k, v in cal.items()}
    log(kind, "calibration", cal["targets"], cal["rules"], f"{time.time() - t0:.0f}s")
    log(kind, "filt1's", old[kind]["cal"]["targets"], old[kind]["cal"]["rules"])
    res["kinds"][kind] = dict(cal=cal, seconds=time.time() - t0)
os.makedirs(f"{W2}/{name}", exist_ok=True)
json.dump(res, open(f"{W2}/{name}/calib.json", "w"), indent=1, default=str)
