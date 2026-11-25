# p08 toy 3 [model]: the bill of a query in bytes touched, with routing explicit, for flat cells, flat cells under a
# level of stored centres, and composed prefix cells. The rows are the measured law rows = C b^u N^v of chapter 6,
# 6.11 (recall 0.95, k=10, fitted on 62k to 1.2M rows and cells of 62 to 16,000 rows), CARRIED beyond its range in
# N (to 1e9) and in cell size (to 31 rows); +-0.1 in v is a factor 2 at 1e9. The gain of a composed system below the
# parents is (b0/b)^(u*kap), kap the share of the free cells' log gain it keeps (kap=1: the law itself).
#   taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 cost.py
import math, sys
ROW = float(sys.argv[1]) if len(sys.argv) > 1 else 18.5
# ROW: cost of one row read, in bytes of centre scored. 18.5 = the bytes of a first-level row (key, 16 B level, norm
# codes). 50 = calibrated to time: the leaves study has routing at 14 to 34% of a query at 9.65M rows, 4,823 centres,
# n = 512, which with this law puts a row read at 40 to 60 centre bytes (it reads further levels and vectors too).
MID = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0   # a stored level over the parents scores this many times
#                       fewer centres (6.19: 3.6 to 10) at up to 5% more rows; MID = 1 is no such level
MIDROWS = 1.05 if MID > 1 else 1.0
B0MAX = 8000          # composed stages refine a parent at most 256-fold (two stages of 16)
KEYB = 2.0            # bytes charged for forming one composed cell key (a table entry and an add)
KT = 32               # coordinates of a codeword in the group's basis
OPEN = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
# OPEN: parents opened per parent's worth of rows the flat order reads. First set to 1.7 (chapter 6, 6.23); the
# small-cells gate's first table (yahoo, 31-row nested cells, T1b) has 24 to 35 parents opened where the flat order
# reads 6.5, so 3.7 to 5.3; the default is now 5. Pass 1.7 as the third argument for the first version.
fits = {              # name: (n, u, v, anchor rows at (N, b))   recall 0.95, k = 10, replay A
    "glove": (100, 0.41, 0.52, 98086, 1183514, 1000),
    "yahoo": (384, 0.62, 0.29, 18235, 677305, 1000),
    "LAION text": (512, 0.54, 0.39, 38978, 1000448, 1000),
}
COPEN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
# COPEN: the cost of opening a cluster, in row reads, charged per cluster read (flat) or per parent opened (composed).
# The gate's harness on glove (small-cells NOTEBOOK, 00:05): a row read 0.022 to 0.031 us, a cluster opened on the
# index path 8.1 us (about 300 rows), a cluster read directly 0.44 us (about 16 rows). Default 0 = the first version.
def rows(f, N, b):
    n, u, v, r0, N0, b0 = f
    return r0 * (b / b0) ** u * (N / N0) ** v
def today_b(N): return 2000 if N <= 2e6 else 4000 if N <= 8e6 else 8000
def flat(f, N, b): return f[0] * N / b + ROW * rows(f, N, b) * (1 + COPEN / b)
def flat_mid(f, N, b): return f[0] * N / b / MID + ROW * MIDROWS * rows(f, N, b) * (1 + COPEN / b)
def composed(f, N, b0, b, kap, G_touched=30):
    n, u = f[0], f[1]
    F = b0 / b
    par_rows = MIDROWS * rows(f, N, b0)
    keys = F * OPEN * par_rows / b0
    r = par_rows / F ** (u * kap)
    return n * N / b0 / MID + G_touched * F * KT + KEYB * keys + ROW * r + ROW * COPEN * OPEN * par_rows / b0, r, keys
def argmin(fun, grid):
    return min(((fun(b), b) for b in grid))
grid = [31 * 2 ** (i / 4) for i in range(0, 45)]      # 31 .. 64,000
for name, f in fits.items():
    n, u, v = f[0], f[1], f[2]
    print(f"\n{name}: n={n}, u={u}, v={v}; ROW={ROW}: a centre costs {n / ROW:.0f} row reads")
    print("   N    | today's rule: b, MB (routing share) | best flat: b, MB (routing share) | flat + stored mid level: b, MB | composed 31-row cells in parents b0, kap=1 / 0.6 / 0.4: b0, MB | gain over best flat at kap .6")
    prev = None
    for N in (1e6, 1e7, 1e8, 1e9):
        bt = today_b(N); ct = flat(f, N, bt)
        cf, bf = argmin(lambda b: flat(f, N, b), grid)
        cm, bm = argmin(lambda b: flat_mid(f, N, b), grid)
        out = []
        for kap in (1.0, 0.6, 0.4):
            cc, b0 = argmin(lambda b0: composed(f, N, b0, 31, kap)[0], [g for g in grid if 250 <= g <= B0MAX])
            out.append((cc, b0))
        print(f" {N:7.0e} | {bt:5d}, {ct / 1e6:8.2f} ({n * N / bt / ct:.2f}) | {bf:6.0f}, {cf / 1e6:8.2f} ({n * N / bf / cf:.2f}) | {bm:6.0f}, {cm / 1e6:8.2f} | "
              + " / ".join(f"{b0:5.0f}, {cc / 1e6:7.2f}" for cc, b0 in out) + f" | x{cf / out[1][0]:.2f} (x{cm / out[1][0]:.2f} over flat+mid; x{ct / out[1][0]:.2f} over today)")
        cur = (ct, cf, cm, out[1][0])
        if prev: print("          local exponents in N (today, best flat, flat+mid, composed kap .6): " + ", ".join(f"{math.log10(a / b):.2f}" for a, b in zip(cur, prev)))
        prev = cur
    # stored description, bytes a row
    print(f"   stored cell descriptions, bytes a row: exact centres at 2,000 / 125 / 31 rows: {n / 2000:.2f} / {n / 125:.1f} / {n / 31:.1f};"
          f" composed: n/b0 + per-parent offsets 2F/b0 = {n / 2000 + 2 * 64 / 2000:.2f} at b0 = 2,000, plus codebooks G F kt = {64 * 64 * KT / 1e6:.2f} MB at G = 64 whatever N")
print("\nhot memory at n = 512, bytes (first-level rows at 18.5 B against exact centres of 31-row cells at n/31 B a row):")
for N in (1e6, 1e8, 1e9):
    print(f"  N={N:.0e}: first level {ROW * N / 1e9:.2f} GB; centres of 31-row cells {512 / 31 * N / 1e9:.2f} GB; of 2,000-row parents {512 / 2000 * N / 1e9:.3f} GB; scoring every 31-row centre flat = {512 / 31 * N / 1e6:.0f} MB a query")
