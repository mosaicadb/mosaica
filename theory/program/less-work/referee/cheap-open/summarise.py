#!/usr/bin/env python3
"""Summarise the harness's jsonl (cheap.rs): python3 summarise.py OUT.jsonl [OUT2.jsonl ...]

One record per (query, cluster). Prints, per file:
  - the worst |computed - ideal| / bound of the table sums, today's and the proposal's (soundness);
  - the steps and the table-error bounds, proposal over today;
  - each level's relative change of a row's half-width (rows entering the level today), pooled over pairs;
  - rows entering each level and rows taken in, today / proposal, exact and approximate (psi) cascades.
"""
import json, sys
import numpy as np

def pooled(recs, key, l, sub=None):
    """Pool per-pair summaries: weighted mean, the largest p99 and the largest max."""
    n = 0; s = 0.0; p99 = -np.inf; mx = -np.inf; p50 = []
    for r in recs:
        d = r[key][l]
        if sub is not None:
            d = d[sub]
        if d.get('n', 0) == 0:
            continue
        n += d['n']; s += d['mean'] * d['n']; p99 = max(p99, d['p99']); mx = max(mx, d['max']); p50.append(d['p50'])
    if n == 0:
        return None
    return dict(n=n, mean=s / n, med_p50=float(np.median(p50)), max_p99=p99, max=mx)

def fmt(d):
    if d is None:
        return 'no rows'
    return f"n={d['n']:>8d} mean={d['mean']:+.2e} median-of-medians={d['med_p50']:+.2e} worst p99={d['max_p99']:+.2e} max={d['max']:+.2e}"

for path in sys.argv[1:]:
    recs = [json.loads(x) for x in open(path)]
    nl = len(recs[0]['enter']) - 1
    ndl = len(recs[0]['dc'])
    print(f"==== {path}: {len(recs)} (query, cluster) pairs, {len(set(r['qi'] for r in recs))} queries, levels {ndl} + {nl - ndl}")
    A = lambda k: np.array([r[k] for r in recs], dtype=float)
    print(f"  alpha: median {np.median(A('alr')):.3f}, range [{A('alr').min():.3f}, {A('alr').max():.3f}]; violations of the library's own intervals in verify mode: {int(A('viol').sum())}")
    print("  soundness, worst |computed - ideal| / bound over all rows and pairs (must be <= 1):")
    for k, name in [('rs_c', 'det, integer step, today'), ('rs_g', 'det, integer step, proposal (B exact, f32)'), ('rs_gt', 'det, proposal with B from the stored centre tables, bound WITHOUT |alpha| err_m'), ('rs_gt2', 'det, the same, bound with |alpha| err_m'),
                    ('rf_c', 'float steps per (level, part), today'), ('rf_g', 'float steps per (level, part), proposal'), ('rr_c', 'randomised blocks, cumulative, today (library accumulators)'), ('rr_g', 'randomised blocks, cumulative, proposal')]:
        a = A(k)
        print(f"    {name:82s} " + ' '.join(f"{x:.3f}" for x in a.max(axis=0)))
    if 'dchk' in recs[0]:
        d = A('dchk').sum(axis=0)
        print(f"  the proposal's integer rule (library thresholds and margins, group Theta): decisions in {d[0]:.0f}, out {d[1]:.0f}; not implied by the real certificate: in {d[2]:.0f}, out {d[3]:.0f}; decisions within 1e-3 of the half-width of the certificate's edge: {d[4]:.0f}")
    sg, sc = A('sigma_g'), A('sigma_c')
    r = sg / sc
    print(f"  integer step, group / cluster: median {np.median(r):.3f}, p1 {np.quantile(r, .01):.3f}, p99 {np.quantile(r, .99):.3f}, max {r.max():.3f}")
    print(f"  accumulators under the group step: largest Theta {A('max_theta_g').max():.0f}, largest qsum {A('qsum_g').max():.0f} (limit {256 * 8128})")
    dc, dg = A('dc'), A('dg')
    for l in range(ndl):
        r = dg[:, l] / dc[:, l]
        print(f"  det level {l}: table-error bound proposal / today: median {np.median(r):.3f}, p99 {np.quantile(r, .99):.3f}, max {r.max():.3f}; level width psi_l: median {np.median(A('ddial')[:, l]):.3f}, p1 {np.quantile(A('ddial')[:, l], .01):.3f}")
    for l in range(ndl, nl):
        ec = np.array([r['ej'][l - ndl]['c'] for r in recs]); eg = np.array([r['ej'][l - ndl]['g'] for r in recs])
        with np.errstate(divide='ignore', invalid='ignore'):
            rr = np.where(ec > 0, eg / ec, np.nan)
        dm = recs[0]['ej'][l - ndl]['dmx']
        print(f"  rand level {l}: block table-error bound proposal / today, by block: median " + ' '.join(f"{x:.3f}" for x in np.nanmedian(rr, axis=0)) + "; max " + ' '.join(f"{x:.3f}" for x in np.nanmax(rr, axis=0)) + f"; kappa rounding dmx {['%.4f' % x for x in dm]}")
    print("  relative change of a row's half-width, proposal / today - 1 (rows entering the level in today's exact cascade):")
    for l in range(nl):
        print(f"    level {l}: {fmt(pooled(recs, 'wrel', l))}")
    print("  the same on the out side of approximate k-NN (rows entering in today's approximate cascade):")
    for l in range(nl):
        print(f"    level {l}: {fmt(pooled(recs, 'wrel_out', l))}")
    print("  shares of today's half-width (exact cascade rows):")
    for l in range(nl):
        if l < ndl:
            print(f"    level {l}: table error today {fmt(pooled(recs, 'share', l, 'today'))}")
            print(f"    level {l}: table error prop. {fmt(pooled(recs, 'share', l, 'prop'))}")
        else:
            for k in ['tab_today', 'tab_prop', 'dk_today', 'dk_prop', 'rel_blocks_kept']:
                print(f"    level {l}: {k:16s} {fmt(pooled(recs, 'share', l, k))}")
    # columns of 'enter' and 'taken': today exact, one scalar exact, today approx, one scalar approx, per part exact, per part approx
    E = np.array([r['enter'] for r in recs], dtype=float).sum(axis=0)
    T = np.array([r['taken'] for r in recs], dtype=float).sum(axis=0)
    print("  rows entering each level, summed over pairs (last line: rows left for their stored vectors); ratios to today:")
    print("    level   exact today   per part  (ratio)   one scalar (ratio)    approx today   per part  (ratio)   one scalar (ratio)")
    for l in range(nl + 1):
        e = E[l]
        print(f"    {l:5d} {e[0]:13.0f} {e[4]:10.0f} ({e[4] / max(e[0], 1):.5f}) {e[1]:10.0f} ({e[1] / max(e[0], 1):.5f}) {e[2]:14.0f} {e[5]:10.0f} ({e[5] / max(e[2], 1):.5f}) {e[3]:10.0f} ({e[3] / max(e[2], 1):.5f})")
    t = T.sum(axis=0)
    print(f"  rows taken in (lower bound >= t), summed over levels: exact today {t[0]:.0f}, per part {t[4]:.0f}, one scalar {t[1]:.0f}; approx today {t[2]:.0f}, per part {t[5]:.0f}, one scalar {t[3]:.0f}")
    bad = [r for r in recs if max(r['rs_gt']) > 1]
    print(f"  pairs with a row outside the interval of RESULTS 4.3 as listed (B from the stored centre tables, no |alpha| err_m): {len(bad)} of {len(recs)}; worst ratio {max(max(r['rs_gt']) for r in recs):.2f}")
    # the pairs that differ at all
    d = sum(1 for r in recs if any(e[0] != e[4] or e[2] != e[5] for e in r['enter']))
    print(f"  pairs whose cascades differ anywhere, per part against today: {d} of {len(recs)}")
