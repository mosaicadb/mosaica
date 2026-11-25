# Part 1 of the open-cost study: the anatomy of an approximate k-NN query, from the instrumented reader's phases.
#
#   python3 anatomy.py IDX DATA KIND OUT.json [--psis 3,3.5,...] [--nq 1000] [--prof-nq 1000]
#
# Run with the study's venv (the instrumented bindings, `profile_approx2`) under `taskset -c 1`, one thread.
# For each psi: recall@10 over the queries (knn_approx, unprofiled, each query timed with perf_counter_ns: mean and
# the minimum over --reps repeats per query), then the summed phase cycles of profile_approx2 over --prof-nq
# queries. Every time is THIS MACHINE's; the analysis (analyse.py) works in units of one first-level row read.
import argparse, json, os, sys, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
K = 10
PH = dict(anchor=0, cut=1, basis=2, rot=3, clsetup=4, tables=5, repack=6, decode=7, bounds=8, full=9, init=10, plan=11,
          spread=12, runcl=13, cluster=14, query=15, merge=16, compact=17, lvsetup=18, gpost=19, c_tables=20,
          c_units=21, c_tsurv=22, c_tsmall=23, rotlate=24, order=25, c_spreads=26, c_direct=27, c_index=28,
          c_groups=29, choice=30, c_visited=31)
PX = dict(vpre=0, cands=1, q2w=2, enint=3, gtab=4, width=5, recyc=6, rtab=7, fullix=8, c_cands=9, c_fullix=10,
          visitix=11, prep=12, c_opened=13, getgq=14, runcl_all=15)


def load(data, kind, dim):
    Q = np.load(os.path.join(PREP, data, f"q_{kind}.npy")).astype(np.float32)
    Qp = np.zeros((len(Q), dim), np.float32)
    Qp[:, :Q.shape[1]] = Q
    T = np.load(os.path.join(PREP, data, f"truth_q_{kind}.npz"))["ids"][:, :K]
    return Qp, T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idx"); ap.add_argument("data"); ap.add_argument("kind"); ap.add_argument("out")
    ap.add_argument("--psis", default="3,3.5,4,4.5,5,5.5,6,7,8")
    ap.add_argument("--nq", type=int, default=1000)
    ap.add_argument("--prof-nq", type=int, default=1000)
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    import pyliminal
    t0 = time.time()
    ix = pyliminal.Index(a.idx, core=None)
    open_s = time.time() - t0
    Q, T = load(a.data, a.kind, ix.dim)
    Q, T = Q[:a.nq], T[:a.nq]
    res = dict(index=a.idx, data=a.data, kind=a.kind, K=ix.clusters, open_s=open_s,
               measured_costs={k: v for k, v in ix.measured_costs.items()}, rows=[])
    for q in Q[:100]:  # warm-up
        ix.knn_approx(q, K, 4.5)
    for psi in [float(x) for x in a.psis.split(",")]:
        rec = 0.0
        tmin = np.full(len(Q), np.inf)
        tsum = 0.0
        for rep in range(a.reps):
            for i, q in enumerate(Q):
                s = time.perf_counter_ns()
                r = ix.knn_approx(q, K, psi)
                d = time.perf_counter_ns() - s
                tmin[i] = min(tmin[i], d)
                tsum += d
                if rep == 0:
                    rec += len(np.intersect1d(r, T[i])) / K
        rec /= len(Q)
        acc = None
        hz = []
        for q in Q[:a.prof_nq]:
            cyc, cyx, lcyc, enter, blocks, din, dout, misc, h = ix.profile_approx2(q, K, psi)
            v = [np.array(x, float) for x in (cyc, cyx, lcyc, enter, blocks, din, dout, misc)]
            acc = v if acc is None else [x + y for x, y in zip(acc, v)]
            hz.append(h)
        n = min(a.prof_nq, len(Q))
        row = dict(psi=psi, recall=rec, t_mean_us=tsum / a.reps / len(Q) / 1e3, t_min_mean_us=float(tmin.mean() / 1e3),
                   t_min_median_us=float(np.median(tmin) / 1e3), hz=float(np.median(hz)), nprof=n,
                   cyc=(acc[0] / n).tolist(), cyx=(acc[1] / n).tolist(), lcyc=(acc[2] / n).tolist(),
                   enter=(acc[3] / n).tolist(), blocks=(acc[4] / n).tolist(), dec_in=(acc[5] / n).tolist(),
                   dec_out=(acc[6] / n).tolist(), misc=(acc[7] / n).tolist())
        res["rows"].append(row)
        print(time.strftime("%H:%M:%S"), os.path.basename(a.idx), a.kind, f"psi {psi:g} recall {rec:.4f} t {row['t_mean_us']:.0f} "
              f"min {row['t_min_mean_us']:.0f} us opened {row['cyx'][13]:.1f} groups {row['misc'][3]:.2f}", flush=True)
        json.dump(res, open(a.out, "w"), indent=0)
        if rec > 0.975:
            break


if __name__ == "__main__":
    main()
