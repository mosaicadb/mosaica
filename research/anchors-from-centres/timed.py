# Phase 3, small and paired (REPORT.md "Phase 3"): the support table timed in the library on one fit, three arms that
# differ only in the table, on a shared machine. The arms are run in rounds, each round every arm in a rotated order
# over every query, so drift in the machine falls on all of them; a query's time is its median over rounds, and arms
# are compared by the paired ratio per query (geometric mean). The same arm's rounds against each other give the noise.
# usage: python3 -I timed.py FIT_DIR QUERIES.npy KINDS.json WORK_DIR [--core 3] [--rounds 7] [--nq 100]
#   FIT_DIR: a fit by crates/liminal/tools/fit.py (not changed; each arm gets a hard-linked copy in WORK_DIR)
# Arms: "centres" (the fit's own anchors: one per cluster while K <= 4,096), "a1024" (1,024 k-means anchors of the
# centre directions), "notable" (no table). Types: exact k-NN (k = 10), threshold queries at shares 1e-4 and 1e-2 of
# the rows, approximate k-NN (k = 10) at psi 2, 3, 4 and 6 with its recall against the exact answer.
# Writes WORK_DIR/timed.json.
import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import time

import numpy as np

ARMS = {"centres": {}, "a1024": dict(anchors=1024), "notable": dict(no_table=True)}
PSI = [2, 3, 4, 6]
SHARES = [1e-4, 1e-2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fit")
    ap.add_argument("queries")
    ap.add_argument("kinds")
    ap.add_argument("work")
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--rounds", type=int, default=7)
    ap.add_argument("--nq", type=int, default=100, help="queries per kind")
    ap.add_argument("--vectors", default="", help="the fit's source vectors, when the fit holds no Xs.npy")
    ap.add_argument("--rows", default="", help="the fit's --rows, with --vectors")
    ap.add_argument("--arms", default="", help="NAME=OPTS,...: arms to run in place of the default three, OPTS empty, "
                    "anchors:A or no_table (an arm whose directory exists keeps its index and anchors)")
    a = ap.parse_args()
    import pyliminal
    global ARMS
    if a.arms:
        ARMS = {}
        for spec in a.arms.split(","):
            name, _, o = spec.partition("=")
            ARMS[name] = {} if not o else dict(no_table=True) if o == "no_table" else dict(anchors=int(o.split(":")[1]))
    os.makedirs(a.work, exist_ok=True)
    out = {"arms": {}, "build": {}}
    # build each arm once (encode on every core), then reopen as saved for the timing
    for arm, kw in ARMS.items():
        d = os.path.join(a.work, arm)
        if not os.path.exists(d):
            subprocess.run(["cp", "-al", a.fit, d], check=True)
        # opens the saved index, or encodes it again when missing or stale (another build of the library)
        t = time.time()
        ix = pyliminal.Index(d, **kw)
        out["build"][arm] = dict(open_or_encode_s=round(time.time() - t, 1))
        del ix
        js = json.load(open(os.path.join(d, "encoded", "index.json")))
        sz = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(d, "encoded")) for f in fs)
        out["build"].setdefault(arm, {}).update(nanch=js.get("nanch"), encoded_bytes=sz)
        print(arm, out["build"][arm], flush=True)

    Q = np.load(a.queries).astype(np.float32)
    kinds = np.array(json.load(open(a.kinds)))
    pick = np.concatenate([np.flatnonzero(kinds == k)[:a.nq] for k in sorted(set(kinds))])
    Q, kinds = Q[pick], kinds[pick]
    nq = len(Q)
    # exact answers from the first arm (every arm answers exactly the same); thresholds by share from the fit's rows
    # (the k-th and (k+1)-th best scores' midpoint, in f32 over the f16 rows: a timing input, not an answer checked)
    ix = pyliminal.Index(os.path.join(a.work, "centres"), rebuild=False, core=a.core)
    dim = ix.dim
    Qp = np.zeros((nq, dim), np.float32)
    Qp[:, :Q.shape[1]] = Q
    exact = [sorted(ix.knn(Qp[i].copy(), 10)) for i in range(nq)]
    del ix
    X = np.load(os.path.join(a.fit, "Xs.npy"), mmap_mode="r") if os.path.exists(os.path.join(a.fit, "Xs.npy")) else None
    if X is None:
        src = json.load(open(os.path.join(a.fit, "meta.json")))
        V = np.load(a.vectors, mmap_mode="r")
        rows = np.load(a.rows)
    N = len(rows) if X is None else X.shape[0]
    S = np.empty((nq, N), np.float32)
    for b in range(0, N, 262144):
        B = np.asarray(X[b:b + 262144] if X is not None else V[rows[b:b + 262144]], dtype=np.float32)[:, :Q.shape[1]]
        S[:, b:b + len(B)] = Q @ B.T
    ths = {}
    for s_ in SHARES:
        k = max(1, int(round(s_ * N)))
        top = -np.sort(-np.partition(-S, k, axis=1)[:, :k + 1], axis=1)
        ths[s_] = [float((top[i, k - 1] + top[i, k]) / 2) for i in range(nq)]
    del S
    tasks = [("exact", None)] + [("threshold", s) for s in SHARES] + [("approx", p) for p in PSI]
    times = {arm: {f"{t}:{p}": np.full((a.rounds, nq), np.nan) for t, p in tasks} for arm in ARMS}
    recall = {arm: {p: [] for p in PSI} for arm in ARMS}
    names = list(ARMS)
    for r in range(a.rounds):
        order = names[r % len(names):] + names[:r % len(names)]
        for arm in order:
            ix = pyliminal.Index(os.path.join(a.work, arm), rebuild=False, core=a.core, **ARMS[arm])
            for i in range(nq):  # warm the query path once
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
                    if t == "approx" and r == 0:
                        recall[arm][p].append(len(set(list(res)) & set(exact[i])) / 10)
            del ix
            print(f"round {r + 1}/{a.rounds}: {arm} done", flush=True)

    out["nq"] = nq
    out["rounds"] = a.rounds
    out["kinds"] = sorted(set(kinds))
    for arm in names:
        res = {}
        for key, T in times[arm].items():
            med = np.nanmedian(T, axis=0)
            row = {}
            for k in out["kinds"]:
                m = kinds == k
                row[k] = dict(ms_mean=round(float(np.nanmean(med[m]) * 1e3), 4))
                if arm != "centres":
                    base = np.nanmedian(times["centres"][key], axis=0)
                    rat = med[m] / base[m]
                    rat = rat[np.isfinite(rat)]
                    row[k]["ratio_vs_centres"] = round(float(np.exp(np.mean(np.log(rat)))), 4) if len(rat) else None
                # noise: one round against another of the same arm, as a paired ratio (geometric spread)
                lr = np.log(T[:, m][:, np.isfinite(T[0, m])])
                if lr.shape[0] >= 2 and lr.shape[1]:
                    d = lr[1::2][:lr[0::2].shape[0]] - lr[0::2][:lr[1::2].shape[0]]
                    row[k]["round_to_round_gm"] = round(float(np.exp(np.abs(d.mean(axis=1)).mean())), 4) if d.size else None
            res[key] = row
        for p in PSI:
            rc = np.array(recall[arm][p])
            for k in out["kinds"]:
                res[f"approx:{p}"][k]["recall"] = round(float(rc[kinds == k].mean()), 4)
        out["arms"][arm] = res
    # bootstrap 95% intervals over queries for each arm's ratio to "centres", and an A/A check: the first half of the
    # rounds against the second half of "centres" itself
    rng = np.random.default_rng(0)
    for key in times["centres"]:
        base = times["centres"][key]
        for k in out["kinds"]:
            m = kinds == k
            h = a.rounds // 2
            for arm, T in [(x, times[x][key]) for x in names if x != "centres"] + [("centres-AA", None)]:
                if T is None:
                    lr = np.log(np.nanmedian(base[:h, m], 0)) - np.log(np.nanmedian(base[h:, m], 0))
                else:
                    lr = np.log(np.nanmedian(T[:, m], 0)) - np.log(np.nanmedian(base[:, m], 0))
                lr = lr[np.isfinite(lr)]
                if not len(lr):
                    continue
                bs = [np.exp(rng.choice(lr, len(lr)).mean()) for _ in range(2000)]
                out["arms"].setdefault(arm, {}).setdefault(key, {}).setdefault(k, {})["ratio_ci95"] = [
                    round(float(np.exp(lr.mean())), 4), round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)]
    np.savez(os.path.join(a.work, "timed_raw.npz"), kinds=kinds, **{f"{arm}|{key}": T for arm in names for key, T in times[arm].items()})
    json.dump(out, open(os.path.join(a.work, "timed.json"), "w"), indent=1)
    print(json.dumps(out["arms"], indent=1))


if __name__ == "__main__":
    main()
