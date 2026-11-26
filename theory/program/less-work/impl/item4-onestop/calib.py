# The library build of the one-price stop (item 4): its dial calibrated on training queries by the library's own API
# (`Index.calibrate_one_price`, the reader's rule), then carried to the test queries: delivered mean recall@10 against
# the target, and what the reader read (explain_approx), with the switch ONE_PRICE_STOP on.
# Training queries as in the replay: glove qtrain_item[:1000]; LAION text qtrain_text[:1000]; yahoo and LAION image the
# 1,000 corpus rows of train_sample.py (each excluded from its own answers). Also the corpus-row default
# (`calibrate_one_price_corpus`) carried to every kind, to show risk 3 (text).
#   python3 calib.py <name> <index>  ->  out/calib_<index>.json
import json, os, sys, time
import numpy as np
from common4 import PREP, IDX, HERE, log, query_sets

import pyliminal

name, iname = sys.argv[1], sys.argv[2]
ix = pyliminal.Index(f"{IDX}/{iname}", rebuild=False)
dim = ix.dim
ONE = 2
pyliminal.set_opts(ONE)
TARGETS = [0.9, 0.95, 0.99]


def pad(Q):
    o = np.zeros((len(Q), dim), np.float32)
    o[:, :Q.shape[1]] = Q
    return o


def deliver(Q, T, cal):
    """Each target's (gamma, kappa) on the queries Q: mean recall@10 and mean counts."""
    out = []
    for (r, g, kap, rows), (m, f, sig, us) in zip(cal["targets"], cal["rules"]):
        ix.set_one_price(kappa=kap, m=m, f=f)
        rec, acc = 0.0, {}
        for q, t in zip(Q, T):
            ids = ix.knn_approx(q, 10, g)
            rec += len(np.intersect1d(ids, t[:10])) / 10
            d = ix.explain_approx(q, 10, g)
            for k in ("visited", "spreads", "touched", "cut", "tau_steps"):
                acc[k] = acc.get(k, 0.0) + float(d[k])
            acc["tau_share"] = acc.get("tau_share", 0.0) + float(d["tau_cyc"]) / max(float(d["query_cyc"]), 1.0)
        n = len(Q)
        out.append(dict(target=r, gamma=g, kappa=kap, m=m, f=f, train_rows=rows, train_sigmas=sig, train_cost_us=us, delivered=rec / n, **{k: v / n for k, v in acc.items()}))
        log(f"  target {r}: gamma {g:.3f} kappa {kap:g} m {m} f {f:g} -> recall {rec / n:.4f}, visited {acc['visited'] / n:.1f}, "
            f"sigmas {acc['spreads'] / n:.1f}, rows {acc['touched'] / n:.0f}")
    ix.set_one_price(**OP0)
    return out


OP0 = dict(ix.one_price)
res = dict(index=iname, one_price=OP0, kinds={})
qs = query_sets(name)
t0 = time.time()
corpus = ix.calibrate_one_price_corpus(n=1000, seed=0, recalls=TARGETS, save=False)
log("corpus-row calibration", corpus["targets"], f"{time.time() - t0:.0f}s")
for kind, d in qs.items():
    Qt, Tt, selfid = d["train"]
    Qe, Te, _ = d["test"]
    t0 = time.time()
    cal = ix.calibrate_one_price(pad(Qt), recalls=TARGETS, truth=Tt.astype(np.int64), source=d["train_src"], save=False,
                                 exclude=None if selfid is None else selfid.astype(np.int64))
    log(kind, "calibration on", d["train_src"], cal["targets"], cal["rules"], f"{time.time() - t0:.0f}s")
    res["kinds"][kind] = dict(train_src=d["train_src"], cal=cal["targets"], rules=cal["rules"], test=deliver(pad(Qe), Te, cal),
                              corpus_cal=corpus["targets"], test_corpus_cal=deliver(pad(Qe), Te, corpus))
pyliminal.set_opts(0)
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(res, open(f"{HERE}/out/calib_{iname}.json", "w"), indent=1)
log("written")
