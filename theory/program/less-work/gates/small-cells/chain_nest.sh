#!/bin/bash
# chain_nest.sh <name> <seeds...>: for each seed, once the nested partitions exist: accum (nested + parents), then
# measurements 1 (nested part), 4 and 5.
name=$1; shift
W=/home/user/liminal-data/work/small-cells/$name
R="taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3"
for s in "$@"; do
  until [ -f $W/nest_pc1000_s$s.npz ]; do sleep 30; done
  [ -f $W/acc_nest_pc31_s$s.npz ] || $R accum.py $name $s nest
  [ -f $W/m1_nest_s$s.csv ] || $R analyse_m1.py $name $s nest
  [ -f $W/m4_s$s.csv ] || $R subq.py $name $s
  [ -f $W/m5_s$s.csv ] || $R variance.py $name $s
done
