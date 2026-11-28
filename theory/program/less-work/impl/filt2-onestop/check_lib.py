# What the library's own reader delivers on the test queries with the calibration across k active ("<kind>-curve"),
# at each target's dial (its gamma at k = 10, as `one_price_dial` gives it), at k = 1 .. 1,000 unfiltered (stored and
# held-out k) and at k = 10 under each fixed visible set: mean recall@k (truth2 / filt1 truth), rows touched, the
# gamma the stop read with, and the fallbacks; and today's stop at the k = 10 calibration's psi (what a user has today).
#   python3 check_lib.py <name>  ->  out/check_lib_<name>.json
import json, sys
import numpy as np
from common2 import W1, W2, IDX, INDEX, HERE, TARGETS, FIXED, log, query_sets, pad, kinds
import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
KS = [1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000, 1200]
res = {}
for kind in kinds(name):
    # unfiltered at the calibration's own k: the calibration across k answers exactly as the one of k = 10 alone
    Q = pad(query_sets(name)[kind]["test"][0], ix.dim)
    ix.set_visible(None)
    pyliminal.set_opts(0)
    same = {}
    for r in TARGETS:
        ix.use_one_price(kind)
        g1 = ix.one_price_dial(r)[0]
        a = [ix.knn_approx(q, 10, g1) for q in Q]
        ix.use_one_price(f"{kind}-curve")
        g2 = ix.one_price_dial(r)[0]
        b = [ix.knn_approx(q, 10, g2) for q in Q]
        same[str(r)] = dict(gamma_one=g1, gamma_curve=g2, identical=int(sum((x == y).all() for x, y in zip(a, b))), of=len(Q))
        log(kind, r, "k 10 unfiltered, one-k against curve calibration:", same[str(r)])
    res[f"{kind}|same_at_own_k"] = same
    cal = ix.use_one_price(f"{kind}-curve")
    psi_today = cal["psi_today"]
    Q = pad(query_sets(name)[kind]["test"][0], ix.dim)
    T2 = np.load(f"{W2}/{name}/truth2_{kind}.npz")
    Tr = np.load(f"{W1}/{name}/truth_{kind}.npz")
    runs = [("none", k) for k in KS] + [(f, 10) for f in FIXED] + [(f, k) for f in ("random-25",) for k in (1, 100)]
    for f, k in runs:
        ix.set_visible(None if f == "none" else np.load(f"{W1}/{name}/vis_{f}.npy").astype(np.int64))
        T = T2["test_deep"] if f == "none" else Tr[f"test_truth_{f}"]
        if k > T.shape[1]:
            continue
        for i, r in enumerate(TARGETS):
            g = ix.one_price_dial(r)[0]
            for arm, mask, psi in (("stop", 0, g), ("today", 2, psi_today[i])):
                pyliminal.set_opts(mask)
                rec = touched = 0.0
                fb, gam = {}, []
                for q, t in zip(Q, T):
                    e = ix.explain_approx(q, k, psi)
                    tk = t[:k][t[:k] >= 0]
                    rec += len(np.intersect1d(e["ids"], tk)) / k
                    touched += e["touched"]
                    fb[e["fallback"]] = fb.get(e["fallback"], 0) + 1
                    gam.append(e["gamma"])
                n = len(Q)
                res[f"{kind}|{f}|{k}|{r}|{arm}"] = dict(recall=rec / n, touched=touched / n, fallbacks=fb, gamma=float(np.median(gam)), psi=psi)
            a, b = res[f"{kind}|{f}|{k}|{r}|stop"], res[f"{kind}|{f}|{k}|{r}|today"]
            log(f"{kind} {f} k {k} {r}: stop {a['recall']:.3f} touched {a['touched']:.0f} gamma {a['gamma']:.2f} {a['fallbacks']} | "
                f"today@psi {b['psi']:.2f} {b['recall']:.3f} touched {b['touched']:.0f}")
    pyliminal.set_opts(0)
ix.set_visible(None)
json.dump(res, open(f"{HERE}/out/check_lib_{name}.json", "w"), indent=1)
log("written")
