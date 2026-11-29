# Phase 3, which part of the table pays (REPORT.md "Phase 3, small"): on one opened index with the table (every centre
# as an anchor), the library's timing switches turn off one use of the table at a time (crates/liminal/src/v2/opts.rs):
#   full       the table as built
#   no-cut     no whole cluster decided by the table (TABLE_NO_CUT)
#   no-range   the sorted range from the centre's bound alone (TABLE_NO_RANGE)
#   none-used  both, and exact k-NN's level seed by the centre's bound (all three switches): the table unused, though its
#              anchor search still runs
# plus "notable", the index built with no table (no anchors, no anchor search). Arms that share the index are flipped
# within a round by the switch mask, so they meet the same machine state; rounds rotate the order. A query's time is
# its median over rounds; arms are compared to "full" by the per-query paired ratio, with a bootstrap interval over
# queries and an A/A check (full's first half of rounds against its second half).
# usage: python3 -I timed_parts.py WORK_DIR QUERIES.npy KINDS.json FIT_DIR [--core 3] [--rounds 9] [--nq 100]
#   WORK_DIR holds timed.py's arms "centres" and "notable" (rebuilt here if the library changed).
import argparse
import json
import os
import time

import numpy as np

CUT, RANGE, SEED = 1 << 13, 1 << 14, 1 << 15
MASKS = {"full": 0, "no-cut": CUT, "no-range": RANGE, "none-used": CUT | RANGE | SEED}
SHARES = [1e-4, 1e-2]
PSI = [2, 4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("queries")
    ap.add_argument("kinds")
    ap.add_argument("fit")
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--rounds", type=int, default=9)
    ap.add_argument("--nq", type=int, default=100)
    a = ap.parse_args()
    import pyliminal
    Q = np.load(a.queries).astype(np.float32)
    kinds = np.array(json.load(open(a.kinds)))
    pick = np.concatenate([np.flatnonzero(kinds == k)[:a.nq] for k in sorted(set(kinds))])
    Q, kinds = Q[pick], kinds[pick]
    nq = len(Q)
    ixs = {"centres": pyliminal.Index(os.path.join(a.work, "centres"), core=a.core),
           "notable": pyliminal.Index(os.path.join(a.work, "notable"), core=a.core, no_table=True)}
    dim = ixs["centres"].dim
    Qp = np.zeros((nq, dim), np.float32)
    Qp[:, :Q.shape[1]] = Q
    X = np.load(os.path.join(a.fit, "Xs.npy"), mmap_mode="r")
    N = X.shape[0]
    S = np.empty((nq, N), np.float32)
    for b in range(0, N, 262144):
        B = np.asarray(X[b:b + 262144], dtype=np.float32)[:, :Q.shape[1]]
        S[:, b:b + len(B)] = Q @ B.T
    ths = {}
    for s_ in SHARES:
        k = max(1, int(round(s_ * N)))
        top = -np.sort(-np.partition(-S, k, axis=1)[:, :k + 1], axis=1)
        ths[s_] = [float((top[i, k - 1] + top[i, k]) / 2) for i in range(nq)]
    del S
    exact = [sorted(ixs["centres"].knn(Qp[i].copy(), 10)) for i in range(nq)]
    arms = [(m, "centres", mask) for m, mask in MASKS.items()] + [("notable", "notable", 0)]
    tasks = [("exact", None)] + [("threshold", s) for s in SHARES] + [("approx", p) for p in PSI]
    times = {arm: {f"{t}:{p}": np.full((a.rounds, nq), np.nan) for t, p in tasks} for arm, _, _ in arms}
    for r in range(a.rounds):
        order = arms[r % len(arms):] + arms[:r % len(arms)]
        for arm, ixname, mask in order:
            ix = ixs[ixname]
            pyliminal.set_opts(mask)
            for i in range(0, nq, 4):
                ix.knn(Qp[i].copy(), 10)
            for t, p in tasks:
                key = f"{t}:{p}"
                for i in range(nq):
                    q = Qp[i].copy()
                    t0 = time.perf_counter()
                    if t == "exact":
                        res = ix.knn(q, 10)
                    elif t == "threshold":
                        res = ix.threshold(q, ths[p][i])
                    else:
                        res = ix.knn_approx(q, 10, p)
                    times[arm][key][r, i] = time.perf_counter() - t0
                    if t == "exact" and r == 0:
                        assert sorted(res) == exact[i], f"{arm}: exact k-NN differs on query {i}"
            pyliminal.set_opts(0)
        print(f"round {r + 1}/{a.rounds}", flush=True)
    out = dict(nq=nq, rounds=a.rounds, kinds=sorted(set(kinds)), arms={})
    rng = np.random.default_rng(0)
    for key in times["full"]:
        base = times["full"][key]
        for k in out["kinds"]:
            m = kinds == k
            h = a.rounds // 2
            out["arms"].setdefault("full", {}).setdefault(key, {})[k] = dict(
                ms_mean=round(float(np.nanmean(np.nanmedian(base[:, m], 0)) * 1e3), 4))
            for arm in [x for x, _, _ in arms if x != "full"] + ["full-AA"]:
                if arm == "full-AA":
                    lr = np.log(np.nanmedian(base[:h, m], 0)) - np.log(np.nanmedian(base[h:, m], 0))
                else:
                    lr = np.log(np.nanmedian(times[arm][key][:, m], 0)) - np.log(np.nanmedian(base[:, m], 0))
                lr = lr[np.isfinite(lr)]
                bs = [np.exp(rng.choice(lr, len(lr)).mean()) for _ in range(2000)]
                out["arms"].setdefault(arm, {}).setdefault(key, {})[k] = dict(
                    ratio_ci95=[round(float(np.exp(lr.mean())), 4), round(float(np.percentile(bs, 2.5)), 4),
                                round(float(np.percentile(bs, 97.5)), 4)])
    np.savez(os.path.join(a.work, "timed_parts_raw.npz"), kinds=kinds,
             **{f"{arm}|{key}": T for arm in times for key, T in times[arm].items()})
    json.dump(out, open(os.path.join(a.work, "timed_parts.json"), "w"), indent=1)
    print(json.dumps(out["arms"], indent=1))


if __name__ == "__main__":
    main()
