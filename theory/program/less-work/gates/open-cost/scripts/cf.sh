#!/bin/bash
# cf.sh : the counterfactual of Part 2's "size of the prize". The reader run with its cost constants cl_us (a cluster
# opened) and grp_us (a group set up) set to 0 ("zero") or halved ("half") in the index's compute-constants.txt (the
# original kept as compute-constants.orig and restored after each run, and at the start of this script), so that its
# path choice follows the cheaper fixed costs; anatomy.py measures what it then does (rows, vectors, phases).
# Run: nohup scripts/cf.sh > out/cf.log 2>&1 &   (core 1, one thread; touches out/cf.done at the end)
H=/home/user/liminal/theory/program/less-work/gates/open-cost
W=/home/user/liminal-data/work/open-cost
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
for d in $W/idx/*/; do [ -f $d/compute-constants.orig ] && cp -p $d/compute-constants.orig $d/compute-constants.txt; done
run() {  # variant idx data kind psis
  local v=$1 I=$W/idx/$2 o=$H/out/cf_$1_$2_$4.json
  [ -f $o ] && grep -q '"recall": 0.9[6-9]' $o && return
  [ -f $I/compute-constants.orig ] || cp -p $I/compute-constants.txt $I/compute-constants.orig
  python3 - $I/compute-constants.orig $I/compute-constants.txt $v <<'PY'
import sys
src, dst, v = sys.argv[1:]
f = {"zero": 0.0, "half": 0.5}[v]
out = []
for l in open(src):
    k = l.split("=", 1)[0]
    if k in ("cl_us", "grp_us"):
        l = f"{k}={float(l.split('=', 1)[1]) * f}\n"
    out.append(l)
open(dst, "w").write("".join(out))
PY
  taskset -c 1 $W/venv/bin/python3 $H/scripts/anatomy.py $I $3 $4 $o --psis $5 --reps 2 --prof-nq 500 2>&1 | grep -v "^\["
  cp -p $I/compute-constants.orig $I/compute-constants.txt
}
for v in zero half; do
  run $v glove_pc2000_s0 glove item 3.5,4,4.5,5
  run $v glove_pc1000_s0 glove item 3.5,4,4.5,5
  run $v laion_pc2000_s0 laion text 4,4.5,5,5.5,6
  run $v laion_pc1000_s0 laion text 4,4.5,5,5.5,6
  run $v laion_pc2000_s0 laion image 3.5,4,4.5,5
  run $v laion_pc1000_s0 laion image 3.5,4,4.5,5
done
touch $H/out/cf.done
echo cf done
