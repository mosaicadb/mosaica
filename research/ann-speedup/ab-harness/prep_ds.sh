#!/bin/bash
# Prep one dataset with the compare suite's settings (100 queries; filters none, random-1, random-25, region-1,
# region-25; exact/approx k 10; shares 1e-4, 1e-2, 1e-1) into $SUITE_DATA/prep/<ds>, on cores 0-2.
# --no-f16 (no system reads corpus16.npy) and --drop-hdf5 (re-downloadable) save disk.
# usage: prep_ds.sh DATASET
set -euo pipefail
export SUITE_DATA=${SUITE_DATA:-/home/user/suite-data}
PY=/home/user/ann-work/venv-base-avx2/bin/python
SUITE=/home/user/ann-work/wt/base/bench/suite
OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 taskset -c 0-2 $PY -I $SUITE/run.py compare --stages prep --datasets "$1" --no-f16 --drop-hdf5
