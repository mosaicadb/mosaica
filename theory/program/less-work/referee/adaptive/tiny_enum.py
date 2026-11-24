"""Referee's exact enumerations on tiny instances (no sampling of outcomes; every expectation is a finite sum).

A. Identity (6.3) of chapter 6 and Proposition 0.1 of proposal 05.
   K clusters of 2 rows, k answers, unit costs, budget of B probes. A law is a finite list of score configurations
   with probabilities. Every deterministic adaptive policy is enumerated. Checked for every policy:
       k E[Rec] = E sum_{c in V} E[N_c | X_-c]                         (the identity, claimed for ANY law)
   and for the best policy, against the two ceilings
       E max_{|V| <= B} sum_{c in V} E[N_c | X_-c]                     (law-free)
       E max_{|V| <= B} sum_{c in V} n_c Fbar_c(tau_-c)                (Theorem 6.4.2's, which needs M1)
   under (i) product laws, clusters independent, and (ii) dependent laws.

B. The referee's block theorem (R-T1): leaves in blocks of h, blocks independent given what the reader is told.
   Per block the best adaptive rule at a price is found by exhaustive dynamic programming and compared with
   (P_g - price)+ ; then, over a population of blocks, the adaptive frontier is compared with the block-knapsack
   floor and with the static optimum divided by h.

C. Proposition 3.1 (the footprint floor) against the exact least E|V| of a reader told every N_c.
"""
import itertools
import numpy as np

rng = np.random.default_rng(5)


# ---------------------------------------------------------------------------------------------------------------
def part_a(K=3, B=2, k=2, n_laws=200):
    rows = 2
    worst_id = 0.0
    out = {}
    for kind in ("product", "dependent"):
        viol_m1 = 0          # laws whose best adaptive policy beats Theorem 6.4.2's ceiling
        viol_free = 0        # laws whose best adaptive policy beats the law-free ceiling (must be 0)
        viol_step = 0        # laws with some x_-c where E[N_c | X_-c] > n_c Fbar_c(tau_-c)
        gain = []
        for _ in range(n_laws):
            if kind == "product":
                per = [[rng.permutation(100)[:rows] + rng.random(rows) for _ in range(3)] for _ in range(K)]
                pp = [rng.dirichlet(np.ones(3)) for _ in range(K)]
                confs, probs = [], []
                for idx in itertools.product(range(3), repeat=K):
                    confs.append(np.array([per[c][idx[c]] for c in range(K)]))
                    probs.append(np.prod([pp[c][idx[c]] for c in range(K)]))
            else:
                S = 8
                confs = [np.array([rng.permutation(100)[:rows] + rng.random(rows) for _ in range(K)]) for _ in range(S)]
                # clusters 0 and 1 are made near-copies in half the configurations (Proposition 0.1 (3), ties broken)
                for s in range(0, S, 2):
                    confs[s][1] = confs[s][0] - 1e-3
                probs = list(rng.dirichlet(np.ones(S)))
            confs = np.array(confs)                      # (S, K, rows)
            probs = np.array(probs)
            S = len(probs)
            flat = confs.reshape(S, -1)
            kth = np.sort(flat, axis=1)[:, -k]
            Nc = (confs >= kth[:, None, None]).sum(2)    # (S, K)

            def key(s, c):                               # what a probe of c shows
                return tuple(np.round(confs[s, c], 9))

            def key_others(s, c):
                return tuple(np.round(np.delete(confs[s], c, axis=0).ravel(), 9))

            # G_c(x_-c) = E[N_c | X_-c] and the M1 bound n_c Fbar_c(tau_-c)
            G = np.zeros((S, K))
            M1 = np.zeros((S, K))
            for c in range(K):
                groups = {}
                for s in range(S):
                    groups.setdefault(key_others(s, c), []).append(s)
                for g in groups.values():
                    g = np.array(g)
                    G[g, c] = (probs[g] * Nc[g, c]).sum() / probs[g].sum()
                for s in range(S):
                    oth = np.delete(confs[s], c, axis=0).ravel()
                    tau_minus = np.sort(oth)[-k]
                    # Fbar_c: the mean survival function of the rows of c under the marginal law of c
                    M1[s, c] = sum(probs[t] * (confs[t, c] >= tau_minus).sum() for t in range(S))
            if (G > M1 + 1e-9).any():
                viol_step += 1
            # all deterministic adaptive policies with B = 2 probes: first c1, then c2 as a function of what c1 showed
            best = 0.0
            for c1 in range(K):
                obs = {}
                for s in range(S):
                    obs.setdefault(key(s, c1), []).append(s)
                obs = list(obs.values())
                others = [c for c in range(K) if c != c1]
                for choice in itertools.product(others, repeat=len(obs)):
                    lhs = rhs = 0.0
                    for g, c2 in zip(obs, choice):
                        g = np.array(g)
                        lhs += (probs[g] * (Nc[g, c1] + Nc[g, c2])).sum()
                        rhs += (probs[g] * (G[g, c1] + G[g, c2])).sum()
                    worst_id = max(worst_id, abs(lhs - rhs))
                    best = max(best, lhs)
            top_free = (probs * np.sort(G, axis=1)[:, -B:].sum(1)).sum()
            top_m1 = (probs * np.sort(M1, axis=1)[:, -B:].sum(1)).sum()
            viol_free += best > top_free + 1e-9
            viol_m1 += best > top_m1 + 1e-9
            gain.append(best / top_m1)
        out[kind] = (n_laws, viol_step, viol_m1, viol_free, max(gain))
    print("A. identity (6.3) and the two ceilings; K = %d clusters of 2 rows, k = %d, budget %d probes" % (K, k, B))
    print(f"   largest |k E Rec - E sum G_c(X_-c)| over every policy of every law: {worst_id:.2e}")
    for kind, (n, vs, vm, vf, g) in out.items():
        print(f"   {kind:9s} laws {n}: E[N_c | X_-c] > n_c Fbar_c(tau_-c) somewhere in {vs}; best adaptive policy above "
              f"Theorem 6.4.2's ceiling in {vm}; above the law-free ceiling in {vf}; "
              f"largest (best adaptive)/(6.4.2 ceiling) {g:.3f}")


# ---------------------------------------------------------------------------------------------------------------
def block_value(pmf, vals, lam):
    """Best adaptive rule on one block at price lam. pmf over joint leaf values (tuples in vals), target iff value == 2.
    Returns (value, expected reads, expected targets found), by exhaustive dynamic programming on what has been read."""
    h = len(vals[0])
    memo = {}

    def rec(seen):                                   # seen: tuple of (leaf, value)
        if seen in memo:
            return memo[seen]
        mask = np.array([all(v[i] == x for i, x in seen) for v in vals])
        w = pmf * mask
        tot = w.sum()
        best = (0.0, 0.0, 0.0)
        read = {i for i, _ in seen}
        for i in range(h):
            if i in read:
                continue
            val = cost = found = 0.0
            for x in (0, 1, 2):
                wx = (w * np.array([v[i] == x for v in vals])).sum()
                if wx == 0:
                    continue
                px = wx / tot
                sub = rec(tuple(sorted(seen + ((i, x),))))
                val += px * ((x == 2) - lam + sub[0])
                cost += px * (1 + sub[1])
                found += px * ((x == 2) + sub[2])
            if val > best[0] + 1e-15:
                best = (val, cost, found)
        memo[seen] = best
        return best

    return rec(())


def part_b(h=2, n_inst=40, blocks=24):
    vals = list(itertools.product((0, 1, 2), repeat=h))
    worst_block = -1.0
    worst_floor = np.inf
    worst_h = np.inf
    best_gain = 0.0
    for inst in range(n_inst):
        pmfs = []
        for _ in range(blocks):
            style = rng.integers(3)
            if style == 0:                            # arbitrary dependence
                p = rng.dirichlet(np.ones(len(vals)) * 0.3)
            elif style == 1:                          # a hidden block level: values rise together
                lev = rng.dirichlet(np.ones(3))
                base = [rng.dirichlet(np.ones(3) * 0.5 + 3 * np.eye(3)[z]) for z in range(3)]
                p = np.array([sum(lev[z] * np.prod([base[z][x] for x in v]) for z in range(3)) for v in vals])
            else:                                     # duplicates: all leaves equal
                q = rng.dirichlet(np.ones(3) * 0.5)
                p = np.array([q[v[0]] if len(set(v)) == 1 else 0.0 for v in vals])
            pmfs.append(p / p.sum())
        pi = np.array([[sum(p[j] for j, v in enumerate(vals) if v[i] == 2) for i in range(h)] for p in pmfs])
        Pg = pi.sum(1)
        tot = Pg.sum()
        lams = np.unique(np.concatenate([np.logspace(-3, 0, 60), pi.ravel(), Pg, h * pi.ravel()]))
        lams = lams[lams > 1e-9]
        fa, ca = [], []
        for lam in lams:
            f = c = 0.0
            for p, P in zip(pmfs, Pg):
                v, cc, ff = block_value(p, vals, lam)
                worst_block = max(worst_block, v - max(P - lam, 0.0))
                f += ff; c += cc
            fa.append(f); ca.append(c)
        fa, ca = np.array(fa), np.array(ca)

        def adaptive_cost(target):                    # lower convex envelope of the Lagrangian points
            return max((target - (fa[j] - lam * ca[j])) / lam for j, lam in enumerate(lams))
            # weak duality: cost >= (target - max_policy(found - lam cost)) / lam, and the points are the maximisers

        def knap(values, target):                     # fractional knapsack with unit costs: least count for a target
            v = np.sort(values)[::-1]
            cs = np.cumsum(v)
            j = int(np.searchsorted(cs, target))
            prev = cs[j - 1] if j else 0.0
            return j + (target - prev) / v[j]

        for r in (0.5, 0.8, 0.9):
            a = adaptive_cost(r * tot)
            fl = knap(Pg, r * tot)
            st = knap(pi.ravel(), r * tot)
            worst_floor = min(worst_floor, a - fl)
            worst_h = min(worst_h, a - st / h)
            best_gain = max(best_gain, st / a)
    print(f"B. block theorem, h = {h}, {n_inst} instances of {blocks} blocks, three recalls each")
    print(f"   largest (best adaptive value of a block) - (P_g - price)+ : {worst_block:+.2e}   (must be <= 0)")
    print(f"   least (adaptive cost) - (block-knapsack floor): {worst_floor:+.4f}   (must be >= 0)")
    print(f"   least (adaptive cost) - (static optimum)/h: {worst_h:+.4f}   (must be >= 0)")
    print(f"   largest (static optimum)/(adaptive cost) seen: {best_gain:.3f}   (at most h = {h})")


def part_b_tight():
    print("   tightness: blocks of h equal leaves, each a target with chance p; static reads r N leaves, the reader "
          "that reads one leaf a block and its mates only on a hit reads r N (1 + (h - 1) p) / h:")
    for h in (2, 3, 8):
        for p in (0.1, 0.001):
            print(f"      h = {h}, p = {p}: static / adaptive = {h / (1 + (h - 1) * p):.3f}")


# ---------------------------------------------------------------------------------------------------------------
def part_c(n_laws=2000):
    worst = np.inf
    arg = None
    for _ in range(n_laws):
        k = int(rng.integers(2, 11))
        K = int(rng.integers(2, 9))
        S = int(rng.integers(1, 6))
        comps = [rng.multinomial(k, rng.dirichlet(np.ones(K) * rng.choice([0.2, 1.0, 5.0]))) for _ in range(S)]
        pr = rng.dirichlet(np.ones(S))
        kap = sum(p * (c * (c - 1)).sum() for p, c in zip(pr, comps)) / (k * (k - 1))
        for r in (0.5, 0.9, 0.99):
            # a reader told every N_c: units are items of value N_c and unit cost; the least mean count is the
            # fractional knapsack over all (configuration, unit) pairs weighted by probability
            items = sorted(((c_, p) for p, c in zip(pr, comps) for c_ in c if c_ > 0), reverse=True)
            need, cost = r * k, 0.0
            for v, p in items:
                take = min(1.0, need / (v * p))
                cost += take * p
                need -= take * v * p
                if need <= 1e-12:
                    break
            floor = r * r * k / (1 + (k - 1) * kap)
            if cost - floor < worst:
                worst, arg = cost - floor, (k, K, r, cost, floor)
    print(f"C. Proposition 3.1 on {n_laws} random laws of (N_c), three recalls each: least (clairvoyant E|V|) - floor = "
          f"{worst:+.4f} at k, K, r, E|V|, floor = {arg}   (must be >= 0)")
    print("   the floor against the truth in two extreme laws: all k rows in one unit: floor r^2, truth r; "
          "k rows in k units: floor r^2 k, truth r k. The floor is loose by 1/r at both ends.")


if __name__ == "__main__":
    part_a()
    part_b(2)
    part_b(3, n_inst=12, blocks=10)
    part_b_tight()
    part_c()
