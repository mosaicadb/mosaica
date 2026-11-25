# Referee check R3: does leaving the answers out over-correct for a b-bit description of a cell?
# The gate's measurement 4 codes each nested sub-centre's offset from its parent's mean with a product quantiser
# (random rotation, b/8 sub-vectors, 256 codewords each, fitted on all offsets). The coded mean is the mean of ALL the
# cell's rows, so it keeps a part of the memory of the query's answers. Here the same codes are compared with the code
# of the leave-out mean (the cell's mean without the query's own answers, re-encoded with the same codebooks): the gap
# is the memory a b-bit code keeps. Also a 4-bit variant (b/4 sub-vectors of 16 codewords: the per-query table costs
# 16 n multiply-adds, not 256 n).
# For each code the lazy two-stage reader of the gate's measurement 1 is also run with the CODED keys (parents keyed
# mu_p + psi_p sigma_p, a parent's sub-centres scored when its key leads the queue, cells read in decreasing coded key):
# rows, parents opened and sub-centre keys formed at recall 0.9, the inputs a bill needs and the gate took from the
# exact-key reader.
# IDEALISED READER, as the gate's.   python3 r3_codedmemory.py <name> <kind> [sizes]   (nested cells, seed 0)
import sys, json
import numpy as np
from rcommon import *

name, kind = sys.argv[1], sys.argv[2]; seed = 0
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); N, n = mm.shape
Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32); nq = len(Q); ks = kind_slice(name, kind)
tr = np.load(f"{PREP}/{name}/truth_q_{kind}.npz"); T = tr["ids"][:, :K_ANS]; SC = tr["scores"][:, :K_ANS].astype(np.float64)
Ap = np.load(f"{GATE}/{name}/acc_flat_pc2000_s{seed}.npz"); Mp = Ap["m"].astype(np.float32)
mup = Ap["mu"][ks].astype(np.float64); sigp = Ap["sig"][ks].astype(np.float64); K1 = len(Mp)
SIZES_ = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [31, 125]


def lazy(ks_, nc, Nc, par, nsub, r=0.9):
    """best over psi_p of (rows, parents opened, keys formed) for the lazy best-first reader"""
    best = None
    for pp in (2, 3, 4, 6):
        kap = mup + pp * sigp
        eff = np.minimum(ks_, kap[:, par])
        order = np.lexsort((-ks_, -eff), axis=1)
        rows = np.concatenate([[0], np.cumsum(nc[order], 1).mean(0)])
        rec = np.concatenate([[0], np.cumsum(np.take_along_axis(Nc, order, 1), 1).mean(0) / K_ANS])
        rw, cr = at(rows, rec, r)
        if np.isnan(rw):
            continue
        m = max(int(np.ceil(cr)), 1)
        cut = np.take_along_axis(eff, order[:, m - 1:m], 1)
        opened = kap >= cut
        po = opened.sum(1).mean(); kf = (opened * nsub[None, :]).sum(1).mean()
        if best is None or rw + kf < best[0] + best[2]:
            best = (rw, po, kf, pp)
    return best
XA = np.asarray(mm[np.sort(np.unique(T))]); ida = np.sort(np.unique(T)); pos = {int(i): p for p, i in enumerate(ida)}
Rr = np.linalg.qr(np.random.default_rng(3).standard_normal((n, n)))[0].astype(np.float32)
res = {}
for size in SIZES_:
    A = np.load(f"{GATE}/{name}/acc_nest_pc{size}_s{seed}.npz")
    nc, par, m = A["nc"], A["parent"].astype(np.int64), A["m"].astype(np.float32)
    mu = A["mu"][ks].astype(np.float64)
    sub = np.load(f"{GATE}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    S = len(nc); w = nc / N
    Nc = neighbour_counts(sub, T, S)
    L = sub[T]
    mu2 = leaveout_mu(mu.astype(np.float32), nc, sub, T, SC).astype(np.float64)
    O = m - Mp[par]; Or = O @ Rr
    d = mu - mup[:, par]; vb = (d ** 2) @ w
    tie = 1e-9 * np.arange(S)[None, :]
    nsub = np.bincount(par, minlength=K1).astype(np.float64)
    lz = lazy(mu, nc, Nc, par, nsub)
    print(f"\nlazy reader, exact keys (mu), {size} rows: rows {lz[0]:,.0f}, parents opened {lz[1]:.1f}, keys formed {lz[2]:,.0f} (psi_p {lz[3]})")
    lz = lazy(mu2, nc, Nc, par, nsub)
    print(f"lazy reader, leave-out exact keys, {size} rows: rows {lz[0]:,.0f}, parents opened {lz[1]:.1f}, keys formed {lz[2]:,.0f} (psi_p {lz[3]})")
    rp = {r: rows_at(mup[:, par] - tie, nc, Nc, r)[0] for r in (0.9, 0.95)}
    rx = {r: rows_at(mu, nc, Nc, r)[0] for r in (0.9, 0.95)}
    rl = {r: rows_at(mu2, nc, Nc, r)[0] for r in (0.9, 0.95)}
    # leave-out mean vectors of the answer-holding cells, per query
    hq, hc = np.nonzero(Nc > 0)
    lo_vec = np.zeros((len(hq), n), np.float32); ok = np.ones(len(hq), bool)
    for t, (q, c) in enumerate(zip(hq, hc)):
        ids = T[q][L[q] == c]
        s_ = XA[[pos[int(i)] for i in ids]].sum(0)
        if nc[c] - len(ids) <= 0:
            ok[t] = False; continue
        lo_vec[t] = (nc[c] * m[c] - s_) / (nc[c] - len(ids))
    Olo = (lo_vec - Mp[par[hc]]) @ Rr
    mem_exact = float(((mu - mu2)[hq, hc][ok]).mean())
    rows_ = []
    print(f"\n## {name} {kind}, nested cells of {size} rows: parents' order {rp[0.9]:,.0f} rows at recall 0.9; exact mean"
          f" {rx[0.9]:,.0f}; leave-out exact mean {rl[0.9]:,.0f}")
    print("| code | bits | relative error of q.o (energy) | rows 0.9: code of the mean | rows 0.9: code of the leave-out mean | ratio |"
          " share of the exact mean's memory shift kept | log gain kept, ref. exact / ref. leave-out | rows 0.95: both |")
    print("|---|---|---|---|---|---|---|---|---|")
    for words, bits_list in ((256, (32, 64, 128, 256)), (16, (64, 128, 256))):
        per = 8 if words == 256 else 4
        for b in bits_list:
            M = b // per
            parts = np.array_split(np.arange(n), M)
            rng = np.random.default_rng(31 + seed)
            Ohr = np.zeros_like(Or); Olh = np.zeros_like(Olo)
            for p in parts:
                C = ekmeans(Or[:, p], min(words, S // 2), rng, 15)
                Ohr[:, p] = C[nearest(Or[:, p], C)]
                Olh[:, p] = C[nearest(Olo[:, p], C)]
            Oh = Ohr @ Rr.T
            key = (Q @ (Mp[par] + Oh).T).astype(np.float64)
            E = (Q @ (O - Oh).T).astype(np.float64)
            rho = float(((E ** 2) @ w).mean() / vb.mean())
            key_lo = key.copy()
            vals = np.einsum("tn,tn->t", Q[hq], Mp[par[hc]] + Olh @ Rr.T).astype(np.float64)
            vals[~ok] = -1.0
            key_lo[hq, hc] = vals
            mem_code = float(((key - key_lo)[hq, hc][ok]).mean())
            r9 = rows_at(key - tie, nc, Nc, 0.9)[0]; r9l = rows_at(key_lo - tie, nc, Nc, 0.9)[0]
            r95 = rows_at(key - tie, nc, Nc, 0.95)[0]; r95l = rows_at(key_lo - tie, nc, Nc, 0.95)[0]
            kept_x = np.log(rp[0.9] / r9) / np.log(rp[0.9] / rx[0.9]); kept_l = np.log(rp[0.9] / r9l) / np.log(rp[0.9] / rl[0.9])
            lz = lazy(key - tie, nc, Nc, par, nsub) if b >= 128 else (np.nan,) * 4
            rows_.append(dict(words=words, bits=b, rho=rho, rows_code=r9, rows_code_leaveout=r9l, mem_kept=mem_code / mem_exact,
                              kept_ref_exact=float(kept_x), kept_ref_leaveout=float(kept_l), rows95=r95, rows95_lo=r95l,
                              lazy_rows=lz[0], lazy_parents=lz[1], lazy_keys=lz[2], lazy_psi_p=lz[3]))
            print(f"| {words} words a sub-vector | {b} | {rho:.2f} | {r9:,.0f} | {r9l:,.0f} | {r9l / r9:.2f} | {mem_code / mem_exact:.2f} |"
                  f" {kept_x:.2f} / {kept_l:.2f} | {r95:,.0f} / {r95l:,.0f} |"
                  + (f"  lazy: rows {lz[0]:,.0f}, parents {lz[1]:.1f}, keys {lz[2]:,.0f}" if b >= 128 else ""))
            del key, key_lo, E
            log(size, words, b)
    res[size] = dict(rows_parents=rp[0.9], rows_exact=rx[0.9], rows_leaveout=rl[0.9], codes=rows_)
    del mu, mu2, d, Nc, A
json.dump(res, open(f"{OUT}/r3_{name}_{kind}.json", "w"), indent=1)
