#!/bin/bash
# run_one.sh DATA INDEX : export, replay and the tau-hat check for one index, cores 0-2, in the item-4 venv.
# Log: /home/user/liminal-data/work/item4/run_INDEX.log, ending in "exit <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
PY=/home/user/liminal-data/venv/item4/bin/python
LOG=/home/user/liminal-data/work/item4/run_$2.log
(
  set -e
  cd "$HERE"
  OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 flock -s /home/user/liminal-data/BUILD.lock taskset -c 0-2 $PY export.py $1 $2 2>&1 | grep -v '^\[open\]\|^\[repack\]\|^\[approx\]'
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 flock -s /home/user/liminal-data/BUILD.lock taskset -c 0-2 $PY replay.py $1 $2
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 flock -s /home/user/liminal-data/BUILD.lock taskset -c 0-2 $PY tau_cheap.py $1 $2
) > $LOG 2>&1
echo "exit $?" >> $LOG
