#!/bin/sh
# The whole study, one step at a time (4 threads, nothing in parallel). Caches go to $CC_CACHE (default: a directory
# under $TMPDIR, see stats.py); results/*.json and logs/*.log are kept.
#   PYTHON=/path/to/python [PYTHON_H5=/path/to/python] sh run.sh
# PYTHON needs numpy 2 and faiss; PYTHON_H5 (default: PYTHON) needs h5py, once, for GloVe's test queries.
set -e
cd "$(dirname "$0")"
PY=${PYTHON:?set PYTHON to a Python with numpy 2 and faiss (the study ran on numpy 2.2.6, faiss 1.16.0)}
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
CC_CACHE=${CC_CACHE:-$($PY -I -c "import sys; sys.path.insert(0, '.'); import stats; print(stats.CACHE)")}
export CC_CACHE
mkdir -p "$CC_CACHE"
# GloVe's ANN-Benchmarks test queries (the first 3,000), once, with a Python that has h5py
[ -f "$CC_CACHE/glove_test3000.npy" ] || ${PYTHON_H5:-$PY} -I -c "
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
