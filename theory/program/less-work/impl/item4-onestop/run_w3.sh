#!/bin/bash
# run_w3.sh DATA INDEX : the width follow-up's re-check on one index of this build. The first open under the timing
# protocol (it times the cost constants when this build has none for the index), the calibration (calib.py, through
# heavy: one stored calibration a query kind, rule per target by modelled cost, level width fitted to today's psi), then
# per query kind today's reader (bit ONE_PRICE_OFF) against the stop run by that kind's calibration (arm fit; with
# LINE=1 also by the calibration with the 26 Nov 1M width line, arm line1m) (lw.py counts, lw.py time, 5 passes kept),
# and the tau-hat share. Log: /home/user/liminal-data/work/item4/w3_INDEX.log, ending in "end <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item4/bin/python
G=${GRID:-1.5:6:0.25}
I=$2
TL="flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1"
L=/home/user/liminal-data/work/item4/w3_$I.log
(
  set -e
  cd $HERE
  $TL $PY -I -c "import pyliminal; pyliminal.Index('/home/user/liminal-data/idx/$I', core=None, rebuild=False)"
  LINE=${LINE:-0} /home/user/liminal-data/heavy $PY calib.py $1 $I
  for kind in $(python3 -c "import json; print(' '.join(sorted(json.load(open('/home/user/liminal-data/prep/$1/meta.json'))['kinds'])))"); do
    A="today=$I+ONE_PRICE_OFF@$PY"; B="fit=$I#$G%cal=$kind@$PY"
    if [ "${LINE:-0}" = 1 ]; then C="line1m=$I#$G%cal=${kind}_line1m@$PY"; else C=""; fi
    python3 $LW counts "$A" "$B" $C --kinds $kind
    python3 $LW time "$A" "$B" $C --kinds $kind --out item4w3_${I}_$kind --passes 5 --tol 0.2 --max-redo 8
  done
  $TL $PY tau_share.py $1 $I
) > $L 2>&1
echo "end $?" >> $L
