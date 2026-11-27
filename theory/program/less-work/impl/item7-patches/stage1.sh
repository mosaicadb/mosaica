#!/bin/bash
# stage1.sh DATA INDEX : the first open under the timing protocol (it times the cost constants), one stored calibration a
# query kind (calib7.py, through heavy), then lw.py counts of the four timing arms a kind: the library and all three
# item 7 arms, at today's stop and at the one-price stop by the kind's calibration.
# Log: /home/user/liminal-data/work/item7/stage1_INDEX.log, ending in "end <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item7/bin/python
G=${GRID:-1.5:6:0.25}
I=$2
ALL=RCP_OFF,CUT_AGAIN,CAND_ALLOC
TL="flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1"
L=/home/user/liminal-data/work/item7/stage1_$I.log
(
  set -e
  cd $HERE
  $TL $PY -I -c "import pyliminal; pyliminal.Index('/home/user/liminal-data/idx/$I', core=None, rebuild=False)"
  /home/user/liminal-data/heavy $PY calib7.py $1 $I
  for kind in $(python3 -c "import json; print(' '.join(sorted(json.load(open('/home/user/liminal-data/prep/$1/meta.json'))['kinds'])))"); do
    python3 $LW counts "today=$I@$PY" "today7off=$I+$ALL@$PY" "stop=$I#$G%cal=$kind@$PY" "stop7off=$I+$ALL#$G%cal=$kind@$PY" --kinds $kind
  done
) > $L 2>&1
echo "end $?" >> $L
