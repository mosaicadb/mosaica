#!/usr/bin/env python3
"""The report's tables from the harness's jsonl: python3 tables.py OUTDIR  (reads OUTDIR/{index}_{set}.jsonl)."""
import json, sys, os
import numpy as np

SETS = [('laion_pc1000_s0', 'text', 'LAION, OOD (text prompts)'), ('laion_pc1000_s0', 'image', 'LAION, image queries (held out)'),
        ('glove_pc2000_s0', 'item', 'glove, item queries (held out)'),
        ('laion_pc1000_s0', 'row', 'LAION, corpus rows as queries'), ('glove_pc2000_s0', 'row', 'glove, corpus rows as queries'),
        ('laion_pc1000_s0', 'centre', 'LAION, a centre\'s direction'), ('glove_pc2000_s0', 'centre', 'glove, a centre\'s direction'),
        ('laion_pc1000_s0', 'adv3', 'LAION, constructed (det. coordinates projected out)'), ('glove_pc2000_s0', 'adv3', 'glove, constructed')]

def load(d, ix, k):
    p = os.path.join(d, f'{ix}_{k}.jsonl')
    return [json.loads(x) for x in open(p)] if os.path.exists(p) else None

def pool(recs, key, l, sub=None):
    n = 0; s = 0.0; mx = -np.inf
    for r in recs:
        d = r[key][l]
        if sub is not None:
            d = d[sub]
        if d.get('n', 0) == 0:
            continue
        n += d['n']; s += d['mean'] * d['n']; mx = max(mx, d['max'])
    return (s / n, mx) if n else (float('nan'), float('nan'))

d = sys.argv[1]
data = [(ix, k, name, load(d, ix, k)) for ix, k, name in SETS]
data = [x for x in data if x[3]]

print("**Table R1. Soundness of the table sums: worst |computed − ideal| / bound over every row (≤ 1 is sound).**\n")
print("| query set | pairs; rows × levels checked | today, integer step | proposal, integer step (C2, C4) | as listed in §4.3 (centre part from the stored tables, no \\|α\\|·err_m) | pairs with a row outside, as listed | today, per-part steps (all levels) | proposal, per-part steps |")
print("|---|---|---|---|---|---|---|---|")
for ix, k, name, R in data:
    A = lambda key: np.array([r[key] for r in R], dtype=float)
    nl = len(R[0]['enter']) - 1
    rows = sum(r['nc'] for r in R) * nl
    bad = sum(1 for r in R if max(r['rs_gt']) > 1)
    print(f"| {name} | {len(R):,}; {rows:,} | {A('rs_c').max():.2f} | {A('rs_g').max():.2f} | {A('rs_gt').max():,.2f} | {bad:,} | {A('rf_c').max():.2f} | {A('rf_g').max():.2f} |")

print("\n**Table R2. The proposal's integer rule (the library's `int_thresholds` and `rtab` on the group's Θ and ϖ̂) against the real certificate.**\n")
print("| query set | decisions in | decisions out | not implied (in / out) | decisions within 10⁻³·hh of the certificate's edge |")
print("|---|---|---|---|---|")
for ix, k, name, R in data:
    dd = np.array([r['dchk'] for r in R], dtype=float).sum(axis=0)
    print(f"| {name} | {dd[0]:,.0f} | {dd[1]:,.0f} | {dd[2]:.0f} / {dd[3]:.0f} | {dd[4]:,.0f} |")

print("\n**Table R3. Steps and table-error bounds, proposal over today (per (query, cluster) pair).**\n")
print("| query set | α: median (range) | integer step σᵍ/σ: median, p99, max | δᵍ/δ at each det level: median (max) | block bound eᵍ_j/e_j at the last level: median (max) over blocks | largest Σ of largest entries (limit 2,080,768) |")
print("|---|---|---|---|---|---|")
for ix, k, name, R in data:
    A = lambda key: np.array([r[key] for r in R], dtype=float)
    r = A('sigma_g') / A('sigma_c')
    dc, dg = A('dc'), A('dg')
    ndl = dc.shape[1]
    dr = '; '.join(f"{np.median(dg[:, l] / dc[:, l]):.2f} ({(dg[:, l] / dc[:, l]).max():.2f})" for l in range(ndl))
    ec = np.array([x['ej'][-1]['c'] for x in R]); eg = np.array([x['ej'][-1]['g'] for x in R])
    with np.errstate(divide='ignore', invalid='ignore'):
        rr = np.where(ec > 0, eg / ec, np.nan)
    print(f"| {name} | {np.median(A('alr')):.2f} ({A('alr').min():.2f} to {A('alr').max():.2f}) | {np.median(r):.2f}, {np.quantile(r, .99):.2f}, {r.max():,.2f} | {dr} | {np.nanmedian(rr):.2f} ({np.nanmax(rr):.3f}) | {A('qsum_g').max():,.0f} |")

print("\n**Table R4. A row's half-width, proposal / today − 1, in per cent, over the rows entering each level in today's exact cascade: mean (largest row). First line of each set: a scalar per part; second: one scalar a row and level.**\n")
print("| query set | form | " + " | ".join(f"level {l}" for l in range(6)) + " |")
print("|---|---|" + "---|" * 6)
for ix, k, name, R in data:
    nl = len(R[0]['enter']) - 1; ndl = len(R[0]['dc'])
    a = []; b = []
    for l in range(6):
        if l >= nl:
            a.append('–'); b.append('–'); continue
        m1, x1 = pool(R, 'wrel', l)
        if l < ndl:
            m2, x2 = m1, x1
        else:
            m2, x2 = pool(R, 'share', l, 'rel_blocks_kept')
        a.append(f"{100 * m2:+.4f} ({100 * x2:+.3f})"); b.append(f"{100 * m1:+.4f} ({100 * x1:+.3f})")
    print(f"| {name} | per part | " + " | ".join(a) + " |")
    print(f"| | one scalar | " + " | ".join(b) + " |")

print("\n**Table R5. Shares of today's half-width (mean over the rows entering each level, exact cascade): the table-error term, and at randomised levels the κ-rounding term, today → one-scalar proposal.**\n")
print("| query set | " + " | ".join(f"level {l}" for l in range(6)) + " |")
print("|---|" + "---|" * 6)
for ix, k, name, R in data:
    nl = len(R[0]['enter']) - 1; ndl = len(R[0]['dc'])
    c = []
    for l in range(6):
        if l >= nl:
            c.append('–'); continue
        if l < ndl:
            c.append(f"table {pool(R, 'share', l, 'today')[0]:.1e} → {pool(R, 'share', l, 'prop')[0]:.1e}")
        else:
            c.append(f"table {pool(R, 'share', l, 'tab_today')[0]:.1e} → {pool(R, 'share', l, 'tab_prop')[0]:.1e}; κ {pool(R, 'share', l, 'dk_today')[0]:.1e} → {pool(R, 'share', l, 'dk_prop')[0]:.1e}")
    print(f"| {name} | " + " | ".join(c) + " |")

print("\n**Table R6. Rows entering the levels, summed over the pairs, in cascades simulated at the true k-th best score: today's count, then the ratio to it of the per-part form and of the one-scalar form. 'Levels' gives the range of the ratio over the levels after the first; 'vectors' the rows left for their stored vectors. Exact cascade (certified widths) and approximate cascade (level width at ψ = 4.5, randomised dial min(1, ψ/c_ℓ)).**\n")
print("| query set | candidates | exact: rows entering the last level today | exact, levels: per part; one scalar | exact, vectors: today; per part; one scalar | approx., levels: per part; one scalar | approx., vectors: today; per part; one scalar |")
print("|---|---|---|---|---|---|---|")
for ix, k, name, R in data:
    E = np.array([r['enter'] for r in R], dtype=float).sum(axis=0)
    nl = E.shape[0] - 1
    def rng(a, b):
        r = [E[l][a] / max(E[l][b], 1) for l in range(1, nl)]
        return f"{min(r):.4f} to {max(r):.4f}"
    print(f"| {name} | {E[0][0]:,.0f} | {E[nl - 1][0]:,.0f} | {rng(4, 0)}; {rng(1, 0)} | {E[nl][0]:,.0f}; {E[nl][4] / max(E[nl][0], 1):.4f}; {E[nl][1] / max(E[nl][0], 1):.4f} | {rng(5, 2)}; {rng(3, 2)} | {E[nl][2]:,.0f}; {E[nl][5] / max(E[nl][2], 1):.4f}; {E[nl][3] / max(E[nl][2], 1):.4f} |")
