#!/bin/bash
# run_lib.sh DATA INDEX : the library build of the one-price stop on one index of this worktree's build: counts of
# today's reader (mask 0, psi grid) and of ONE_PRICE_STOP (gamma grid GRID), the dial calibrated on training queries and
# carried to test (calib.py, through heavy), then the interleaved timing (lw.py time, >= 5 passes).
# Log: /home/user/liminal-data/work/item4/lib_INDEX.log, ending in "exit <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item4/bin/python
GRID=${GRID:-1.5:6:0.25}
A="today=$2@$PY"
B="oneprice=$2+ONE_PRICE_STOP#$GRID@$PY"
LOG=/home/user/liminal-data/work/item4/lib_$2.log
(
  set -e
  cd "$HERE"
  python3 $LW counts "$A" "$B"
  /home/user/liminal-data/heavy $PY calib.py $1 $2
  python3 $LW time "$A" "$B" --out item4_$2 --passes ${PASSES:-5} --tol ${TOL:-0.2} --max-redo 6
) > $LOG 2>&1
echo "exit $?" >> $LOG
