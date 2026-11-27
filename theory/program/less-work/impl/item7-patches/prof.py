# Item 7: each patch's own cost in cycles (PROF on, `Index.profile_approx`), the patch's timing arm (the reader before
# it) against the library on the same queries, interleaved: per pass every arm in a rotated order, each arm every query
# at every psi. Under the timing protocol (TIME.lock, BUILD.lock exclusive, core 3, one thread; re-executes itself).
#   python3 prof.py OUT INDEX DATA KIND --psis 3.8,4.5,6.2 [--cal NAME] [--thr 10,100] [--nq 1000] [--passes 5]
#        [--arms base=0,cut=CUT_AGAIN,rcp=RCP_OFF,buf=CAND_ALLOC,all=CUT_AGAIN+RCP_OFF+CAND_ALLOC]
# With --thr the approximate threshold query at t = the query's true rank-r score (r in --thr) at each psi; else
# approximate k-NN (k 10). --cal activates that stored calibration (the one-price stop; psi is then its gamma).
#   -> /home/user/liminal-data/work/item7/prof/OUT.json and OUT.md
import argparse, json, os, sys, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
IDX = "/home/user/liminal-data/idx"
OUTD = "/home/user/liminal-data/work/item7/prof"
BITS = dict(ONE_PRICE_OFF=1 << 1, CHEAP_OPEN=1 << 2, RCP_OFF=1 << 10, CUT_AGAIN=1 << 11, CAND_ALLOC=1 << 12)
# Stats::cyc indices (v2::q): P_CUT 1, P_TABLES 5, P_FULL 9, P_QUERY 15, C_TABLES 20, C_UNITS 21, C_INDEX 28, P_CHOICE 30
COLS = dict(cut=1, tables=5, full=9, query=15, n_tables=20, n_units=21, n_index=28, choice=30)
ONE = dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", RAYON_NUM_THREADS="1")

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("index")
ap.add_argument("data")
ap.add_argument("kind")
ap.add_argument("--psis", required=True)
ap.add_argument("--cal", default=None)
ap.add_argument("--thr", default="")
ap.add_argument("--nq", type=int, default=1000)
ap.add_argument("--passes", type=int, default=5)
ap.add_argument("--arms", default="base=0,cut=CUT_AGAIN,rcp=RCP_OFF,buf=CAND_ALLOC,all=CUT_AGAIN+RCP_OFF+CAND_ALLOC")
a = ap.parse_args()

if os.environ.get("ITEM7_PINNED") != "1":
    env = dict(os.environ, ITEM7_PINNED="1", **ONE)
    os.execvpe("flock", ["flock", "/home/user/liminal-data/TIME.lock", "flock", "-x", "/home/user/liminal-data/BUILD.lock",
                         "taskset", "-c", "3", sys.executable] + sys.argv, env)

import pyliminal  # noqa: E402


def mask_of(s):
    return 0 if s == "0" else sum(BITS[b] for b in s.split("+"))


arms = [(x.split("=")[0], mask_of(x.split("=")[1])) for x in a.arms.split(",")]
psis = [float(x) for x in a.psis.split(",")]
thr = [int(x) for x in a.thr.split(",")] if a.thr else []
ix = pyliminal.Index(f"{IDX}/{a.index}", core=None, rebuild=False)
if a.cal:
    ix.use_one_price(a.cal)
q = np.load(f"{PREP}/{a.data}/q_{a.kind}.npy").astype(np.float32)[:a.nq]
Q = np.zeros((len(q), ix.dim), np.float32)
Q[:, :q.shape[1]] = q
sc = np.load(f"{PREP}/{a.data}/truth_q_{a.kind}.npz")["scores"][:a.nq]
slots = [(p, None) for p in psis] if not thr else [(p, r) for r in thr for p in psis]
nq = len(Q)


def run(mask, psi, r):
    pyliminal.set_opts(mask)
    out = np.zeros((nq, len(COLS)), np.int64)
    for i in range(nq):
        if r is None:
            cyc, _ = ix.profile_approx(Q[i], 10, psi)
        else:
            cyc, _ = ix.profile_approx(Q[i], 10, psi, float(sc[i, r - 1]))
        out[i] = [cyc[c] for c in COLS.values()]
    return out


# warm-up: every arm once over 200 queries at the first slot
for _, m in arms:
    pyliminal.set_opts(m)
    for i in range(min(200, nq)):
        ix.profile_approx(Q[i], 10, slots[0][0], None if slots[0][1] is None else float(sc[i, slots[0][1] - 1]))
t0 = time.time()
res = {}  # (arm, slot) -> [passes] of per-column sums
for p in range(a.passes):
    order = arms[p % len(arms):] + arms[:p % len(arms)]
    for s in slots:
        for lb, m in order:
            res.setdefault((lb, s), []).append(run(m, *s).sum(0).tolist())
    print(f"pass {p + 1} done, {time.time() - t0:.0f}s", flush=True)
pyliminal.set_opts(0)

os.makedirs(OUTD, exist_ok=True)
rec = dict(out=a.out, argv=sys.argv, index=a.index, data=a.data, kind=a.kind, cal=a.cal, nq=nq, passes=a.passes,
           fingerprint=pyliminal.lib_fingerprint(), arms=arms, slots=slots, cols=list(COLS),
           sums={f"{lb}|{s[0]}|{s[1]}": v for (lb, s), v in res.items()})
json.dump(rec, open(f"{OUTD}/{a.out}.json", "w"), indent=1)

# the summary: per slot and patch arm, the phase's cycles a query (mean over passes) of the library and the arm, the
# arm's extra cycles a query (median over passes, range) and that as a share of the library's whole query
ci = {c: i for i, c in enumerate(COLS)}
lines = [f"# {a.out}: {a.index} {a.kind} {'thr ' + a.thr if thr else 'knn10'} {'cal ' + a.cal if a.cal else 'today'}, "
         f"{nq} queries, {a.passes} passes, fingerprint {rec['fingerprint']}", "",
         "| slot | arm | query cyc (base) | P_CUT base / arm | P_TABLES base / arm | P_CHOICE base / arm | arm - base on P_CUT, % of query [range] | on P_TABLES | on P_QUERY (whole) | tables, units a query |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for s in slots:
    b = np.array(res[("base", s)], float) / nq
    for lb, _ in arms[1:]:
        x = np.array(res[(lb, s)], float) / nq
        q0 = b[:, ci["query"]]

        def d(col):
            v = (x[:, ci[col]] - b[:, ci[col]]) / q0 * 100
            return f"{np.median(v):+.2f}% [{v.min():+.2f}, {v.max():+.2f}]"
        lines.append(f"| {s[0]:g}{'' if s[1] is None else ' r' + str(s[1])} | {lb} | {q0.mean():.0f} | "
                     f"{b[:, ci['cut']].mean():.0f} / {x[:, ci['cut']].mean():.0f} | {b[:, ci['tables']].mean():.0f} / {x[:, ci['tables']].mean():.0f} | "
                     f"{b[:, ci['choice']].mean():.0f} / {x[:, ci['choice']].mean():.0f} | {d('cut')} | {d('tables')} | {d('query')} | "
                     f"{b[:, ci['n_tables']].mean():.1f}, {b[:, ci['n_units']].mean():.0f} |")
same = all(np.array_equal(np.array(res[(lb, s)])[:, [ci["n_tables"], ci["n_units"], ci["n_index"]]],
                          np.array(res[("base", s)])[:, [ci["n_tables"], ci["n_units"], ci["n_index"]]]) for lb, _ in arms for s in slots)
lines += ["", f"Same work in every arm (tables built, their units, index-path reads, every pass): {'yes' if same else 'NO'}"]
txt = "\n".join(lines)
open(f"{OUTD}/{a.out}.md", "w").write(txt + "\n")
print(txt)
