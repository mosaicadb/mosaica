#!/bin/bash
# ablate_share.sh IDX DATA KIND OUT PSIS : the switch with only the group's sharing (and the kept direct reads): the
# switched set's timed constants (prow_us, pkcl_us, pkcut_row_us) replaced by today's (row_us, kcl_us, kcut_row_us) in
# the index's compute-constants.txt (the original kept as compute-constants.orig and restored at the end), then
# sanity.py. The cache key is unchanged, so the index reads the edited constants instead of timing them.
set -e
I=$1; H=$(dirname $(readlink -f $0))
cp -p $I/compute-constants.txt $I/compute-constants.orig
trap 'cp -p $I/compute-constants.orig $I/compute-constants.txt' EXIT
python3 - $I/compute-constants.orig $I/compute-constants.txt <<'PY'
import sys
src, dst = sys.argv[1:]
kv = dict(l.rstrip("\n").split("=", 1) for l in open(src) if "=" in l and not l.startswith("key="))
key = [l for l in open(src) if l.startswith("key=")][0]
for s in ("1", "4", "16", "64"):
    kv[f"prow_us_{s}"] = kv[f"row_us_{s}"]
    kv[f"pkcut_row_us_{s}"] = kv[f"kcut_row_us_{s}"]
kv["pkcl_us"] = kv["kcl_us"]
open(dst, "w").write(key + "".join(f"{k}={v}\n" for k, v in kv.items()))
PY
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 /home/user/liminal-data/venv/item3/bin/python -I $H/sanity.py $I $2 $3 $4 --psis $5
