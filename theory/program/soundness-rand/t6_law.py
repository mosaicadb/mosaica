"""T6: the error law (Lemma 3.2.1) on the built encoder, by simulation in the model.

For a block of m positions, a Haar rotation R, a row block w and a query weight Delta fixed independently of R:
y = R w is uniform on its sphere, and R Delta = (Delta . w / |w|^2) y + |P_perp Delta| u' with u' uniform on the unit
sphere of the orthogonal complement of y.  The script samples (y, u') so, runs the built encoder on y (the six scales
LAMS and the choice among them, mod.rs:409-445; nested depths; kappa = |y|^2 / <o, y>), forms the error
e = kappa o - y of each rise, and checks
  (a) identities, to rounding: e . y = 0 and |e| = |y| tan(phi), tan from cos = <o, y> / (|o| |y|);
  (b) the law: z = sqrt(d) <u', e> / |e| against sqrt(d) times one coordinate of a uniform unit vector of R^d,
      d = m - 1, at one-sided levels 1, 2, 2.5 and 3 (4 when d is large), overall, by the scale chosen, and by
      tercile of tan(phi) (the law must not depend on the code).
Usage: python3 t6_law.py <samples> <seed>
"""
import sys
import math
import numpy as np

LAMS = [2.0, 2.3, 2.6, 3.0, 3.5, 4.2]


def tail(d, s):
    """Pr[sqrt(d) U >= s], U one coordinate of a uniform unit vector of R^d (density prop. to (1 - x^2)^((d-3)/2))"""
    x = np.linspace(-1, 1, 2000001)
    f = np.where(np.abs(x) < 1, (1 - x * x).clip(0) ** ((d - 3) / 2), 0.0)
    c = np.cumsum((f[1:] + f[:-1]) / 2)
    tot = c[-1]
    i = int(round((s / math.sqrt(d) + 1) / 2 * 2000000))
    return 1 - c[i - 1] / tot if i > 0 else 1.0


def encode(y, maxd, rises):
    """vectorised rand_choose; rises: list of per-position depth arrays (0 = not coded). Returns codes' values per rise."""
    N, m = y.shape
    yn2 = (y * y).sum(1)
    rms = np.sqrt(yn2 / m)
    best = np.full(N, np.inf)
    vals = [np.zeros((N, m)) for _ in rises]
    lamix = np.zeros(N, int)
    for li, lam in enumerate(LAMS):
        u = y / (lam * rms[:, None])
        half = 2.0 ** (maxd - 1)
        cell = np.clip(np.floor(u * half) + half, 0, 2 * half - 1)
        obj = np.zeros(N)
        vs = []
        for r in rises:
            sh = 2.0 ** (maxd - r)
            cr = np.floor(cell / sh)
            v = np.where(r > 0, (2 * cr + 1) / 2.0 ** r - 1, 0.0)
            dot = (v * y).sum(1)
            cn = (v * v).sum(1)
            obj += np.log(np.maximum(cn * yn2 - dot * dot, 1e-300) / np.maximum(dot * dot, 1e-300))
            vs.append(v)
        take = obj < best
        best = np.where(take, obj, best)
        lamix = np.where(take, li, lamix)
        for k in range(len(rises)):
            vals[k][take] = vs[k][take]
    return vals, lamix


def run(rng, m, rises, N, name):
    d = m - 1
    maxd = np.max(np.array(rises), axis=0).astype(float)
    done = 0
    acc = {}
    ident = [0.0, 0.0]
    levels = [1.0, 2.0, 2.5, 3.0] + ([4.0] if d >= 60 else [])
    while done < N:
        B = min(200000, N - done)
        y = rng.standard_normal((B, m))
        g = rng.standard_normal((B, m))
        yn2 = (y * y).sum(1)
        up = g - ((g * y).sum(1) / yn2)[:, None] * y
        up /= np.sqrt((up * up).sum(1))[:, None]
        vals, lamix = encode(y, maxd, [np.array(r, float) for r in rises])
        for k, v in enumerate(vals):
            dot = (v * y).sum(1)
            cn = (v * v).sum(1)
            kap = yn2 / dot
            e = kap[:, None] * v - y
            en = np.sqrt((e * e).sum(1))
            cos = dot / np.sqrt(cn * yn2)
            tan = np.sqrt(np.maximum(1 - cos * cos, 0)) / cos
            ident[0] = max(ident[0], float(np.max(np.abs((e * y).sum(1)) / (en * np.sqrt(yn2)))))
            ident[1] = max(ident[1], float(np.max(np.abs(en / (np.sqrt(yn2) * tan) - 1))))
            z = math.sqrt(d) * (up * e).sum(1) / en
            ter = np.digitize(tan, np.quantile(tan, [1 / 3, 2 / 3]))
            groups = [('all', np.ones(B, bool))] + [('scale %d' % li, lamix == li) for li in range(6)] + [('tan tercile %d' % t, ter == t) for t in range(3)]
            for gname, msk in groups:
                for s in levels:
                    a = acc.setdefault((k, gname, s), [0, 0, 0])
                    a[0] += int(msk.sum())
                    a[1] += int((z[msk] >= s).sum())
                    a[2] += int((z[msk] <= -s).sum())
        done += B
    print(f"{name}: m = {m}, d = {d}, samples {N}; e.y / (|e||y|) at most {ident[0]:.1e}; | |e| / (|y| tan) - 1 | at most {ident[1]:.1e}")
    worst = 0.0
    nt = 0
    for (k, gname, s), (n, hi, lo) in sorted(acc.items()):
        p = tail(d, s)
        if n * p < 20:
            continue
        for cnt in (hi, lo):
            zs = (cnt - n * p) / math.sqrt(n * p * (1 - p))
            worst = max(worst, abs(zs))
            nt += 1
        if gname == 'all':
            print(f"   rise {k} level {s}: upper {hi / n:.5e} lower {lo / n:.5e} law {p:.5e}  ({(hi - n * p) / math.sqrt(n * p):+.2f}, {(lo - n * p) / math.sqrt(n * p):+.2f} standard errors)")
    print(f"   {nt} frequencies compared (overall, by scale, by tercile of tan); largest deviation {worst:.2f} standard errors")
    return nt, worst


if __name__ == "__main__":
    N = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    tot = []
    tot.append(run(rng, 16, [[1] * 16, [2] * 16, [4] * 16], N, "full rises 1, 2, 4 bits"))
    tot.append(run(rng, 32, [[1] * 16 + [0] * 16, [1] * 32, [3] * 32], N, "sub-bit first rise (16 of 32 positions), then 1 and 3 bits"))
    tot.append(run(rng, 96, [[2] * 96, [4] * 96], N // 4, "block 0 of the index: 2 and 4 bits"))
    n = sum(t[0] for t in tot)
    print(f"total frequencies compared {n}; largest deviation {max(t[1] for t in tot):.2f} standard errors (expected largest of {n} standard normals: about {math.sqrt(2 * math.log(n)):.2f})")
