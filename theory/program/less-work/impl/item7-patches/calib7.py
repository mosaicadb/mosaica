# Item 7: one stored one-price calibration a query kind on this item's index (as item 4's calib.py: 1,000 example
# queries of the kind, or 1,000 corpus rows with themselves excluded where prep has no training queries), named by the
# kind, so that the harness can select it with `%cal=KIND`. No runtime switch is set (mask 0).
#   python3 calib7.py <data> <index>  ->  out/calib_<index>.json
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "item4-onestop"))
from common4 import IDX, log, query_sets  # noqa: E402

import pyliminal  # noqa: E402

name, iname = sys.argv[1], sys.argv[2]
ix = pyliminal.Index(f"{IDX}/{iname}", rebuild=False)
pyliminal.set_opts(0)
res = dict(index=iname, fingerprint=pyliminal.lib_fingerprint(), min_queries=pyliminal.Index.min_queries(), kinds={})
for kind, d in query_sets(name).items():
    Qt, Tt, selfid = d["train"]
    Q = np.zeros((len(Qt), ix.dim), np.float32)
    Q[:, :Qt.shape[1]] = Qt
    ex = None if selfid is None else selfid.astype(np.int64)
    t0 = time.time()
    cal = ix.calibrate_one_price(Q, recalls=[0.9, 0.95, 0.99], truth=Tt.astype(np.int64), source=d["train_src"], exclude=ex, name=kind)
    log(kind, "calibration on", d["train_src"], cal["targets"], cal["rules"], "usable", cal["usable"], f"{time.time() - t0:.0f}s")
    res["kinds"][kind] = dict(train_src=d["train_src"], n=len(Q), cal=cal)
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/calib_{iname}.json", "w"), indent=1, default=str)
log("written")
