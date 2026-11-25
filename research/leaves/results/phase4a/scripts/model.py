# model.py fit|check: layered.md's law of the read, rows ~ c S^gamma N^eta (S the rows a cluster, or for leaves the
# rows a parent through F = S / 2,000), fitted on phase 4a's counts and used to predict the larger sizes.
# Counts: per arm, size and query kind, the rows touched and the stored vectors read (profile_size.py's explain counts,
# means over the kind's 100 queries of the 200-query subset) at mean recall 0.95 and 0.9, log-linear between the psi
# grid points either side (recall per psi from the suite's run of that arm on the same 100 queries).
# fit: fits on 0.48M to 4.82M and writes the predictions for 2.5M, 7.5M and 9.65M (predictions.json, .md).
# check: compares the predictions with the counts measured there.
import csv, glob, json, math, os, sys
from collections import defaultdict
import numpy as np

E = (os.path.expanduser("~") + "/code/liminal-leaves-env")
RES = os.path.join(E, "bench/suite/results/leaves-val")
OUT = (os.path.expanduser("~") + "/code/liminal-leaves/rust/results/leaves/phase4a")
N = {"lp-0.48m": 482332, "lp-0.96m": 964673, "lp-1.93m": 1929345, "lp-2.5m": 2508140, "lp-4.82m": 4823354,
     "lp-7.5m": 7524427, "lp-9.65m": 9646707}
KINDS = {"text": range(0, 100), "image": range(1000, 1100)}
TARGETS = [0.9, 0.95]
FIT = ["lp-0.48m", "lp-0.96m", "lp-1.93m", "lp-4.82m"]
PRED = ["lp-2.5m", "lp-7.5m", "lp-9.65m"]


def rule(n):
    return 2000 * 2 ** max(0, math.ceil(math.log2(n / 1e6) / 2 - 0.5))


def counts(ds, arm):
    """{(kind, target): (rows, stored)} for an arm at a size, or {} when not run."""
    prof = os.path.join(E, "profile", f"4a-{ds}-{arm}.csv")
    res = os.path.join(RES, ds, f"{arm}.csv")
    if not (os.path.exists(prof) and os.path.exists(res)):
        return {}
    rec = defaultdict(list)
    for r in csv.DictReader(open(res)):
        if r["type"] == "approx":
            rec[(json.loads(r["param"])["psi"], int(r["query"]))].append(float(r["recall"]))
    cnt = defaultdict(lambda: ([], []))
    for r in csv.DictReader(open(prof)):
        cnt[(float(r["psi"]), int(r["query"]))][0].append(float(r["touched"]))
        cnt[(float(r["psi"]), int(r["query"]))][1].append(float(r["full_reads"]))
    out = {}
    for kind, qs in KINDS.items():
        psis = sorted({p for p, q in cnt if q in qs})
        pts = []
        for p in psis:
            rr = [rec[(p, q)][0] for q in qs if (p, q) in rec]
            tt = [cnt[(p, q)][0][0] for q in qs if (p, q) in cnt]
            ff = [cnt[(p, q)][1][0] for q in qs if (p, q) in cnt]
            if rr and tt:
                pts.append((np.mean(rr), np.mean(tt), np.mean(ff)))
        for t in TARGETS:
            for (r0, a0, b0), (r1, a1, b1) in zip(pts, pts[1:]):
                if r0 < t <= r1:
                    w = (t - r0) / (r1 - r0)
                    out[(kind, t)] = (math.exp(math.log(a0) + w * (math.log(a1) - math.log(a0))),
                                      math.exp(math.log(max(b0, 1)) + w * (math.log(max(b1, 1)) - math.log(max(b0, 1)))))
                    break
    return out


def arms_at(ds, fam, seed=0):
    """The arm that stands for a family at a size: below the rule's 2,000 every family is the default."""
    big = rule(N[ds]) > 2000
    if fam == "def" or not big:
        return f"vx-def-s{seed}"
    return f"vx-{fam}-s{seed}"


def fit_family(fam, kind, t, which):
    """Least squares of log count on log N (+ log S or log F) over the fit sizes, seeds 0 and 1 where run."""
    X, y = [], []
    for ds in FIT:
        for seed in (0, 1):
            c = counts(ds, arms_at(ds, fam, seed))
            if (kind, t) not in c:
                continue
            S = rule(N[ds]) if fam != "p2k" else 2000
            v = c[(kind, t)][which]
            X.append([1.0, math.log(N[ds]), math.log(S / 2000)])
            y.append(math.log(v))
    X, y = np.array(X), np.array(y)
    # the third column is all zero for plain clusters (and constant at a size): drop it then
    cols = [0, 1] + ([2] if np.ptp(X[:, 2]) > 0 else [])
    b, *_ = np.linalg.lstsq(X[:, cols], y, rcond=None)
    coef = dict(zip(["log c", "eta", "gamma"], [0.0] * 3))
    for i, c in zip(cols, b):
        coef[["log c", "eta", "gamma"][i]] = float(c)
    resid = float(np.sqrt(np.mean((X[:, cols] @ b - y) ** 2))) if len(y) > len(cols) else float("nan")
    return coef, resid, len(y)


def predict(coef, ds, fam):
    S = rule(N[ds]) if fam != "p2k" else 2000
    return math.exp(coef["log c"] + coef["eta"] * math.log(N[ds]) + coef["gamma"] * math.log(S / 2000))


def main():
    mode = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    pj = os.path.join(OUT, "predictions.json")
    if mode == "fit":
        pred, lines = {}, ["| family | kind | recall | count | eta | gamma (S, or F for leaves) | rms log error, points | "
                           + " | ".join(PRED) + " |", "|---" * (7 + len(PRED)) + "|"]
        for fam in ("def", "lf", "p2k"):
            for kind in KINDS:
                for t in TARGETS:
                    for wi, which in enumerate(("rows touched", "stored vectors")):
                        coef, resid, npts = fit_family(fam, kind, t, wi)
                        p = {ds: predict(coef, ds, fam) for ds in PRED}
                        pred[f"{fam}|{kind}|{t}|{which}"] = dict(coef=coef, resid=resid, points=npts, predict=p)
                        lines.append(f"| {fam} | {kind} | {t} | {which} | {coef['eta']:.3f} | {coef['gamma']:.3f} | "
                                     f"{resid:.3f}, {npts} | " + " | ".join(f"{p[d]:,.0f}" for d in PRED) + " |")
        json.dump(pred, open(pj, "w"), indent=1)
        open(os.path.join(OUT, "predictions.md"), "w").write("\n".join(lines) + "\n")
        print("\n".join(lines))
    else:
        pred = json.load(open(pj))
        print("| family | kind | recall | count | size | predicted | measured (seeds) | measured / predicted |")
        print("|---|---|---|---|---|---|---|---|")
        for key, v in pred.items():
            fam, kind, t, which = key.split("|")
            wi = 0 if which == "rows touched" else 1
            for ds in PRED:
                ms = [counts(ds, arms_at(ds, fam, s)).get((kind, float(t)), (None, None))[wi] for s in range(3)]
                ms = [m for m in ms if m]
                if not ms:
                    continue
                m = float(np.mean(ms))
                print(f"| {fam} | {kind} | {t} | {which} | {ds} | {v['predict'][ds]:,.0f} | {m:,.0f} ({len(ms)}) | {m / v['predict'][ds]:.2f} |")


if __name__ == "__main__":
    main()
