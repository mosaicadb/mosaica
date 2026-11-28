# The live stop's runs (live.py) evaluated: each rule's dial fitted on the UNFILTERED training queries (k = 10; for
# rule A also at k = 40, the effective k of the quarter sets), then applied to every set's test queries; against today's
# stop at its psi re-fitted on the same test queries (today2.py / today2t), and at its unfiltered psi, and against the
# static stop (keff.py's reader rule on the same queries).
# Rules: A (stop when the least unread live zeta exceeds gamma) and C (stop when the expected miss
# E <= B k), each with the global ("glob") or local ("loc", lead B) shift.
# Modelled time (us): 3.5 a cluster read + 0.03 a visible row + the re-solves (40 bisection steps over the first-priced
# clusters still unread, 0.02 us a term) for the live rules; today's: 3.5 a cluster + 0.03 a row + 0.3 a sigma.
#   python3 live_eval.py <name> <kind>  ->  out/live_<name>_<kind>.json
import json, os, sys
import numpy as np
import rp
from common2 import W1, W2, HERE, TARGETS, log

name, kind = sys.argv[1], sys.argv[2]
Z = np.load(f"{W2}/{name}/live_{kind}.npz", allow_pickle=True)
keys = Z.files
TD = rp.Today(f"{W2}/{name}/today2_{kind}.npz")
TT = rp.Today(f"{W2}/{name}/today2t_{kind}.npz") if os.path.exists(f"{W2}/{name}/today2t_{kind}.npz") else None
C_CL, C_ROW, C_SIG, C_TERM, IT = 3.5, 0.03, 0.3, 0.02, 40


def runs(role, f, k, shift):
    p = f"{role}|{f}|{k}|{shift}|"
    return [{m: Z[p + m][i] for m in ("found", "rows", "minz", "E", "work")} for i in range(len(Z[p + "found"]))]


def stop_at(r, rule, x, k):
    """The read count where the rule stops (and the reader's top-up to k visible rows)."""
    if rule == "A":
        Mx = np.maximum.accumulate(r["minz"])
        T = int(np.searchsorted(Mx, x, side="right"))
    else:
        Em = np.minimum.accumulate(r["E"])
        T = int(np.searchsorted(-Em, -x * k, side="left"))
    T = min(T, len(r["found"]) - 1)
    tk = int(np.argmax(r["rows"] >= k)) if (r["rows"] >= k).any() else len(r["rows"]) - 1
    return max(T, tk)


def outcome(rs, rule, x, k):
    rec = rows = cost = 0.0
    for r in rs:
        T = stop_at(r, rule, x, k)
        rec += r["found"][T] / k
        rows += r["rows"][T]
        cost += C_CL * T + C_ROW * r["rows"][T] + C_TERM * IT * r["work"][:T + 1].sum()
    n = len(rs)
    return dict(recall=rec / n, rows=rows / n, us=cost / n, reads=float(np.mean([stop_at(r, rule, x, k) for r in rs])))


def fit(rs, rule, k, target):
    grid = np.arange(-2, 9, 0.02) if rule == "A" else np.exp(np.linspace(np.log(1e-3), np.log(5), 300))[::-1]
    for x in grid:
        if outcome(rs, rule, x, k)["recall"] >= target - 1e-12:
            return float(x)
    return float(grid[-1])


nq = len(Z["test|none|10|glob|found"])
res = dict(name=name, kind=kind, nq=nq, dial={}, sets={})
for shift in ("glob", "loc"):
    for rule in ("A", "C"):
        for kt in (10, 40):
            if rule == "C" and kt == 40:
                continue
            rs = runs("train", "none", kt, shift)
            res["dial"][f"{rule}|{shift}|{kt}"] = {str(r): fit(rs, rule, kt, r) for r in TARGETS}
log("dials", res["dial"])


def today_at(f, target):
    T = TT if f.startswith("tilt") else TD
    if T is None or not T.has(f, 10):
        return None, None
    fnd = T.T[f"test_{f}_10_found"][:, :nq].mean(1) / 10
    rws = T.T[f"test_{f}_10_rows"][:, :nq].mean(1)
    cls = T.T[f"test_{f}_10_clusters"][:, :nq].mean(1)
    sig = T.T[f"test_{f}_10_sigmas"][:, :nq].mean(1)
    P = T.P

    def at(psi):
        i = min(max(int(np.searchsorted(P, psi)), 1), len(P) - 1)
        w = min(max((psi - P[i - 1]) / (P[i] - P[i - 1]), 0), 1)
        g = lambda a: float((1 - w) * a[i - 1] + w * a[i])
        return dict(psi=float(psi), recall=g(fnd), rows=g(rws), us=C_CL * g(cls) + C_ROW * g(rws) + C_SIG * g(sig))
    j = int(np.argmax(fnd >= target - 1e-12))
    if fnd[j] < target - 1e-12:
        s = None
    else:
        psi = P[0] if j == 0 else P[j - 1] + (target - fnd[j - 1]) / (fnd[j] - fnd[j - 1]) * (P[j] - P[j - 1])
        s = at(psi)
    u = at(TD.psi_for("none", 10, target, "train"))
    return s, u


SETS = sorted({k.split("|")[1] for k in keys if k.startswith("test|")})
for f in SETS:
    row = {}
    for t in TARGETS:
        s, u = today_at(f, t)
        e = dict(today_set=s, today_unf=u)
        for shift in ("glob", "loc"):
            rs = runs("test", f, 10, shift)
            e[f"A|{shift}|10"] = dict(x=res["dial"][f"A|{shift}|10"][str(t)], **outcome(rs, "A", res["dial"][f"A|{shift}|10"][str(t)], 10))
            e[f"A|{shift}|40"] = dict(x=res["dial"][f"A|{shift}|40"][str(t)], **outcome(rs, "A", res["dial"][f"A|{shift}|40"][str(t)], 10))
            e[f"C|{shift}"] = dict(x=res["dial"][f"C|{shift}|10"][str(t)], **outcome(rs, "C", res["dial"][f"C|{shift}|10"][str(t)], 10))
            # the bound: the rule's dial fitted on this set's own test queries
            for rule in ("A", "C"):
                xb = fit(rs, rule, 10, t)
                e[f"{rule}|{shift}|bound"] = dict(x=xb, **outcome(rs, rule, xb, 10))
        row[str(t)] = e
        b = s["rows"] if s else float("nan")
        bu = s["us"] if s else float("nan")
        fmt = lambda a: f"{e[a]['recall']:.3f}/{e[a]['rows'] / b:.2f}/{e[a]['us'] / bu:.2f}"
        log(f"{f:<10} {t}: today@set rows {b:.0f} | " + " ".join(f"{a} {fmt(a)}" for a in ("A|glob|10", "A|loc|10", "A|glob|40", "C|glob", "C|loc", "A|loc|bound", "C|loc|bound"))
            + (f" | unf {u['recall']:.3f}/{u['rows'] / b:.2f}" if u else ""))
    res["sets"][f] = row
json.dump(res, open(f"{HERE}/out/live_{name}_{kind}.json", "w"), indent=1)
log("written")
