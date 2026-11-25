#!/bin/bash
# For each 2,000-row pass, once it exists: orders, stops, partial reads (and tail sources on seed 0).
cd "$(dirname "$0")"
L=/home/user/liminal-data/work/cluster-law
run() { taskset -c 0 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 "$@"; }
for job in "yahoo 2000 0" "yahoo 2000 1" "yahoo 2000 2" "glove 2000 0" "glove 2000 1" "glove 2000 2" "laion 2000 0" "laion 2000 1" "laion 2000 2"; do
  set -- $job
  until [ -f $L/$1/pass_pc$2_s$3.npz ] && ! pgrep -f "pass.py $1 $2 $3" > /dev/null; do sleep 30; done
  [ -f out/orders_$1_pc$2_s$3.csv ] || run orders.py $1 $2 $3 > $L/orders_$1_$2_$3.log 2>&1
  run stops.py $1 $2 $3 > $L/stops_$1_$2_$3.log 2>&1
  run partial.py $1 $2 $3 > $L/partial_$1_$2_$3.log 2>&1
  if [ $3 = 0 ] && [ ! -f $L/$1/tailsrc_pc$2.npz ]; then run tailsrc.py $1 $2 > $L/tailsrc_$1.log 2>&1; fi
done
