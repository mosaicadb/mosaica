#!/bin/bash
# today_shards.sh NAME KIND : today2.py's three shards, one single-thread process each on cores 0, 1 and 2 (run it
# through /home/user/liminal-data/heavy: one heavy command, three threads in all), then the merge.
# Logs: W2/today2_NAME_KIND.s<i>.log.
HERE=$(cd "$(dirname "$0")" && pwd)
PY=/home/user/liminal-data/venv/filt2/bin/python
W=/home/user/liminal-data/work/filt2
cd $HERE
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in 0 1 2; do
  taskset -c $i $PY today2.py $1 $2 $i 3 $3 > $W/today2$3_$1_$2.s$i.log 2>&1 &
done
wait
$PY today2.py $1 $2 merge 3 $3
