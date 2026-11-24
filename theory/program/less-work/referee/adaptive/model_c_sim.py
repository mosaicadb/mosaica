"""Referee's simulation of model C (proposal 05, Direction 2) for clumps of h leaves, any h.

Independent of model_c_floor.py: clumps are sampled, the rule is run on them, and nothing is integrated on a grid.
v = 1, U = A + B + eps, targets U >= T with N * Phibar(T) = k, recall a ratio of expectations. With a fixed level the
rule "read the unread leaf of largest posterior chance while that chance exceeds a price" acts on each clump alone, so
the expected cost and the expected targets found are sums over clumps and depend on the parents only through the law
of one clump's h parent values (independent N(0, thA) when a clump's leaves are under distinct parents). The number of
parents K therefore does not enter either expectation.

Targets found are counted by their chance at the moment of the read (the conditional expectation), which removes the
noise of the realised targets and leaves the rule unchanged.

Rules:  static   read leaf i iff p(A_i) > price
        myopic   the rule of Conjecture 2.4 with a price
        scout    as myopic, but the first leaf of a clump is read when its chance exceeds price * kappa (kappa <= 1):
                 a read bought for what it says about the clump; the best kappa of a small set is reported
usage: model_c_sim.py thA thB r h [clumps] [N]
"""
import sys
import numpy as np
from scipy.special import ndtr, ndtri

thA, thB, r, h = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
NCL = int(float(sys.argv[5])) if len(sys.argv) > 5 else 4_000_000
N = float(sys.argv[6]) if len(sys.argv) > 6 else 1e6
k = 10
thE = 1 - thA - thB
T = -ndtri(k / N)
rng = np.random.default_rng(20261124)
CH = max(1, min(NCL, 2_000_000 // h))


def phibar(z):
    return ndtr(-z)


def chunks():
    local = np.random.default_rng(7)
    done = 0
    while done < NCL:
        m = min(CH, NCL - done)
        A = local.normal(size=(m, h)) * np.sqrt(thA)
        B = local.normal(size=m) * np.sqrt(thB)
        E = local.normal(size=(m, h)) * np.sqrt(thE)
        # importance cut: a clump none of whose leaves has a parent above -1 sd is never touched at the prices used
        yield A, B[:, None] + E
        done += m


def run(price, rule, kappa=1.0):
    cost = found = 0.0
    for A, W in chunks():
        m = A.shape[0]
        p0 = phibar((T - A) / np.sqrt(1 - thA))
        if rule == "static":
            sel = p0 > price
            cost += sel.sum(); found += p0[sel].sum()
            continue
        # only the clumps still being read are carried from one step to the next
        A_, W_ = A, W
        unread = np.ones((m, h), dtype=bool)
        sumW = np.zeros(m)
        for step in range(h):
            var = thB * thE / (step * thB + thE)
            mean = thB * sumW / (step * thB + thE)
            post = phibar((T - A_ - mean[:, None]) / np.sqrt(thE + var))
            post = np.where(unread, post, -1.0)
            j = post.argmax(1)
            best = post[np.arange(len(j)), j]
            go = best > price * (kappa if step == 0 else 1.0)
            if not go.any():
                break
            cost += go.sum(); found += best[go].sum()
            idx = np.where(go)[0]
            unread[idx, j[idx]] = False
            sumW[idx] += W_[idx, j[idx]]
            A_, W_, unread, sumW = A_[idx], W_[idx], unread[idx], sumW[idx]
    scale = (N / h) / NCL
    return cost * scale, found * scale


def at_recall(rule, kappa=1.0):
    lo, hi = np.log(1e-12), 0.0
    for _ in range(24):
        mid = 0.5 * (lo + hi)
        if run(np.exp(mid), rule, kappa)[1] > r * k:
            lo = mid
        else:
            hi = mid
    c1, f1 = run(np.exp(lo), rule, kappa)
    c2, f2 = run(np.exp(hi), rule, kappa)
    t = (r * k - f2) / (f1 - f2) if f1 > f2 else 0.0
    return c2 + t * (c1 - c2)


tot = sum(phibar((T - A) / np.sqrt(1 - thA)).sum() for A, _ in chunks()) * (N / h) / NCL
st = at_recall("static")
my = at_recall("myopic")
sc = min((at_recall("scout", kp), kp) for kp in (0.3, 0.03))
print(f"thA {thA} thB {thB} r {r} h {h:4d} N {N:.0e} clumps sampled {NCL:.1e} (expected targets {tot:.3f}, should be {k}): "
      f"static {st:10,.0f}  myopic {my:10,.0f}  scout {sc[0]:10,.0f} (kappa {sc[1]})  "
      f"static/myopic {st / my:6.3f}  static/scout {st / sc[0]:6.3f}  bound h = {h}")
