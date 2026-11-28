# The cheaper calibrations across k (calprof.py, saved as "cost-<kind>-<tag>") on the test queries, unfiltered at the
# held-out k (2, 5, 20, 50, 200, 500) and at the ends (1, 1,000): mean recall@k (truth2) and rows touched of the
# library's reader at each target's dial, against the current calibration across k ("base"), and today's stop at the
# base curve's width at that k (today's psi read off its curve: the reference the bar's rows are held to).
#   [KS=10,...] python3 costchk.py <name> <kind> <tag>...  ->  W2/<name>/costchk_<kind>.json (merged with earlier runs)
import json, os, sys
import numpy as np
from common2 import W2, IDX, INDEX, TARGETS, log, query_sets, pad
import pyliminal

name, kind, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
KS = [int(x) for x in os.environ["KS"].split(",")] if "KS" in os.environ else [1, 2, 5, 20, 50, 200, 500, 1000]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
ix.set_visible(None)
Q = pad(query_sets(name)[kind]["test"][0], ix.dim)
T = np.load(f"{W2}/{name}/truth2_{kind}.npz")["test_deep"]
out = f"{W2}/{name}/costchk_{kind}.json"
res = json.load(open(out)) if os.path.exists(out) else {}


def run(k, psi, mask):
    pyliminal.set_opts(mask)
    rec = touched = 0.0
    fb = {}
    for q, t in zip(Q, T):
        e = ix.explain_approx(q, k, psi)
        rec += len(np.intersect1d(e["ids"], t[:k])) / k
        touched += e["touched"]
        fb[e["fallback"]] = fb.get(e["fallback"], 0) + 1
    pyliminal.set_opts(0)
    return dict(recall=rec / len(Q), touched=touched / len(Q), fallbacks=fb)


for tag in tags:
    ix.use_one_price(f"cost-{kind}-{tag}")
    for k in KS:
        for r in TARGETS:
            g = ix.one_price_dial(r)[0]
            a = run(k, g, 0)
            a["gamma_width"] = ix.one_price_at(g, k)
            res[f"{tag}|{k}|{r}"] = a
            if tag == "base":
                w = ix.one_price_at(g, k)[1]
                res[f"today|{k}|{r}"] = b = run(k, w, 2)
                b["psi"] = w
            log(kind, tag, k, r, f"recall {a['recall']:.4f} touched {a['touched']:.0f}", a["fallbacks"])
    json.dump(res, open(out, "w"), indent=1)
log("written")
