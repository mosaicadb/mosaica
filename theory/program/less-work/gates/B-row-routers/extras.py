"""Gate B extras: the pair statistics (item 3), list storage (item 6) and the steering rule of sim_planted.py (item 7).

usage: extras.py pairs NAME KIND        pair statistics and D4's coherence statistics, pc 2000 seed 0
       extras.py storage NAME           foreign clusters named by a random row's J nearest rows; bytes a row
       extras.py steer NAME KIND        sim_planted.py's steering rule on the real partitions (3 seeds, pc 2000)
Reads the prep outputs and the engine's work directory (/home/user/liminal-data/work/gateB/NAME); idealised reader.
Writes out/extras_<what>_<NAME>[_<KIND>].json.
"""
import json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import routers_test as rt

PREP = "/home/user/liminal-data/prep"
WORK = "/home/user/liminal-data/work/gateB"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
k = 10


def load(name):
    X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    return rt.Corpus(X, 1.5)


def part(name, pc, s):
    z = np.load(f"{PREP}/{name}/part_pc{pc}_s{s}.npz")
    return rt.Partition(z["C"], z["assign"], f"pc{pc}_s{s}")


def nbrs(name, corpus):
    nb = rt.Neighbours(corpus, 32, f"{PREP}/{name}/nbr.npz")
    c = f"{WORK}/{name}/nbr_cache.npz"
    if os.path.exists(c):
        nb.nb.update(rt.Neighbours(corpus, 32, c).nb)
    nb.path = None
    return nb


def pairs(name, kind, nq=1000, ncap=200):
    corpus = load(name)
    Q = np.load(f"{PREP}/{name}/q_{kind}.npy")[:nq]
    tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    ids, sc = tr["ids"][:nq, :k], tr["scores"][:nq, :k]
    tau = sc[:, k - 1]
    pc_mean, least, cap = [], [], []
    for i in range(nq):
        A = corpus.rows(ids[i])
        G = A @ A.T
        pc_mean.append((G.sum() - np.trace(G)) / (k * (k - 1)))
        least.append(G[0, 1:].min())          # ids sorted by score: row 0 is the top 1
    rng = np.random.default_rng(0)
    capq = rng.choice(nq, ncap, replace=False)
    for i in capq:
        x = corpus.rows(ids[i, :1])[0]
        cnt = 0
        for a in range(0, corpus.N, corpus.crow):
            cnt += int((corpus.chunk(a, min(corpus.N, a + corpus.crow)) @ x >= least[i]).sum())
        cap.append(cnt)
    nb = nbrs(name, corpus)
    p = part(name, 2000, 0)
    own10, inans32 = [], []
    rho = []
    for i in range(nq):
        for x in ids[i]:
            l = nb.nb.get(int(x))
            if l is not None:
                own10.append(np.mean(p.assign[l[:10]] == p.assign[x]))
        al = set(ids[i].tolist())
        l = nb.nb.get(int(ids[i, 0]))
        if l is not None:
            inans32.append(len(al & set(l[:32].tolist())) / (k - 1))
    # rho_c(q, x): x the best answer row, c the other clusters of the footprint (200 queries)
    for i in capq:
        x = corpus.rows(ids[i, :1])[0]
        cx = p.assign[ids[i, 0]]
        for c in set(p.assign[ids[i]].tolist()) - {int(cx)}:
            R = corpus.rows(p.perm[p.start[c]:p.start[c + 1]])
            a, b = R @ Q[i], R @ x
            rho.append(np.corrcoef(a, b)[0, 1])
    res = dict(name=name, kind=kind, queries=nq, tau_k=float(tau.mean()), tau_k_sq=float((tau ** 2).mean()),
               answer_pair_cos=float(np.mean(pc_mean)),
               least_cos_top1=float(np.median(least)), least_cos_top1_p10=float(np.quantile(least, 0.1)),
               cap_rows_median=float(np.median(cap)), cap_share_median=float(np.median(cap) / corpus.N),
               own_cluster_share_nn10_pc2000=float(np.mean(own10)),
               top1_list32_holds_other_answers=float(np.mean(inans32)),
               rho_mean=float(np.mean(rho)) if rho else None, rho_p10=float(np.quantile(rho, 0.1)) if rho else None,
               rho_p90=float(np.quantile(rho, 0.9)) if rho else None, rho_pairs=len(rho))
    print(json.dumps(res, indent=1))
    json.dump(res, open(f"{OUT}/extras_pairs_{name}_{kind}.json", "w"), indent=1)


def storage(name, nrows=2000):
    corpus = load(name)
    rng = np.random.default_rng(1)
    rows = rng.choice(corpus.N, nrows, replace=False)
    nb = rt.Neighbours(corpus, 32)
    t = time.time()
    nb.compute(rows)
    sec_row = (time.time() - t) / nrows
    res = dict(name=name, N=corpus.N, n=corpus.n, rows_sampled=nrows, exact_list_seconds_per_row_1core=sec_row,
               exact_graph_core_hours_est=sec_row * corpus.N / 3600, by_pc={})
    for pc in (1000, 2000, 4000, 8000):
        p = part(name, pc, 0)
        idb = 2 if p.K <= 65536 else 3
        d = {}
        for J in (8, 16, 32):
            f = []
            for r in rows:
                cl = p.assign[nb.nb[int(r)][:J]]
                f.append(len(set(cl[cl != p.assign[r]].tolist())))
            f = np.array(f)
            # stored as: a 1-byte entry count, then per foreign cluster an id (16 bits) and a count (J <= 16: 4 bits,
            # J = 32: 5 bits -> rounded to 3 bytes an entry with the count); E = 2 keeps the two most-named
            per_entry = idb + 1
            d[J] = dict(foreign_clusters_mean=float(f.mean()), empty_share=float((f == 0).mean()),
                        bytes_all=float(1 + per_entry * f.mean()),
                        bytes_E2=float(1 + per_entry * np.minimum(f, 2).mean()),
                        bytes_ids_only_packed=float(np.ceil(np.log2(p.K)) * f.mean() / 8 + 1))
        res["by_pc"][pc] = d
    print(json.dumps(res, indent=1))
    json.dump(res, open(f"{OUT}/extras_storage_{name}.json", "w"), indent=1)


def steer(name, kind, pc=2000, seeds=(0, 1, 2), j0=2, weights=(0.0, 0.5, 1.0, 2.0), nq=1000):
    """sim_planted.py's rule: read j0 clusters by the static key, take the best row found, re-rank the unread
    clusters by standardised static key + w * standardised (mu_c(x) + 3 sigma_c(x)) with x that row."""
    corpus = load(name)
    tr = np.load(f"{WORK}/{name}/{kind}_truth.npz")["ids"][:nq, :k]
    out = {}
    for s in seeds:
        p = part(name, pc, s)
        mu, sd, tid, tsc = rt.load_scored(f"{WORK}/{name}", kind, p)
        mu = np.asarray(mu[:nq], np.float64); sd = np.asarray(sd[:nq], np.float64)
        Nc = np.zeros((nq, p.K), np.int32)
        for i in range(nq):
            np.add.at(Nc[i], p.assign[tr[i]], 1)
        cvs = {w: rt.Curve(p.K) for w in weights}
        cv3 = rt.Curve(p.K)
        for i in range(nq):
            base = mu[i] + 3 * sd[i]
            o0 = np.argsort(-base)
            first = o0[:j0]
            cand = tid[i, first].ravel(); cs = tsc[i, first].ravel()
            xb = int(cand[np.argmax(cs)])
            x = corpus.rows([xb])[0]
            sx = np.concatenate([corpus.chunk(a, min(corpus.N, a + corpus.crow)) @ x
                                 for a in range(0, corpus.N, corpus.crow)])
            m2 = np.bincount(p.assign, weights=sx, minlength=p.K) / p.n_c
            v2 = np.bincount(p.assign, weights=sx.astype(np.float64) ** 2, minlength=p.K) / p.n_c
            k2 = m2 + 3 * np.sqrt(np.maximum(v2 - m2 * m2, 1e-12))
            k1 = (base - base.mean()) / base.std(); k2 = (k2 - k2.mean()) / k2.std()
            for w in weights:
                key = k1 + w * k2
                key[first] = np.inf
                od = np.argsort(-key, kind="stable")
                cvs[w].add(np.cumsum(Nc[i][od]) / k, np.cumsum(p.n_c[od]), np.zeros(p.K))
        out[s] = {str(w): {str(t): cvs[w].at(t) for t in (0.9, 0.95, 0.99)} for w in weights}
        print(name, kind, "seed", s, {w: round(out[s][str(w)]["0.95"]["rows"]) for w in weights}, flush=True)
    json.dump(out, open(f"{OUT}/extras_steer_{name}_{kind}.json", "w"), indent=1, default=float)


def localrecall(name, nrows=500, pc=2000):
    """Recall of the local lists (row's P nearest clusters only) against exact lists, and cluster-level agreement."""
    corpus = load(name)
    nb = nbrs(name, corpus)
    rng = np.random.default_rng(2)
    rows = rng.choice(np.array(sorted(nb.nb)), nrows, replace=False)
    p = part(name, pc, 0)
    res = {}
    for P in (2, 4, 8):
        loc = rt.Neighbours(corpus, 32)
        t = time.time(); loc.compute_local(rows, p, P); sec = (time.time() - t) / nrows
        r32, cl8, cl32 = [], [], []
        for r in rows:
            e, l = nb.nb[int(r)], loc.nb[int(r)]
            r32.append(len(set(e.tolist()) & set(l.tolist())) / 32)
            for J, acc in ((8, cl8), (32, cl32)):
                fe = set(p.assign[e[:J]].tolist()) - {int(p.assign[r])}
                fl = set(p.assign[l[:J]].tolist()) - {int(p.assign[r])}
                if fe:
                    acc.append(len(fe & fl) / len(fe))
        res[P] = dict(recall_at_32=float(np.mean(r32)), named_cluster_recall_J8=float(np.mean(cl8)),
                      named_cluster_recall_J32=float(np.mean(cl32)), seconds_per_row=sec)
    print(name, json.dumps(res, indent=1))
    json.dump(res, open(f"{OUT}/extras_localrecall_{name}.json", "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "localrecall":
        localrecall(sys.argv[2]); sys.exit()
    what = sys.argv[1]
    if what == "pairs":
        pairs(sys.argv[2], sys.argv[3])
    elif what == "storage":
        storage(sys.argv[2])
    elif what == "steer":
        steer(sys.argv[2], sys.argv[3])
