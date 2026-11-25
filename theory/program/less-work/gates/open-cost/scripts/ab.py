# Part 2: the switchable arms (Index.set_opt) timed against each other on one opened index, interleaved.
#
#   python3 ab.py IDX DATA KIND OUT.json --arms 0,1,2,4,15 --psis 4,4.5,5 [--passes 5] [--nq 1000]
#
# Per pass, every arm in a rotated order; per arm, every query once at every psi, each call timed with
# perf_counter_ns. The ids of every arm are compared with arm 0's (the first arm) on every query and psi (answers
# unchanged), recall@10 is computed, and once per arm the phase cycles of profile_approx2 are summed over the
# queries (the opening's lines per opened cluster). Times are THIS MACHINE's; quote ratios within a pass.
import argparse, json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
K = 10


def load(data, kind, dim):
    Q = np.load(os.path.join(PREP, data, f"q_{kind}.npy")).astype(np.float32)
    Qp = np.zeros((len(Q), dim), np.float32)
    Qp[:, :Q.shape[1]] = Q
    T = np.load(os.path.join(PREP, data, f"truth_q_{kind}.npz"))["ids"][:, :K]
    return Qp, T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idx"); ap.add_argument("data"); ap.add_argument("kind"); ap.add_argument("out")
    ap.add_argument("--arms", default="0,1")
    ap.add_argument("--psis", default="4,4.5,5")
    ap.add_argument("--passes", type=int, default=5)
    ap.add_argument("--nq", type=int, default=1000)
    ap.add_argument("--prof-nq", type=int, default=300)
    a = ap.parse_args()
    import pyliminal
    ix = pyliminal.Index(a.idx, core=None)
    Q, T = load(a.data, a.kind, ix.dim)
    Q, T = Q[:a.nq], T[:a.nq]
    arms = [int(x) for x in a.arms.split(",")]
    psis = [float(x) for x in a.psis.split(",")]
    res = dict(index=a.idx, kind=a.kind, arms=arms, psis=psis, mc=dict(ix.measured_costs), passes=[], same={}, recall={}, prof={})
    # answers and recall, once per arm
    ids = {}
    for arm in arms:
        pyliminal.Index.set_opt(arm)
        for psi in psis:
            R = np.stack([ix.knn_approx(q, K, psi) for q in Q])
            ids[(arm, psi)] = R
            res["recall"][f"{arm}/{psi:g}"] = float(np.mean([len(np.intersect1d(R[i], T[i])) / K for i in range(len(Q))]))
            res["same"][f"{arm}/{psi:g}"] = int((R == ids[(arms[0], psi)]).all(axis=1).sum())
            acc = None
            for q in Q[:a.prof_nq]:
                cyc, cyx, lcyc, enter, blocks, din, dout, misc, hz = ix.profile_approx2(q, K, psi)
                v = np.concatenate([cyc, cyx, lcyc, enter, misc]).astype(float)
                acc = v if acc is None else acc + v
            res["prof"][f"{arm}/{psi:g}"] = dict(v=(acc / min(a.prof_nq, len(Q))).tolist(), hz=hz, nl=len(lcyc) - 1)
        print(time.strftime("%H:%M:%S"), "arm", arm, {p: (res["recall"][f"{arm}/{p:g}"], res["same"][f"{arm}/{p:g}"]) for p in psis}, flush=True)
    for q in Q[:100]:
        ix.knn_approx(q, K, 4.5)
    for p in range(a.passes):
        order = arms[p % len(arms):] + arms[:p % len(arms)]
        rec = {}
        for arm in order:
            pyliminal.Index.set_opt(arm)
            for psi in psis:
                ts = np.empty(len(Q))
                for i, q in enumerate(Q):
                    s = time.perf_counter_ns()
                    ix.knn_approx(q, K, psi)
                    ts[i] = time.perf_counter_ns() - s
                rec[f"{arm}/{psi:g}"] = dict(mean=float(ts.mean() / 1e3), median=float(np.median(ts) / 1e3), p10=float(np.quantile(ts, 0.1) / 1e3))
        res["passes"].append(rec)
        print(time.strftime("%H:%M:%S"), "pass", p, {k: round(v["mean"], 1) for k, v in rec.items()}, flush=True)
        json.dump(res, open(a.out, "w"), indent=0)
    pyliminal.Index.set_opt(0)
    json.dump(res, open(a.out, "w"), indent=0)


if __name__ == "__main__":
    main()
