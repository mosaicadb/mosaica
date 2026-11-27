#!/bin/bash
# Follow-up 2 (fewer sigmas) on one index: today's reader, the stop at its 26 Nov settings (m 16, f 1.15) and a lean
# one (m 8, f 1.0), counts and interleaved timing; then the calibration, which now chooses kappa, m and f by modelled
# cost (calib.py). Log: /home/user/liminal-data/work/item4/lean_INDEX.log, ending in "end <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item4/bin/python
G=${GRID:-1.5:6:0.25}
A="today=$2@$PY"
B="op16=$2+ONE_PRICE_STOP#$G%kappa=16,m=16,f=1.15@$PY"
C="op8=$2+ONE_PRICE_STOP#$G%kappa=16,m=8,f=1.0@$PY"
L=/home/user/liminal-data/work/item4/lean_$2.log
(
  set -e
  python3 $LW counts "$A" "$B" "$C"
  cd $HERE && /home/user/liminal-data/heavy $PY calib.py $1 $2
  python3 $LW time "$A" "$B" "$C" --out item4lean_$2 --passes ${PASSES:-5} --tol 0.2 --max-redo 8
) > $L 2>&1
echo "end $?" >> $L
