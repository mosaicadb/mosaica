import os
# other.py: the other datasets' counts (counts_other.sh, diag.py logs): rows touched, stored vectors and median ms of
# plain 2,000-row clusters (p2k) and phase 3's leaves in 8,000-row parents (lf) at recall 0.9 and 0.95, log-linear in
# psi; the rows ratio lf / p2k (the nesting penalty at F = 4) and the time ratio it predicts against the measured one.
import math, re, sys

L = (os.path.expanduser("~") + "/code/liminal-leaves-env/logs/other-{}-{}.log")


def pts(ds, arm):
    out = []
    for line in open(L.format(ds, arm)):
        m = re.match(r"psi ([\d.]+): recall ([\d.]+) .*touched ([\d.]+) full_reads ([\d.]+) .*ms\(median\) ([\d.]+)", line)
        if m:
            out.append(tuple(float(x) for x in m.groups()))
    return out


def at(p, t, i):
    for a, b in zip(p, p[1:]):
        if a[1] < t <= b[1]:
            w = (t - a[1]) / (b[1] - a[1])
            return math.exp(math.log(a[i]) + w * (math.log(b[i]) - math.log(a[i])))
    return None


print("| dataset | recall | p2k rows / stored / ms | lf rows / stored / ms | rows ratio | stored ratio | time ratio |")
print("|---|---|---|---|---|---|---|")
for ds in sys.argv[1:]:
    try:
        a, b = pts(ds, "p2k"), pts(ds, "lf")
    except FileNotFoundError:
        continue
    for t in (0.9, 0.95):
        va = [at(a, t, i) for i in (2, 3, 4)]
        vb = [at(b, t, i) for i in (2, 3, 4)]
        if None in va or None in vb:
            print(f"| {ds} | {t} | - | - | - | - | - |")
            continue
        print(f"| {ds} | {t} | {va[0]:,.0f} / {va[1]:,.0f} / {va[2]:.3f} | {vb[0]:,.0f} / {vb[1]:,.0f} / {vb[2]:.3f} | "
              f"{vb[0] / va[0]:.2f} | {vb[1] / va[1]:.2f} | {vb[2] / va[2]:.2f} |")
