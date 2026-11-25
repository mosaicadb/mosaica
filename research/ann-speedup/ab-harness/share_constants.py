# Give index copy DST the measured constants of index copy SRC, so that a build opening DST plans exactly as SRC's
# build does (same Measured => same path choices; an exact refactor must then give bit-identical approximate answers).
# The cache file is keyed by machine, ISA, library fingerprint, index shape AND the vectors file's path, so SRC's file
# cannot be copied as is: DST's own key line is kept and SRC's 13 values written under it. DST must have been opened
# once by its build (so that its compute-constants.txt, with its key, exists). The previous DST file is saved as
# compute-constants.txt.own (restore with --restore). The marker compute-constants.core3.txt (ab.sh) is removed, so
# that ab.sh re-times DST's own constants next time.
# usage: python3 share_constants.py SRC_INDEX_DIR DST_INDEX_DIR      |      python3 share_constants.py --restore DST
import os
import shutil
import sys

if sys.argv[1] == "--restore":
    d = sys.argv[2]
    shutil.move(os.path.join(d, "compute-constants.txt.own"), os.path.join(d, "compute-constants.txt"))
    print(f"restored {d}/compute-constants.txt")
    sys.exit(0)
src, dst = (os.path.join(x, "compute-constants.txt") for x in sys.argv[1:3])
if not os.path.exists(dst):
    sys.exit(f"{dst} missing: open {sys.argv[2]} once with its build first")
key = next(l for l in open(dst) if l.startswith("key="))
body = "".join(l for l in open(src) if not l.startswith("key="))
if not os.path.exists(dst + ".own"):
    shutil.copy2(dst, dst + ".own")
with open(dst, "w") as fo:
    fo.write(key + body)
m = os.path.join(sys.argv[2], "compute-constants.core3.txt")
if os.path.exists(m):
    os.remove(m)
print(f"{dst}: SRC's constants under DST's key ({key.strip()[:80]}...)")
