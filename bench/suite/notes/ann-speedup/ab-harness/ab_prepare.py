# Phase 1 of ab.sh, for one arm, run with THAT ARM's python under `taskset -c 0-2` (no timing lock): make the arm's own
# copy of the fit and encode it with the arm's build, so that phase 2 (ab.py, on core 3 under the lock) only maps it.
#   1. IDX missing: `cp -al FIT IDX` (hard links: the fit's large arrays are shared; v2::rebuild writes every file it
#      changes through a new file renamed over it, so the copies never write into each other or into FIT).
#   2. vexact_py.Index(IDX) unpinned: encodes IDX/encoded when it is missing or stale (any library edit changes the
#      library fingerprint, which is part of the saved index's key), else maps it.
#   3. The measured constants (IDX/compute-constants.txt, keyed by machine, ISA, library fingerprint and index) must be
#      timed on core 3, alone: ab.py records each timing it did there as IDX/compute-constants.core3.txt. If the cache
#      present now is not that file (the open above just timed it here on cores 0-2, or the build changed, or
#      --retime), both are removed, so that ab.py times them again under the lock.
# usage: python -I ab_prepare.py FIT IDX [--retime]
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time

ap = argparse.ArgumentParser()
ap.add_argument("fit")
ap.add_argument("idx")
ap.add_argument("--retime", action="store_true", help="drop this arm's cached constants: ab.py times them again")
a = ap.parse_args()

if not os.path.exists(os.path.join(a.fit, "meta.json")):
    sys.exit(f"no fit at {a.fit}")
# a copy of another fit (the fit was replaced since): made again
xs = lambda d: os.path.join(d, "Xs.npy")
if os.path.exists(xs(a.idx)) and os.stat(xs(a.idx)).st_ino != os.stat(xs(a.fit)).st_ino:
    print(f"[prepare] {a.idx}: a copy of another fit than {a.fit}: removed", flush=True)
    shutil.rmtree(a.idx)
if not os.path.exists(os.path.join(a.idx, "meta.json")):
    shutil.rmtree(a.idx, ignore_errors=True)
    os.makedirs(os.path.dirname(a.idx), exist_ok=True)
    subprocess.run(["cp", "-al", a.fit, a.idx], check=True)
    print(f"[prepare] {a.idx}: hard-linked copy of {a.fit}", flush=True)

# the open logs to fd 2 (Rust eprintln): captured into IDX/../<arm>.open.log and summarised
log = a.idx.rstrip("/") + ".open.log"
fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
saved = os.dup(2)
os.dup2(fd, 2)
t = time.time()
try:
    import vexact_py
    ix = vexact_py.Index(a.idx)
    info = f"clusters {ix.clusters}, n {ix.n}, dim {ix.dim}"
finally:
    os.dup2(saved, 2)
    os.close(fd)
dt = time.time() - t
text = open(log).read()
encoded = "[build2]" in text and "opened it instead" not in text
print(f"[prepare] {a.idx}: {'ENCODED' if encoded else 'opened'} in {dt:.1f} s ({info}); log {log}", flush=True)
for line in text.splitlines():
    if "[build2]" in line and ("saved" in line.lower() or "encoded" in line.lower() or "s in all" in line):
        print("   ", line[:200])
del ix

F = os.path.join(a.idx, "compute-constants.txt")
M = os.path.join(a.idx, "compute-constants.core3.txt")
same = os.path.exists(F) and os.path.exists(M) and open(F).read() == open(M).read()
if a.retime or not same:
    for p in (F, M):
        if os.path.exists(p):
            os.remove(p)
    print(f"[prepare] {a.idx}: constants will be timed on core 3 by ab.py", flush=True)
else:
    print(f"[prepare] {a.idx}: constants timed on core 3 earlier, still valid for this build: kept", flush=True)
