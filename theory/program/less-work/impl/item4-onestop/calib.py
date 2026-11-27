# The one-price stop's calibration by the library's own API on example queries, stored in the index directory (one
# calibration a query kind, named by the kind), then carried to the test queries: delivered mean recall@10 against the
# target, and what the reader read (explain_approx), with no runtime switch (the active calibration turns the stop on).
# Example queries: glove qtrain_item[:1000]; LAION text qtrain_text[:1000]; LAION 4.82M image qtrain_image[:1000]; yahoo
# and LAION 1M image the 1,000 corpus rows of train_sample.py, each excluded from its own answers.
# With LINE=1 also a calibration named <kind>_line1m whose level width is the 26 Nov 1M line (2 gamma - 1.3), not fitted.
#   python3 calib.py <name> <index>  ->  out/calib_<index>.json
import json, os, sys, time
import numpy as np
from common4 import IDX, HERE, log, query_sets

import pyliminal

name, iname = sys.argv[1], sys.argv[2]
ix = pyliminal.Index(f"{IDX}/{iname}", rebuild=False)
dim = ix.dim
pyliminal.set_opts(0)
TARGETS = [0.9, 0.95, 0.99]
OP0 = dict(ix.one_price)


def pad(Q):
    o = np.zeros((len(Q), dim), np.float32)
    o[:, :Q.shape[1]] = Q
    return o


def deliver(Q, T, cal):
    """The active calibration's gamma per target on the queries Q: mean recall@10 and mean counts."""
    out = []
    w = {k: cal.get(k) for k in ("width_slope", "width_offset", "width_psi")}
    psis = list(cal.get("psi_today") or [])
    for i, ((r, g, kap, rows), (m, f, sig, us)) in enumerate(zip(cal["targets"], cal["rules"])):
        rec, acc, fb = 0.0, {}, 0
        for q, t in zip(Q, T):
            ids = ix.knn_approx(q, 10, g)
            rec += len(np.intersect1d(ids, t[:10])) / 10
            d = ix.explain_approx(q, 10, g)
            fb += bool(d.get("fallback"))
            for k in ("visited", "spreads", "touched", "cut", "tau_steps"):
                acc[k] = acc.get(k, 0.0) + float(d[k])
        n = len(Q)
        out.append(dict(target=r, gamma=g, kappa=kap, m=m, f=f, **w, psi_today=psis[i] if i < len(psis) else None, train_rows=rows,
                        train_sigmas=sig, train_cost_us=us, delivered=rec / n, fallbacks=fb, **{k: v / n for k, v in acc.items()}))
        log(f"  target {r}: gamma {g:.3f} kappa {kap:g} m {m} f {f:g} -> recall {rec / n:.4f}, visited {acc['visited'] / n:.1f}, "
            f"sigmas {acc['spreads'] / n:.1f}, rows {acc['touched'] / n:.0f}, fallbacks {fb}")
    return out


res = dict(index=iname, one_price=OP0, min_queries=pyliminal.Index.min_queries(), kinds={})
for kind, d in query_sets(name).items():
    Qt, Tt, selfid = d["train"]
    Qe, Te, _ = d["test"]
    ex = None if selfid is None else selfid.astype(np.int64)
    t0 = time.time()
    cal = ix.calibrate_one_price(pad(Qt), recalls=TARGETS, truth=Tt.astype(np.int64), source=d["train_src"], exclude=ex, name=kind)
    log(kind, "calibration on", d["train_src"], cal["targets"], cal["rules"], "today's psi", cal["psi_today"],
        "width", cal.get("width_slope"), cal.get("width_offset"), cal.get("width_psi"), "usable", cal["usable"], f"{time.time() - t0:.0f}s")
    res["kinds"][kind] = dict(train_src=d["train_src"], cal=cal, test=deliver(pad(Qe), Te, cal))
    if os.environ.get("LINE") == "1":
        ix.set_one_price(width_slope=2.0, width_offset=-1.3)
        t0 = time.time()
        cl = ix.calibrate_one_price(pad(Qt), recalls=TARGETS, truth=Tt.astype(np.int64), source=d["train_src"], exclude=ex,
                                    fit_width=False, name=f"{kind}_line1m")
        ix.set_one_price(**OP0)
        log(kind, "calibration with the 1M width line", cl["targets"], cl["rules"], f"{time.time() - t0:.0f}s")
        res["kinds"][kind].update(cal_line1m=cl, test_line1m=deliver(pad(Qe), Te, cl))
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/calib_{iname}.json", "w"), indent=1)
log("written")
