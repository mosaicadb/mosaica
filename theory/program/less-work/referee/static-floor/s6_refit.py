"""s6. Proposal 01's fit of Law (1.2) to the table of chapter 6, section 6.11, redone from the chapter's numbers.

The rows below are copied by the referee from `theory/06-approximate.md`, Replay A (rows read to recall 0.95 at
k = 10).  One rho per dataset by least squares on ln(share), K = N / nbar, as the proposal describes; the minimiser is
found by a bounded scalar search and not by the proposal's grid.  Also: the fit of the exact floor form; a fit with
K taken as the rounded number of clusters; and the leave-one-out prediction (fit on three cluster sizes, predict the
fourth), which the proposal did not report.
"""
import numpy as np
from scipy.optimize import minimize_scalar
from sf_lib import closed_share, floor_share

tab = {
    "glove":      (1183514, [(250, 51054), (1000, 98086), (4000, 173545), (16000, 278369)]),
    "yahoo":      (677305,  [(250, 7543), (1000, 18235), (4000, 41637), (16000, 96938)]),
    "LAION text": (1000448, [(250, 18052), (1000, 38978), (4000, 78395), (16000, 175216)]),
    "sift":       (1000000, [(250, 13278), (1000, 23193), (4000, 45632), (16000, 94975)]),
    "glove N/16": (73969,   [(250, 13130), (1000, 22598)]),
    "yahoo N/16": (42331,   [(250, 3655), (1000, 8010)]),
    "LAION N/16": (62528,   [(250, 6423), (1000, 13621)]),
    "sift N/16":  (62500,   [(250, 3884), (1000, 7003)]),
}
claimed = {"glove": 0.777, "yahoo": 0.896, "LAION text": 0.851, "sift": 0.887,
           "glove N/16": 0.742, "yahoo N/16": 0.865, "LAION N/16": 0.821}
r = 0.95


def fit(pts, N, form, Kof=lambda N, nb: N / nb):
    def err(rho):
        return sum((np.log(form(Kof(N, nb), rho, r)) - np.log(rows / N)) ** 2 for nb, rows in pts)
    res = minimize_scalar(err, bounds=(0.3, 0.995), method="bounded", options={"xatol": 1e-7})
    return res.x, np.sqrt(res.fun / len(pts))


print("Law (1.2), one rho per dataset; the proposal's rho in brackets")
for name, (N, pts) in tab.items():
    rho, rms = fit(pts, N, closed_share)
    ratios = " / ".join("%.2f" % (closed_share(N / nb, rho, r) / (rows / N)) for nb, rows in pts)
    shares = " / ".join("%.2f%%" % (100 * rows / N) for nb, rows in pts)
    print("  %-11s rho = %.3f (%s)  rms log error %.3f  measured shares %s  law over measured %s" % (
        name, rho, ("%.3f" % claimed[name]) if name in claimed else "not given", rms, shares, ratios))

print()
print("the exact floor form of Theorem 1.3 fitted the same way (the proposal: rms 0.052 to 0.078 on the cosine sets)")
for name in ("glove", "yahoo", "LAION text", "sift"):
    N, pts = tab[name]
    rho, rms = fit(pts, N, floor_share)
    print("  %-11s rho_eff = %.3f  rms log error %.3f  form over measured %s" % (
        name, rho, rms, " / ".join("%.2f" % (floor_share(N / nb, rho, r) / (rows / N)) for nb, rows in pts)))

print()
print("leave one cluster size out: fit rho on three sizes, predict the fourth (predicted over measured)")
for name in ("glove", "yahoo", "LAION text", "sift"):
    N, pts = tab[name]
    out = []
    for i in range(4):
        rho, _ = fit(pts[:i] + pts[i + 1:], N, closed_share)
        nb, rows = pts[i]
        out.append("%.2f" % (closed_share(N / nb, rho, r) / (rows / N)))
    print("  %-11s %s" % (name, " / ".join(out)))

print()
print("a two-parameter power law ln(share) = c - u ln K fitted to the same four points, for comparison (rms log error)")
for name in ("glove", "yahoo", "LAION text", "sift"):
    N, pts = tab[name]
    x = np.log([N / nb for nb, _ in pts]); y = np.log([rows / N for _, rows in pts])
    A = np.vstack([np.ones(4), x]).T
    coef, res, *_ = np.linalg.lstsq(A, y, rcond=None)
    print("  %-11s u = %.3f  rms %.3f" % (name, -coef[1], np.sqrt(np.sum((A @ coef - y) ** 2) / 4)))

print()
print("what rho means if the law is read as the floor's shape: local exponent -dln(share)/dlnK of (1.2) at the ends of the range")
for name in ("glove", "yahoo", "LAION text"):
    N, pts = tab[name]
    rho, _ = fit(pts, N, closed_share)
    sl = []
    for nb in (16000, 250):
        K = N / nb
        sl.append((np.log(closed_share(K * 1.05, rho, r)) - np.log(closed_share(K / 1.05, rho, r))) / (-2 * np.log(1.05)))
    print("  %-11s rho^2 = %.3f, local exponent %.2f at K = N/16000 and %.2f at K = N/250" % (name, rho * rho, sl[0], sl[1]))
