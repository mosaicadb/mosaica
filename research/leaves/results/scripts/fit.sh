#!/bin/bash
# fit.sh DATASET PER_CLUSTER: data/fit-pcX/DATASET by crates/liminal/tools/fit.py as the suite's vexact adapter fits (dual basis,
# the learn sample as the query sample when the dataset has one; groups by its default rule), on cores 6-10, capped.
set -euo pipefail
E=/home/joe/code/liminal-leaves-env
DS=$1; PC=$2
P=$E/data/prep/$DS; OUT=$E/data/fit-pc$PC/$DS
C=$P/corpus32.npy; [ -e $C ] || C=$P/corpus16.npy
L=(); [ -e $P/learn.npy ] && L=(--query-sample $P/learn.npy)
rm -rf $OUT; mkdir -p $(dirname $OUT)
t0=$(date +%s.%N)
OPENBLAS_NUM_THREADS=11 OMP_NUM_THREADS=11 MKL_NUM_THREADS=11 systemd-run --user --scope -q -p MemoryMax=36G -p MemorySwapMax=2G -- \
  taskset -c 0-10 $E/venv/bin/python -I $E/rust/tools/fit.py $C $OUT --metric angular --basis dual --per-cluster $PC "${L[@]}" > $OUT.log 2>&1
t1=$(date +%s.%N)
echo "$DS pc$PC fit_s $(echo "$t1 - $t0" | bc)" | tee -a $E/fits.log
