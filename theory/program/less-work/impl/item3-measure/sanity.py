# Item 3 sanity counts (no timing): approximate k-NN with the runtime switch MEASURE_PRICED off and on, on one opened
# index, over a psi grid. Per arm and psi: mean recall@10 against exact truth, and per query the clusters visited, read
# directly, on the index path (opened), groups set up, clusters batched, rows touched, stored vectors read; also the
# measured constants of both sets (the index directory's compute-constants.txt).
#
#   python3 -I sanity.py IDX DATA KIND OUT.json [--psis 3,3.5,4,4.5,5,6] [--nq 1000]
#
# Run under taskset on cores 0-2 (counts only: nothing here is a time to cite).
import argparse, json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
K = 10
MEASURE_PRICED = 1 << 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idx"); ap.add_argument("data"); ap.add_argument("kind"); ap.add_argument("out")
    ap.add_argument("--psis", default="3,3.5,4,4.5,5,6")
    ap.add_argument("--nq", type=int, default=1000)
    a = ap.parse_args()
    import pyliminal
    pyliminal.set_opts(0)
    t0 = time.time()
    ix = pyliminal.Index(a.idx)
    open_s = time.time() - t0
    Q = np.load(os.path.join(PREP, a.data, f"q_{a.kind}.npy")).astype(np.float32)[:a.nq]
    Qp = np.zeros((len(Q), ix.dim), np.float32)
    Qp[:, :Q.shape[1]] = Q
    T = np.load(os.path.join(PREP, a.data, f"truth_q_{a.kind}.npz"))["ids"][:len(Q), :K]
    res = dict(index=a.idx, data=a.data, kind=a.kind, K=ix.clusters, open_s=open_s,
               measured_costs=dict(ix.measured_costs.items()), rows=[])
    keys = ["visited", "direct", "index", "groups", "batched", "spreads", "touched", "full_reads", "clusters_open", "past_det"]
    for psi in [float(x) for x in a.psis.split(",")]:
        for arm, mask in (("off", 0), ("on", MEASURE_PRICED)):
            pyliminal.set_opts(mask)
            rec = 0.0
            acc = {k: 0.0 for k in keys}
            for i, q in enumerate(Qp):
                r = ix.knn_approx(q, K, psi)
                rec += len(np.intersect1d(r, T[i])) / K
                d = ix.explain_approx(q, K, psi)
                for k in keys:
                    acc[k] += d[k]
            row = dict(psi=psi, arm=arm, recall=rec / len(Q), **{k: v / len(Q) for k, v in acc.items()})
            res["rows"].append(row)
            print(f"psi {psi:g} {arm:3s} recall {row['recall']:.4f} visited {row['visited']:.1f} direct {row['direct']:.1f} "
                  f"index {row['index']:.1f} groups {row['groups']:.1f} batched {row['batched']:.1f} "
                  f"touched {row['touched']:.0f} vectors {row['full_reads']:.0f}", flush=True)
    pyliminal.set_opts(0)
    # exact k-NN unaffected by the switch: identical ids on the first 200 queries
    same = True
    for q in Qp[:200]:
        pyliminal.set_opts(0)
        x = ix.knn_approx(q, K, float("inf"))
        pyliminal.set_opts(MEASURE_PRICED)
        y = ix.knn_approx(q, K, float("inf"))
        same &= bool(np.array_equal(x, y))
    pyliminal.set_opts(0)
    res["exact_identical_200"] = same
    print("exact k-NN identical with the switch on and off (200 queries):", same)
    json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
