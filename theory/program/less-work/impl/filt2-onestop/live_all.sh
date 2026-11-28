#!/bin/bash
# live_all.sh NQ NT : live.py on the three query sets at once, one single-thread process each on cores 0 to 2 (run it
# through heavy: one heavy command, three threads in all). Logs: W2/live_<name>_<kind>.log.
HERE=$(cd "$(dirname "$0")" && pwd)
PY=/home/user/liminal-data/venv/filt2/bin/python
W=/home/user/liminal-data/work/filt2
cd $HERE
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
i=0
for a in "glove item" "laion image" "laion text"; do
  set -- $a
  taskset -c $i $PY live.py $1 $2 $NQ $NT > $W/live_$1_$2.log 2>&1 &
  i=$((i + 1))
done
wait
