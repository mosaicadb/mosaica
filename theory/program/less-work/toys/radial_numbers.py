"""Tails of the radial mixture against the measured pooled tails of A2.4; hazards of the measured tails. numpy only."""
import math
import numpy as np

def phibar(z):
    return 0.5 * math.erfc(z / math.sqrt(2))

def mix_tail(cv, t):
    s2 = math.log(1 + cv * cv)
    g, gw = np.polynomial.hermite_e.hermegauss(120)
    gw = gw / gw.sum()
    r = np.exp(-s2 + math.sqrt(s2) * g)   # E r^2 = 1
    return float(sum(w * phibar(t / ri) for w, ri in zip(gw, r)))

print("standardised tail P(z >= x) of the radial mixture (log-normal radius, coefficient of variation cv)")
print("  cv     x=3       x=4       x=5       x=6      rate 3-4  4-5  5-6   mean rate 3-6")
for cv in (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40):
    p = [mix_tail(cv, x) if cv > 0 else phibar(x) for x in (3, 4, 5, 6)]
    r = [math.log(p[i] / p[i + 1]) for i in range(3)]
    print(f"  {cv:4.2f}  " + " ".join(f"{v:9.2e}" for v in p) + "   " + " ".join(f"{v:5.2f}" for v in r) + f"   {math.log(p[0]/p[3])/3:5.2f}")

print("\nmeasured pooled tails (CLAIMS.md A2.4, table T5) and their local decay rates [my arithmetic]")
meas = {"yahoo": (4.5e-3, 6.2e-4, 8.7e-5, 1.2e-5), "LAION text": (2.5e-3, 2.2e-4, 2.0e-5, 2.1e-6),
        "LAION corpus rows": (1.1e-3, 6.6e-5, 5.6e-6, 7.4e-7), "glove": (9.2e-4, 2.5e-5, 1.4e-6, 2.3e-7),
        "normal": (1.3e-3, 3.2e-5, 2.9e-7, 9.9e-10)}
for k, p in meas.items():
    r = [math.log(p[i] / p[i + 1]) for i in range(3)]
    print(f"  {k:18s} " + " ".join(f"{v:5.2f}" for v in r) + f"   mean {math.log(p[0]/p[3])/3:5.2f}")

print("\nshare of a cluster's expected rows above the threshold held by its top fraction f of rows by scale,"
      " normal conditional law, threshold at zeta rms spreads")
print("  zeta  cv     f=0.05  f=0.10  f=0.20  f=0.50")
rng = np.random.default_rng(1)
for zeta in (3.5, 4.5):
    for cv in (0.04, 0.08, 0.15, 0.30):
        s2 = math.log(1 + cv * cv)
        r = np.sort(np.exp(-s2 + math.sqrt(s2) * rng.standard_normal(400000)))[::-1]
        p = np.array([phibar(zeta / x) for x in r[::40]])
        c = np.cumsum(p) / p.sum()
        n = c.size
        print(f"  {zeta:3.1f}  {cv:4.2f}  " + "  ".join(f"{c[int(f*n)-1]:6.2f}" for f in (0.05, 0.10, 0.20, 0.50)))

print("\ncost of a hazard-floor stop: over-prediction exp((chi_true - chi_min)(zeta - u)) and the extra spreads it reads")
for chi_true, chi_min in ((2.36, 1.97), (2.36, 1.8), (2.77, 1.8), (1.97, 1.8)):
    for gap in (1.5, 2.0, 2.5):
        f = math.exp((chi_true - chi_min) * gap)
        print(f"  chi_true {chi_true} chi_min {chi_min} zeta-u {gap}: factor {f:5.2f}, extra height {math.log(f)/chi_true:4.2f} spreads")
