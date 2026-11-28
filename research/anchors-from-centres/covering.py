# Phase 0 (PLAN.md): how close each query's nearest anchor is, against A and the anchors' construction, with no index.
# usage: python3 -I covering.py DS FIT_DIR_NAME [--A 16,64,256,1024,4096]
# Writes FIT_DIR/anchors.npz (every anchor set, for counted.py) and FIT_DIR/covering.json: for each anchor set and query kind, quantiles of theta (degrees) to the nearest anchor,
# and of theta to the anchor chosen from f16 and int8 copies of the anchors (a coarse search; any anchor is sound, so
# a coarse search costs only the angle it loses), with the share of queries whose choice changes.
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

QS = [0.1, 0.5, 0.9, 0.99]


def deg(cos):
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def int8(P):
    s = np.abs(P).max(axis=1, keepdims=True) / 127.0
    return np.round(P / s).astype(np.int8), s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ds")
    ap.add_argument("fit")
    ap.add_argument("--A", default="16,64,256,1024,4096")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    fd = os.path.join(C.ds_dir(a.ds), a.fit)
    cent = np.load(os.path.join(fd, "centres.npy"))
    Q, kinds = C.queries(a.ds)
    kinds = np.array([str(k) for k in kinds])
    learn = {k: np.load(os.path.join(C.ds_dir(a.ds), f"learn_{k}.npy")) for k in sorted(set(kinds))
             if os.path.exists(os.path.join(C.ds_dir(a.ds), f"learn_{k}.npy"))}
    sets = C.anchor_sets(cent, [int(x) for x in a.A.split(",")], a.seed, learn)
    # the proposal's T3 analogue: snapped 1,024 (or every centre) with each kind's 256 query-sample anchors
    base = "snapped-1024" if "snapped-1024" in sets else f"centres-{len(cent)}"
    for k in learn:
        sets[f"{base}+query-{k}-256"] = (np.concatenate([sets[base][0], sets[f"query-{k}-256"][0]]), None)
    np.savez(os.path.join(fd, "anchors.npz"), **{n: P for n, (P, _) in sets.items()})
    res = dict(K=len(cent), sets={})
    for name, (P, _) in sets.items():
        S = Q @ P.T
        best = S.max(axis=1)
        P16 = P.astype(np.float16).astype(np.float64)
        c16 = S[np.arange(len(Q)), (Q.astype(np.float32) @ P16.T.astype(np.float32)).argmax(axis=1)]
        P8, sc = int8(P)
        Q8, _ = int8(Q)
        c8 = S[np.arange(len(Q)), (Q8.astype(np.int32) @ P8.T.astype(np.int32) * sc.T).argmax(axis=1)]
        r = dict(A=len(P))
        for k in sorted(set(kinds)):
            m = kinds == k
            r[k] = dict(theta=np.quantile(deg(best[m]), QS).round(3).tolist(),
                        one_minus_cos_median=float(np.median(1 - best[m])),
                        theta_f16=np.quantile(deg(c16[m]), QS).round(3).tolist(),
                        theta_int8=np.quantile(deg(c8[m]), QS).round(3).tolist(),
                        changed_f16=float(np.mean(c16[m] < best[m])), changed_int8=float(np.mean(c8[m] < best[m])),
                        lost_int8_deg_max=float((deg(c8[m]) - deg(best[m])).max()))
        res["sets"][name] = r
        print(name, r["A"], {str(k): r[k]["theta"] for k in sorted(set(kinds))}, flush=True)
    # covering dimension: 1 - cos(theta_median) ~ A^(-2/d) over each construction's A series
    res["d_fit"] = {}
    for con in ("kmeans", "snapped", "fps", "random"):
        for k in sorted(set(kinds)):
            pts = [(v["A"], v[k]["one_minus_cos_median"]) for n, v in res["sets"].items() if n.startswith(con + "-")]
            if len(pts) >= 2:
                x, y = np.log([p[0] for p in pts]), np.log([p[1] for p in pts])
                sl = np.polyfit(x, y, 1)[0]
                res["d_fit"][f"{con}/{k}"] = dict(slope=round(float(sl), 4), d=round(float(-2 / sl), 1) if sl < 0 else None)
    C.save_json(os.path.join(fd, "covering.json"), res)
    print(json.dumps(res["d_fit"]))


if __name__ == "__main__":
    main()
