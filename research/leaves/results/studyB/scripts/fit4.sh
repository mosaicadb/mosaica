#!/bin/bash
# fit4.sh DS NAME PC SEED: data/NAME/DS by crates/liminal/tools/fit.py from the population's corpus (the size's rows.npy with
# --rows when it is a cut), dual basis with the learn sample, PC rows a cluster (by-n: the rule), the fit seed SEED.
set -euo pipefail
E=/home/joe/code/liminal-leaves-env
DS=$1; NAME=$2; PC=$3; SEED=$4
P=$E/data/prep/$DS; OUT=$E/data/$NAME/$DS
C=$E/data/prep/lp-9.65m/corpus16.npy
R=(); [ -e $P/rows.npy ] && R=(--rows $P/rows.npy)
rm -rf $OUT; mkdir -p $(dirname $OUT)
t0=$(date +%s.%N)
OPENBLAS_NUM_THREADS=11 OMP_NUM_THREADS=11 MKL_NUM_THREADS=11 systemd-run --user --scope -q -p MemoryMax=36G -p MemorySwapMax=2G -- \
  taskset -c 0-10 $E/venv/bin/python -I $E/rust/tools/fit.py $C $OUT --metric angular --basis dual --per-cluster $PC --seed $SEED --query-sample $P/learn.npy "${R[@]}" > $OUT.log 2>&1
echo "$DS $NAME pc$PC seed $SEED fit_s $(echo "$(date +%s.%N) - $t0" | bc)" | tee -a $E/fits4.log
