# How much do the measured constants (adaptive::Measured, timed at open when not cached) vary between timings on the
# timing core? Re-times them N times on IDX (its cache files are backed up and restored), prints each constant's
# min / median / max and max/min, and the exact planner's rule. Run under the lock on core 3.
# usage: flock LOCK taskset -c 3 VENV/bin/python -I constants_noise.py IDX [N]
import os, shutil, sys
import numpy as np
import vexact_py
idx, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8
F = os.path.join(idx, "compute-constants.txt")
bak = F + ".noise-bak"
if os.path.exists(F):
    shutil.copy2(F, bak)
rows = []
devnull = os.open(os.devnull, os.O_WRONLY)
saved = os.dup(2)
try:
    for i in range(n):
        if os.path.exists(F):
            os.remove(F)
        os.dup2(devnull, 2)
        ix = vexact_py.Index(idx, core=3)
        os.dup2(saved, 2)
        rows.append(ix.measured_costs)
        del ix
finally:
    os.dup2(saved, 2)
    if os.path.exists(bak):
        shutil.move(bak, F)
    elif os.path.exists(F):
        os.remove(F)
print(f"{idx}: {n} timings on core 3")
for k in rows[0]:
    v = [r[k] for r in rows]
    if isinstance(v[0], float):
        a = np.array(v)
        print(f"  {k:<14} min {a.min():8.4g}  median {np.median(a):8.4g}  max {a.max():8.4g}  max/min {a.max() / a.min():5.2f}")
    else:
        print(f"  {k:<14} {v}")
