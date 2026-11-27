# Per-cell ratios of the three hand-over runs (results/e2e2_ho_*.csv): time per run and its median, bytes, code bytes
# (bytes less 1,536 per full read) and full reads, against the index as built (H32).
# usage: python3 -I summarise.py RESULTS_DIR
import csv, sys, statistics as st
D = sys.argv[1]
runs = {'ho_1': {'a': 'H32', 'b': 'H24', 'c': 'H16'}, 'ho_2': {'a': 'H32', 'b': 'H24', 'c': 'H16'}, 'ho_3': {'a': 'H16', 'b': 'H24', 'c': 'H32'}}
T, B, F = {}, {}, {}
for r, m in runs.items():
    for x in csv.DictReader(open(f'{D}/e2e2_{r}.csv')):
        k = (m[x['variant']], x['class'], float(x['answer_frac']))
        T.setdefault(k, []).append(float(x['median_of_runs_ms']))
        B[k], F[k] = float(x['bytes_read_per_item']), float(x['full_reads_per_item'])
for cls in ['item', 'text']:
    for f in [0.0001, 0.001, 0.01, 0.1, 0.5, 0.75]:
        a = T[('H32', cls, f)]
        out = [f"{cls} {f:g}: H32 {st.median(a):.2f} ms"]
        for v in ['H24', 'H16']:
            rt = [y / x for x, y in zip(a, T[(v, cls, f)])]
            cb = (B[(v, cls, f)] - 1536 * F[(v, cls, f)]) / (B[('H32', cls, f)] - 1536 * F[('H32', cls, f)])
            out.append(f"{v}: time {' '.join('%.3f' % x for x in rt)} (median {st.median(rt):.3f}), bytes {B[(v, cls, f)] / B[('H32', cls, f)]:.3f}, code {cb:.3f}")
        print(' | '.join(out))
