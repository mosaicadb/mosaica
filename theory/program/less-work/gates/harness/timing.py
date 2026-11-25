# A cost model of the library's approximate k-NN on this machine, fitted to run_lib.py's timings, to turn another
# gate's mean counts into a time RELATIVE TO A NAMED BASELINE. Every figure from it is [model], never [measured].
#
#   import sys; sys.path.insert(0, "theory/program/less-work/gates/harness")
#   from timing import relative, baselines, error_bar
#   relative({"centres": 500, "clusters": 40, "rows": 80_000, "vectors": 1_300, "groups": 4.5}, "laion:text:pc2000:0.95")
#     -> predicted time of that reader / predicted time of the library's 2,000-row build at recall 0.95, text queries
#
# counts (means per query): "centres" centres scored (the library scores all K), "clusters" clusters read, "rows"
# rows touched (every row of a cluster read is scored at the first level), "vectors" stored (full, f16) vectors read
# for the final re-rank, "groups" groups (local bases; LAION has 8) set up. A missing "vectors" is filled from "rows" at
# the baseline's own ratio vectors/rows, a missing "groups" with the baseline's own value; say so when quoting.
#
# The model, per dataset and query kind (the cost of a row depends on how deep the kind's rows go into the levels):
#   t = c0 + c_route centres + c_cluster clusters + c_row rows + c_vec vectors + c_group groups      (microseconds)
# c_route and c_group are fixed from measurements of their own (profile_approx's centre-scoring phase per centre;
# the library's measured group set-up constant grp_us, as gates/open-cost found it is not inside cl_us); c0, c_cluster,
# c_row and c_vec are fitted by non-negative least squares on relative error. Its error on configurations left out of
# the fit is in model.json ("error") and RESULTS.md section 3.
#
#   python3 timing.py fit        refit model.json from WORK/timings/valid_*.json
#   python3 timing.py list       the named baselines
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "model.json")
WORK = "/home/user/liminal-data/work/harness"
TERMS = ["centres", "clusters", "rows", "vectors", "groups"]
FITTED = ["clusters", "rows", "vectors"]


def _model():
    return json.load(open(MODEL))


def baselines():
    """Name 'data:kind:pc<M>:<recall>' -> the library's mean counts there (mean over builds) and its measured ms."""
    return _model()["baselines"]


def error_bar():
    """The model's error on configurations left out of the fit."""
    return _model()["error"]


def predict_us(counts, data, kind):
    """The model's time per query in microseconds ON THIS MACHINE. [model]"""
    m = _model()["models"][f"{data}:{kind}"]
    return m["c0"] + sum(m["c"][t] * float(counts[t]) for t in TERMS)


def relative(counts, baseline):
    """Predicted time of `counts` over the predicted time of the named baseline's own counts (both by the model of the
    baseline's dataset and kind, so the model's overall level cancels). [model]"""
    b = baselines()[baseline]
    data, kind = baseline.split(":")[:2]
    c = dict(counts)
    if "vectors" not in c:
        c["vectors"] = c["rows"] * b["vectors"] / b["rows"]
    if "groups" not in c:
        c["groups"] = b["groups"]
    for t in TERMS:
        if t not in c:
            raise KeyError(f"counts need {t!r} (have {sorted(counts)})")
    return predict_us(c, data, kind) / predict_us(b, data, kind)


# ---------------------------------------------------------------- fitting
def sessions():
    for f in sorted(glob.glob(os.path.join(WORK, "timings", "valid_*.json"))):
        rec = json.load(open(f))
        if rec.get("complete"):
            yield rec, np.load(f.replace(".json", "_perq.npz"))


def robust(z, lb, kind, psi):
    """Each query's median over passes, mean over queries (ms, this machine)."""
    return float(np.median(z[f"{lb}|{kind}|{psi:g}"], axis=0).mean() / 1e6)


def points():
    """One point per (session, arm, kind, psi): the library's mean counts and the robust mean time."""
    pts = []
    for rec, z in sessions():
        for lb in rec["arms"]:
            cn = rec["counts"][lb]
            pc = int(lb.split("_pc")[1].split("_")[0])
            seed = lb.split("_s")[1].split("_")[0]
            for kind in rec["kinds"]:
                for r in cn["kinds"][kind]:
                    pts.append(dict(data=rec["data"], arm=lb, pc=pc, seed=seed, kind=kind, psi=r["psi"],
                                    recall=r["recall"], centres=cn["K"], clusters=r["visited"], rows=r["touched"],
                                    vectors=r["full_reads"], groups=r["groups"], past_det=r["past_det"],
                                    ms=robust(z, lb, kind, r["psi"])))
    return pts


def fixed_constants():
    """c_route: the centre-scoring phase of profile_approx (P_PLAN) per centre, the minimum over the grid points of each
    build, median over builds; c_group: the library's measured grp_us, median over builds. Both microseconds."""
    route, grp = [], []
    for f in glob.glob(os.path.join(WORK, "idx", "*_s?", "counts.json")):
        c = json.load(open(f))
        route.append(min(r["phase_us"]["plan"] for k in c["kinds"] for r in c["kinds"][k]) / c["K"])
        grp.append(c["measured_costs"]["grp_us"])
    return dict(route=float(np.median(route)), route_range=[float(min(route)), float(max(route))],
                group=float(np.median(grp)), group_range=[float(min(grp)), float(max(grp))])


def fit_kind(P, fx):
    from scipy.optimize import nnls
    y = np.array([p["ms"] * 1e3 for p in P])
    rest = y - np.array([fx["route"] * p["centres"] + fx["group"] * p["groups"] for p in P])
    X = np.c_[np.ones(len(P)), np.array([[p[t] for t in FITTED] for p in P], float)]
    w = 1.0 / y
    c, _ = nnls(X * w[:, None], rest * w)
    return dict(c0=float(c[0]), c=dict(centres=fx["route"], groups=fx["group"], **{t: float(x) for t, x in zip(FITTED, c[1:])}))


def pred(m, p):
    return m["c0"] + sum(m["c"][t] * p[t] for t in TERMS)


def at_targets(pts_arm, key_fn):
    sys.path.insert(0, HERE)
    from run_lib import at_recall, TARGETS
    rows = sorted(pts_arm, key=lambda p: p["psi"])
    return {tg: at_recall(rows, None, tg, [key_fn(p) for p in rows]) for tg in TARGETS}


def main_fit():
    pts = points()
    fx = fixed_constants()
    out = dict(note="[model] fitted to run_lib.py timings on this machine (robust mean times); constants in microseconds, "
                    "this machine", terms=TERMS, fixed=fx, models={}, baselines={}, error={})
    for data in sorted({p["data"] for p in pts}):
        for kind in sorted({p["kind"] for p in pts if p["data"] == data}):
            P = [p for p in pts if p["data"] == data and p["kind"] == kind]
            m = fit_kind(P, fx)
            e_in = np.array([pred(m, p) / (p["ms"] * 1e3) - 1 for p in P])
            m.update(n_points=len(P), builds=sorted({p["arm"] for p in P}), in_sample_rms=float(np.sqrt(np.mean(e_in ** 2))))
            out["models"][f"{data}:{kind}"] = m
            # left out: each cluster size in turn (every seed of it); the error of each grid point's time, and of the time
            # ratio to the same seed's 2,000-row build at the recall targets (the use the model is put to)
            err_pt, err_ratio, err_seed = [], [], []
            for v in sorted({p["pc"] for p in P}):
                tr = [p for p in P if p["pc"] != v]
                mv = fit_kind(tr, fx)
                err_pt += [pred(mv, p) / (p["ms"] * 1e3) - 1 for p in P if p["pc"] == v]
                if v == 2000:
                    continue
                for seed in sorted({p["seed"] for p in P if p["pc"] == v}):
                    a = [p for p in P if p["pc"] == v and p["seed"] == seed]
                    b = [p for p in P if p["pc"] == 2000 and p["seed"] == seed]
                    if not b:
                        continue
                    ma, mb = at_targets(a, lambda p: p["ms"]), at_targets(b, lambda p: p["ms"])
                    pa, pb = at_targets(a, lambda p: pred(mv, p)), at_targets(b, lambda p: pred(mv, p))
                    for tg in ma:
                        if None not in (ma[tg], mb[tg], pa[tg], pb[tg]):
                            err_ratio.append(dict(pc=v, seed=seed, target=tg, measured=ma[tg] / mb[tg],
                                                  model=pa[tg] / pb[tg], err=(pa[tg] / pb[tg]) / (ma[tg] / mb[tg]) - 1))
            for s in sorted({p["seed"] for p in P}):
                if len({p["seed"] for p in P}) < 2:
                    break
                ms_ = fit_kind([p for p in P if p["seed"] != s], fx)
                err_seed += [pred(ms_, p) / (p["ms"] * 1e3) - 1 for p in P if p["seed"] == s]
            ep, er = np.array(err_pt), np.array([x["err"] for x in err_ratio])
            out["error"][f"{data}:{kind}"] = dict(
                leave_pc_out_points=dict(rms=float(np.sqrt(np.mean(ep ** 2))), max=float(np.abs(ep).max()), n=len(ep)),
                leave_pc_out_ratio_at_recall=dict(rms=float(np.sqrt(np.mean(er ** 2))), max=float(np.abs(er).max()), n=len(er),
                                                  cases=err_ratio),
                **({"leave_seed_out_points": dict(rms=float(np.sqrt(np.mean(np.square(err_seed)))),
                                                  max=float(np.abs(err_seed).max()), n=len(err_seed))} if err_seed else {}))
            print(f"{data}:{kind}", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in m["c"].items()}),
                  f"c0 {m['c0']:.1f}; in-sample rms {m['in_sample_rms']:.3f}; leave-pc-out points rms "
                  f"{out['error'][f'{data}:{kind}']['leave_pc_out_points']['rms']:.3f}, ratio at recall rms {np.sqrt(np.mean(er ** 2)):.3f} max {np.abs(er).max():.3f}")
    # baselines: the library's counts and robust time at each recall target, per dataset, kind and cluster size (mean
    # over builds)
    sys.path.insert(0, HERE)
    from run_lib import TARGETS
    acc = {}
    for p in pts:
        acc.setdefault((p["data"], p["kind"], p["pc"], p["seed"]), []).append(p)
    base = {}
    for (data, kind, pc, seed), P in acc.items():
        vals = {t: at_targets(P, lambda p, t=t: p[t]) for t in ["clusters", "rows", "vectors", "groups", "ms"]}
        for tg in TARGETS:
            d = {t: vals[t][tg] for t in vals}
            if None in d.values():
                continue
            d["centres"] = P[0]["centres"]
            base.setdefault(f"{data}:{kind}:pc{pc}:{tg}", []).append(d)
    out["baselines"] = {k: {t: float(np.mean([d[t] for d in v])) for t in v[0]} | {"builds": len(v)}
                        for k, v in sorted(base.items())}
    json.dump(out, open(MODEL, "w"), indent=1)
    print("wrote", MODEL, len(out["baselines"]), "baselines; fixed", fx)


if __name__ == "__main__":
    if sys.argv[1:] == ["fit"]:
        main_fit()
    elif sys.argv[1:] == ["list"]:
        for k, v in baselines().items():
            print(k, {t: round(x, 1) for t, x in v.items()})
    else:
        print(open(__file__).read().split("import glob")[0])
