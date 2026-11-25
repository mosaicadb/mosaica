#!/bin/bash
# run_anatomy.sh IDXNAME DATA KIND [PSIS] : anatomy.py on one index and query kind, core 1, one thread, with the
# study's venv (instrumented bindings). Output: out/anatomy_IDXNAME_KIND.json and a log line per psi.
W=/home/user/liminal-data/work/open-cost
HERE=/home/user/liminal/theory/program/less-work/gates/open-cost
mkdir -p $HERE/out
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
PSIS=${4:-3,3.5,4,4.5,5,5.5,6,7,8,10,12}
taskset -c 1 $W/venv/bin/python3 $HERE/scripts/anatomy.py $W/idx/$1 $2 $3 $HERE/out/anatomy_$1_$3.json --psis $PSIS
