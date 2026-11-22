# Summarise ab.py outputs of A/B runs where nothing changed (A and B the same build): how far from 1.00 the ratios land.
# Per run: the 20 time-to-recall cells (5 filters x 0.8/0.9/0.95/0.99), their geometric means (all; 0.9/0.95/0.99 as
# the programme's target), min/max, and the paired per-query geomean. Pooled: the spread (sd of log ratio, and the
# 2.5/97.5% range) of a single cell per target, and of the per-filter paired geomean.
# usage: python3 noise_summary.py RUN.txt [RUN2.txt ...]
import math
import re
import sys
from collections import defaultdict

cells = defaultdict(list)   # target -> [ratio]
pairs = []
print(f"{'run':<44} {'gm all':>7} {'gm .9+':>7} {'min':>6} {'max':>6} {'paired':>7}")
for path in sys.argv[1:]:
    run = []
    pall = float("nan")
    for line in open(path):
        if "time to recall (A / B ms, B/A)" in line:
            for t, r in re.findall(r"(0\.\d+): [\d.]+ / [\d.]+ ms x([\d.]+)", line):
                cells[t].append(float(r))
                run.append((t, float(r)))
        m = re.search(r"paired geomean over psi ([\d.]+)", line)
        if m:
            pairs.append(float(m.group(1)))
        m = re.search(r"paired per-query geomean over all \(filter, psi\) ([\d.]+)", line)
        if m:
            pall = float(m.group(1))
    gm = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else float("nan")
    rs = [r for _, r in run]
    hi = [r for t, r in run if t != "0.8"]
    print(f"{path.split('/')[-1]:<44} {gm(rs):7.3f} {gm(hi):7.3f} {min(rs):6.3f} {max(rs):6.3f} {pall:7.3f}")


def spread(xs):
    ls = sorted(math.log(x) for x in xs)
    n = len(ls)
    mu = sum(ls) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in ls) / max(1, n - 1))
    q = lambda p: math.exp(ls[min(n - 1, max(0, round(p * (n - 1))))])
    return sd, q(0.025), q(0.975), n


print("\npooled over runs and filters: one cell's ratio")
for t in sorted(cells):
    sd, lo, hi, n = spread(cells[t])
    print(f"  recall {t}: sd(log) {sd:.3f} (~ +-{100 * (math.exp(2 * sd) - 1):.0f}% at 2 sd); range {lo:.3f}..{hi:.3f} ({n} cells)")
allc = [r for v in cells.values() for r in v]
sd, lo, hi, n = spread(allc)
print(f"  all targets: sd(log) {sd:.3f}; range {lo:.3f}..{hi:.3f} ({n} cells)")
hic = [r for t, v in cells.items() if t != "0.8" for r in v]
sd15 = spread(hic)[0]
print(f"  geomean of 15 cells (0.9/0.95/0.99 x 5 filters), if cells were independent: sd(log) ~ {sd15 / math.sqrt(15):.3f}"
      f" (~ +-{100 * (math.exp(2 * sd15 / math.sqrt(15)) - 1):.1f}% at 2 sd)")
if pairs:
    sd, lo, hi, n = spread(pairs)
    print(f"per-filter paired geomean (over psi and queries): sd(log) {sd:.3f}; range {lo:.3f}..{hi:.3f} ({n})")
