#!/bin/bash
# fit5.sh DS NAME PC SEED: as fit4.sh for study C's GloVe sizes: the population gv-1.18m, no query sample (GloVe's
# queries are in distribution), dual basis, PC rows a cluster, the fit seed SEED.
set -euo pipefail
E=/home/joe/code/liminal-leaves-env
DS=$1; NAME=$2; PC=$3; SEED=$4
P=$E/data/prep/$DS; OUT=$E/data/$NAME/$DS
C=$E/data/prep/gv-1.18m/corpus16.npy
R=(); [ -e $P/rows.npy ] && R=(--rows $P/rows.npy)
rm -rf $OUT; mkdir -p $(dirname $OUT)
t0=$(date +%s.%N)
OPENBLAS_NUM_THREADS=11 OMP_NUM_THREADS=11 MKL_NUM_THREADS=11 systemd-run --user --scope -q -p MemoryMax=36G -p MemorySwapMax=2G -- \
  taskset -c 0-10 $E/venv/bin/python -I $E/rust/tools/fit.py $C $OUT --metric angular --basis dual --per-cluster $PC --seed $SEED "${R[@]}" > $OUT.log 2>&1
echo "$DS $NAME pc$PC seed $SEED fit_s $(echo "$(date +%s.%N) - $t0" | bc)" | tee -a $E/fits4.log
