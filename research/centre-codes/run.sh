#!/bin/sh
# The whole study, one step at a time (4 threads, nothing in parallel). Caches go to $CC_CACHE (stats.py's default:
# a scratch directory); results/*.json and logs/*.log are kept.
#   sh run.sh
set -e
cd "$(dirname "$0")"
PY=${PY:-/home/joe/code/liminal-scale-adapters-target/venv/bin/python}  # numpy 2.2 + faiss 1.16
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
CC_CACHE=${CC_CACHE:-$($PY -I -c "import sys; sys.path.insert(0, '.'); import stats; print(stats.CACHE)")}
export CC_CACHE
mkdir -p "$CC_CACHE"
# GloVe's ANN-Benchmarks test queries (the first 3,000), once, with a Python that has h5py
[ -f "$CC_CACHE/glove_test3000.npy" ] || ${PY_H5:-/home/joe/code/liminal-planner-measure-target/venv/bin/python} -I -c "
import h5py, numpy as np, sys
with h5py.File('/home/joe/code/vexact-data/glove-100-angular/glove-100-angular.hdf5', 'r') as h:
    np.save(sys.argv[1], h['test'][:3000].astype(np.float32))" "$CC_CACHE/glove_test3000.npy"
$PY -I stats.py laion965 > logs/stats_laion965.log 2>&1
$PY -I evaluate.py laion965 > logs/eval_laion965.log 2>&1
for ds in glove yahoo laion sift; do
  $PY -I stats.py $ds > logs/stats_$ds.log 2>&1
  for S in 250 1000; do
    $PY -I evaluate.py $ds-S$S > logs/eval_$ds-S$S.log 2>&1
  done
done
$PY -I tables.py results/laion965.json results/*-S250.json results/*-S1000.json > results/tables.md
$PY -I tables.py --compact results/laion965.json results/*-S250.json results/*-S1000.json > results/compact.md
