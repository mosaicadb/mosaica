#!/bin/bash
# chain_flat.sh <name> <seeds...>: for each seed, once the flat partitions exist: accum (flat), measurement 1 (flat).
name=$1; shift
W=/home/user/liminal-data/work/small-cells/$name
R="taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3"
for s in "$@"; do
  until [ -f $W/flat_pc31_s$s.npz ]; do sleep 30; done
  [ -f $W/acc_flat_pc31_s$s.npz ] || $R accum.py $name $s flat
  [ -f $W/m1_flat_s$s.csv ] || $R analyse_m1.py $name $s flat
done
