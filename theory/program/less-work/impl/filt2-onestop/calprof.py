# Where a one-price calibration's time goes: the library's calibration across k (`calibrate_one_price(..., ks=curve_ks())`,
# its first part being the calibration of k = 10 alone) on one query set, 1,000 example queries with their true 1,000
# nearest (truth2.py), with the per-phase timing the calibration records (`Calibration::timing`). Not saved to the index.
# `opts`: the calibration's options string (`calibrate_one_price(..., opts=...)`: warm, bisect=N, sub=K:N, carry, line,
# threads=N); "" the library's default.
#   python3 calprof.py <name> <kind> [opts] [one]  ->  W2/<name>/calprof_<kind>[_<opts tag>].json
import json, sys, time
import numpy as np
from common2 import W2, IDX, INDEX, TARGETS, log, query_sets, pad
import pyliminal

name, kind = sys.argv[1], sys.argv[2]
variant = sys.argv[3] if len(sys.argv) > 3 else ""
also_one = len(sys.argv) > 4 and sys.argv[4] == "one"
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
pyliminal.set_opts(0)
d = query_sets(name)[kind]
Qt, _, selfid = d["train"]
T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
ex = None if selfid is None else selfid.astype(np.int64)
tag = variant.replace(",", "_").replace("=", "").replace(":", "-")
res = {}
runs =(("one", None),) if also_one else ()
for nm, ks in runs + (("curve", pyliminal.Index.curve_ks()),):
    # "lib": the library's default after the cost phase (calibrate_one_price's own defaults); "libfull": every k
    # measured with the width fitted (measure_every_k, fit_width); any other string: the `opts` of the bindings built
    # at commit 9494114 (the cost runs), "" their default (every k measured, the width fitted)
    kw = ({} if variant == "lib" else dict(measure_every_k=True, fit_width=True) if variant == "libfull"
          else {"opts": variant} if variant else {})
    t0 = time.time()
    cal = ix.calibrate_one_price(pad(Qt, ix.dim), recalls=TARGETS, truth=T2["train_deep"].astype(np.int64), source=d["train_src"],
                                 exclude=ex, name=f"cost-{kind}-{tag or 'base'}", ks=ks, save=ks is not None, **kw)
    s = time.time() - t0
    cal = {k: v for k, v in cal.items()}
    res[nm] = dict(seconds=s, timing=cal["timing"], curve=cal["curve"], targets=cal["targets"], psi_today=cal["psi_today"],
                   width=[cal.get("width_psi"), cal.get("width_slope"), cal.get("width_offset")], rules=cal.get("rules"))
    log(kind, nm, variant, f"{s:.0f}s")
    for ph, v in cal["timing"]:
        log(f"   {ph}: {v:.1f}")
json.dump(res, open(f"{W2}/{name}/calprof_{kind}{'_' + tag if tag else ''}.json", "w"), indent=1, default=str)
log("written")
