# Item 7: identity of the approximate threshold query (`threshold_approx`, which `lw.py exact` does not compare) under
# each timing arm against the library: the row sets at t = the query's true rank-r score, r in 10 and 100, at each psi.
# Not timed (run it through `heavy`).
#   python3 ident_thr.py INDEX DATA KIND [--psis 1,2,4.5,8] [--nq 1000]  ->  prints, and appends to out/ident_thr.json
import argparse, json, os
import numpy as np
import pyliminal

HERE = os.path.dirname(os.path.abspath(__file__))
BITS = dict(RCP_OFF=1 << 10, CUT_AGAIN=1 << 11, CAND_ALLOC=1 << 12)
ap = argparse.ArgumentParser()
ap.add_argument("index")
ap.add_argument("data")
ap.add_argument("kind")
ap.add_argument("--psis", default="1,2,4.5,8")
ap.add_argument("--nq", type=int, default=1000)
a = ap.parse_args()
ix = pyliminal.Index(f"/home/user/liminal-data/idx/{a.index}", core=None, rebuild=False)
q = np.load(f"/home/user/liminal-data/prep/{a.data}/q_{a.kind}.npy").astype(np.float32)[:a.nq]
Q = np.zeros((len(q), ix.dim), np.float32)
Q[:, :q.shape[1]] = q
sc = np.load(f"/home/user/liminal-data/prep/{a.data}/truth_q_{a.kind}.npz")["scores"][:a.nq]
arms = dict(cut=BITS["CUT_AGAIN"], rcp=BITS["RCP_OFF"], buf=BITS["CAND_ALLOC"], all=sum(BITS.values()))
out = dict(index=a.index, kind=a.kind, nq=len(Q), fingerprint=pyliminal.lib_fingerprint(), res={})
for r in (10, 100):
    for psi in [float(x) for x in a.psis.split(",")]:
        ans = {}
        for lb, m in [("base", 0)] + list(arms.items()):
            pyliminal.set_opts(m)
            ans[lb] = [np.sort(ix.threshold_approx(Q[i], float(sc[i, r - 1]), psi)) for i in range(len(Q))]
        pyliminal.set_opts(0)
        rows = float(np.mean([len(x) for x in ans["base"]]))
        for lb in arms:
            same = sum(np.array_equal(x, y) for x, y in zip(ans["base"], ans[lb]))
            out["res"][f"r{r}|psi{psi:g}|{lb}"] = dict(same=same, of=len(Q), rows=rows)
            print(f"{a.index} {a.kind} thr rank {r} psi {psi:g}: {lb} {same}/{len(Q)} identical (mean rows {rows:.1f})"
                  + ("" if same == len(Q) else "  <-- DIFFERENT"), flush=True)
os.makedirs(f"{HERE}/out", exist_ok=True)
p = f"{HERE}/out/ident_thr.json"
allr = json.load(open(p)) if os.path.exists(p) else []
allr.append(out)
json.dump(allr, open(p, "w"), indent=1)
