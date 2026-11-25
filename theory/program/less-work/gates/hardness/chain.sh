#!/bin/bash
# Runs every configuration in turn on core 2, one thread.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$(dirname "$0")"
L=/home/user/liminal-data/work/hardness
run() { tag="$*"; f=$L/run_${tag// /_}.log; [ -f out/stops_$1_$3_pc${6:-2000}_s$2_$4_$5.csv ] && return; taskset -c 2 python3 run.py "$@" > $f 2>&1; }
for s in 0 1 2; do run yahoo $s item exact own; done
for s in 0 1 2; do run laion $s image exact own; run laion $s text exact own; done
for s in 0 1 2; do run glove $s item exact own; done
for s in 0 1 2; do run laion $s text exact corpus; run laion $s image exact cv5; done
for s in 0 1 2; do run yahoo $s item muonly own; run laion $s image muonly own; run laion $s text muonly own; run glove $s item muonly own; done
for s in 0 1 2; do [ -f $L/laion/light_pc1000_s$s.npz ] || taskset -c 2 python3 light.py laion 1000 $s > $L/light_laion_1000_$s.log 2>&1; run laion $s image exact own 1000; run laion $s text exact own 1000; done
echo ALLDONE > $L/chain.done
