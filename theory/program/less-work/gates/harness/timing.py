# A cost model of the library's approximate k-NN on this machine, fitted to run_lib.py's timings, to turn another
# gate's mean counts into a time RELATIVE TO A NAMED BASELINE. Every figure from it is [model], never [measured].
#
#   from timing import relative, predict_us, baselines
#   relative({"centres": 500, "clusters": 40, "rows": 80_000, "vectors": 9_000}, "laion:text:pc2000:0.95")
#     -> predicted time of that reader / predicted time of the library's pc2000 build at recall 0.95 on text queries
#
# counts (means per query): "centres" centres scored (the library scores all K), "clusters" clusters read,
# "rows" rows touched (scored at the first level), "vectors" stored (full) vectors read, "groups" groups (local
# bases, 8 on LAION) set up. A missing "vectors" is filled from "rows" at the baseline's own ratio vectors/rows, a
# missing "groups" with the baseline's own (say so when quoting). The model is per dataset (the
# constants scale with the dimension); the dataset is the baseline's.
#
#   python3 timing.py fit        refit model.json from WORK/timings/*.json (leave-out errors printed)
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


def _model():
    return json.load(open(MODEL))


def baselines():
    """Name -> the library's mean counts (and measured ms, this machine) at that point."""
    return _model()["baselines"]


def predict_us(counts, data):
    """The model's time per query in microseconds ON THIS MACHINE for mean counts `counts` on dataset `data`."""
    m = _model()["datasets"][data]
    return m["c0"] + sum(m["c"][t] * float(counts[t]) for t in TERMS)


def relative(counts, baseline, data=None):
    """Predicted time of `counts` over the predicted time of the named baseline's counts (both by the model, so the
    model's overall level cancels). [model]"""
    b = baselines()[baseline]
    data = data or baseline.split(":")[0]
    c = dict(counts)
    if "vectors" not in c:
        c["vectors"] = c["rows"] * b["vectors"] / b["rows"]
    if "groups" not in c:  # groups (local bases) set up: the baseline's own, unless the reader says otherwise
        c["groups"] = b["groups"]
    for t in TERMS:
        if t not in c:
            raise KeyError(f"counts need {t!r} (have {sorted(counts)})")
    return predict_us(c, data) / predict_us(b, data)


def error_bar():
    """The model's error on configurations left out of the fit (relative, as fitted)."""
    return _model()["error"]


# ---------------------------------------------------------------- fitting
def points():
    """One point per (timing file, arm, kind, psi): the library's mean counts and the median over passes of the mean
    time per query (ms, this machine)."""
    pts = []
    for f in sorted(glob.glob(os.path.join(WORK, "timings", "*.json"))):
        rec = json.load(open(f))
        if not rec.get("complete") or rec["name"].startswith("noise"):
            continue
        for lb in rec["arms"]:
            if lb.endswith("'"):
                continue
            cn = rec["counts"][lb]
            pc = int(lb.split("_pc")[1].split("_")[0])
            seed = lb.split("_s")[1].split("_")[0]
            for kind in rec["kinds"]:
                rows = {r["psi"]: r for r in cn["kinds"][kind]}
                for t in rec["times"][lb][kind]:
                    r = rows[t["psi"]]
                    pts.append(dict(file=rec["name"], data=rec["data"], arm=lb, pc=pc, seed=seed, kind=kind, psi=t["psi"],
                                    recall=r["recall"], centres=cn["K"], clusters=r["visited"], rows=r["touched"],
                                    vectors=r["full_reads"], spreads=r["spreads"], groups=r["groups"],
                                    ms=float(np.median(t["mean_ms"]))))
    return pts


def nnls_rel(X, y):
    """Non-negative least squares on relative error: minimise sum ((X c - y) / y)^2, c >= 0."""
    from scipy.optimize import nnls
    w = 1.0 / y
    c, _ = nnls(X * w[:, None], y * w)
    return c


def design(pts, terms, intercept):
    X = np.array([[p[t] for t in terms] for p in pts], float)
    if intercept:
        X = np.c_[np.ones(len(pts)), X]
    return X


def fit_one(pts, terms=TERMS, intercept=True):
    y = np.array([p["ms"] * 1e3 for p in pts])
    c = nnls_rel(design(pts, terms, intercept), y)
    return c


def pred(c, pts, terms=TERMS, intercept=True):
    return design(pts, terms, intercept) @ c


def cv(pts, key, terms=TERMS, intercept=True):
    """Leave out every value of `key` in turn: relative errors of the left-out points."""
    errs = []
    for v in sorted({p[key] for p in pts}):
        tr = [p for p in pts if p[key] != v]
        te = [p for p in pts if p[key] == v]
        if len({p["pc"] for p in tr}) < 2 and key == "pc":
            continue
        c = fit_one(tr, terms, intercept)
        e = pred(c, te, terms, intercept) / np.array([p["ms"] * 1e3 for p in te]) - 1
        errs.append((v, e))
    return errs


def ratio_cv(pts, terms=TERMS, intercept=True):
    """The use the model is put to: a ratio between two configurations of one dataset and kind. Leaving out one
    cluster size, predict each left-out point's time relative to a pc2000 point of the same seed, kind and psi, and
    compare with the measured ratio."""
    errs = []
    for v in sorted({p["pc"] for p in pts}):
        if v == 2000:
            continue
        tr = [p for p in pts if p["pc"] != v]
        c = fit_one(tr, terms, intercept)
        base = {(p["data"], p["seed"], p["kind"], p["psi"]): p for p in pts if p["pc"] == 2000}
        for p in pts:
            if p["pc"] != v:
                continue
            b = base.get((p["data"], p["seed"], p["kind"], p["psi"]))
            if b is None:
                continue
            pr = pred(c, [p], terms, intercept)[0] / pred(c, [b], terms, intercept)[0]
            errs.append(pr / (p["ms"] / b["ms"]) - 1)
    return np.array(errs)


def main_fit():
    pts = points()
    out = dict(note="[model] fitted to run_lib.py timings on this machine; constants in microseconds (this machine)",
               terms=TERMS, datasets={}, baselines={}, error={})
    for data in sorted({p["data"] for p in pts}):
        P = [p for p in pts if p["data"] == data]
        c = fit_one(P)
        e_in = pred(c, P) / np.array([p["ms"] * 1e3 for p in P]) - 1
        out["datasets"][data] = dict(c0=float(c[0]), c={t: float(x) for t, x in zip(TERMS, c[1:])}, n_points=len(P),
                                     in_sample_rms=float(np.sqrt(np.mean(e_in ** 2))))
        rep = {}
        for key in ("pc", "kind", "seed"):
            ers = cv(P, key)
            if ers:
                allr = np.concatenate([e for _, e in ers])
                rep[key] = dict(rms=float(np.sqrt(np.mean(allr ** 2))), max=float(np.abs(allr).max()),
                                by={str(v): dict(rms=float(np.sqrt(np.mean(e ** 2))), mean=float(e.mean())) for v, e in ers})
        rr = ratio_cv(P)
        if len(rr):
            rep["ratio_leave_pc_out"] = dict(rms=float(np.sqrt(np.mean(rr ** 2))), max=float(np.abs(rr).max()),
                                             p90=float(np.percentile(np.abs(rr), 90)), n=int(len(rr)))
        out["error"][data] = rep
        print(data, json.dumps(out["datasets"][data]), "\n  leave-out:", json.dumps(rep, indent=None)[:1500])
    # baselines: the library's counts at each recall target, per dataset, kind and cluster size (mean over seeds)
    sys.path.insert(0, HERE)
    from run_lib import at_recall, TARGETS
    for f in sorted(glob.glob(os.path.join(WORK, "timings", "*.json"))):
        rec = json.load(open(f))
        if not rec.get("complete") or rec["name"].startswith("noise"):
            continue
        for lb in rec["arms"]:
            if lb.endswith("'"):
                continue
            cn = rec["counts"][lb]
            pc = int(lb.split("_pc")[1].split("_")[0])
            for kind in rec["kinds"]:
                rows = cn["kinds"][kind]
                tim = {t["psi"]: float(np.median(t["mean_ms"])) for t in rec["times"][lb][kind]}
                for tg in TARGETS:
                    d = dict(centres=cn["K"], clusters=at_recall(rows, "visited", tg), rows=at_recall(rows, "touched", tg),
                             vectors=at_recall(rows, "full_reads", tg), groups=at_recall(rows, "groups", tg),
                             ms=at_recall(rows, None, tg, [tim[r["psi"]] for r in rows]))
                    if None in d.values():
                        continue
                    out["baselines"].setdefault(f"{rec['data']}:{kind}:pc{pc}:{tg}", []).append(d)
    out["baselines"] = {k: {t: float(np.mean([d[t] for d in v])) for t in v[0]} | {"builds": len(v)}
                        for k, v in sorted(out["baselines"].items())}
    json.dump(out, open(MODEL, "w"), indent=1)
    print("wrote", MODEL, len(out["baselines"]), "baselines")


if __name__ == "__main__":
    if sys.argv[1:] == ["fit"]:
        main_fit()
    elif sys.argv[1:] == ["list"]:
        for k, v in baselines().items():
            print(k, {t: round(x, 1) for t, x in v.items()})
    else:
        print(__doc__ if __doc__ else open(__file__).read().split("import glob")[0])
