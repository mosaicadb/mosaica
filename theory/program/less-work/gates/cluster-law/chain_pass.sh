#!/bin/bash
# The passes at 2,000 rows a cluster, three seeds, one dataset at a time.
cd "$(dirname "$0")"
for job in "yahoo 2000 1" "yahoo 2000 2" "glove 2000 0" "glove 2000 1" "glove 2000 2" "laion 2000 0" "laion 2000 1" "laion 2000 2"; do
  set -- $job
  f=/home/user/liminal-data/work/cluster-law/$1/pass_pc$2_s$3.npz
  [ -f $f ] && continue
  taskset -c 0 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 pass.py $1 $2 $3 > /home/user/liminal-data/work/cluster-law/pass_$1_$2_$3.log 2>&1
done
