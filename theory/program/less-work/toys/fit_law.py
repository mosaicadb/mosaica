# Fit the one-parameter form  share(K; r) = Phibar(rho*a_K - z_r*sqrt(1-rho^2)),  a_K = Phibar^{-1}(1/K)
# to the table of chapter 6, section 6.11 (rows read to recall 0.95 at k = 10, replay A).
import math
import numpy as np

def Phibar(x):
    return 0.5 * math.erfc(x / math.sqrt(2.0))

def Phibar_inv(p):
    lo, hi = -12.0, 12.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if Phibar(mid) > p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

def share(K, rho, r):
    a = Phibar_inv(1.0 / K)
    z = Phibar_inv(1.0 - r)
    return Phibar(rho * a - z * math.sqrt(1.0 - rho * rho))

tab = {
    "glove N":      (1183514, [(250, 51054), (1000, 98086), (4000, 173545), (16000, 278369)]),
    "glove N/16":   (73969,   [(250, 13130), (1000, 22598)]),
    "yahoo N":      (677305,  [(250, 7543), (1000, 18235), (4000, 41637), (16000, 96938)]),
    "yahoo N/16":   (42331,   [(250, 3655), (1000, 8010)]),
    "LAION text N": (1000448, [(250, 18052), (1000, 38978), (4000, 78395), (16000, 175216)]),
    "LAION N/16":   (62528,   [(250, 6423), (1000, 13621)]),
    "sift N":       (1000000, [(250, 13278), (1000, 23193), (4000, 45632), (16000, 94975)]),
    "sift N/16":    (62500,   [(250, 3884), (1000, 7003)]),
}
r = 0.95
print("one-parameter fit at recall 0.95 (least squares on log share)")
fits = {}
for name, (N, pts) in tab.items():
    best = None
    for rho in np.linspace(0.30, 0.995, 1391):
        err = 0.0
        for nbar, rows in pts:
            K = N / nbar
            err += (math.log(share(K, rho, r)) - math.log(rows / N)) ** 2
        if best is None or err < best[0]:
            best = (err, rho)
    err, rho = best
    fits[name] = rho
    line = []
    for nbar, rows in pts:
        K = N / nbar
        line.append("K=%5.0f meas %.4f pred %.4f (x%.2f)" % (K, rows / N, share(K, rho, r), share(K, rho, r) / (rows / N)))
    print("%-13s rho=%.3f rms log err=%.3f | " % (name, rho, math.sqrt(err / len(pts))) + "; ".join(line))

# predicted local exponent u = -d ln share / d ln K over the fitted K range, at other recalls
print()
print("predicted exponent u (log-log slope of share on K between K=N/16000 and K=N/250) with rho fitted at 0.95")
meas_u = {"glove N": (0.47, 0.41, 0.29), "yahoo N": (0.69, 0.62, 0.47), "LAION text N": (0.62, 0.54, 0.40), "sift N": (0.50, 0.45, 0.39)}
for name in ["glove N", "yahoo N", "LAION text N", "sift N"]:
    N = tab[name][0]
    rho = fits[name]
    out = []
    for rr in (0.9, 0.95, 0.99):
        K1, K2 = N / 16000.0, N / 250.0
        u = -(math.log(share(K2, rho, rr)) - math.log(share(K1, rho, rr))) / (math.log(K2) - math.log(K1))
        out.append(u)
    print("%-13s rho=%.3f rho^2=%.3f  u pred (0.9, 0.95, 0.99) = %.2f %.2f %.2f   measured u = %.2f %.2f %.2f" % ((name, rho, rho * rho) + tuple(out) + meas_u[name]))
