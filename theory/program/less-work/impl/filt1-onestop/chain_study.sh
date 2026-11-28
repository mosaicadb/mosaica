#!/bin/bash
# chain_study.sh NAME : the offline study on one filt1 index, each step its own heavy command (one at a time; the lock
# taken per step): the index's first open on a quiet machine (core 3, under TIME.lock and BUILD.lock: it times the
# cost constants), the visible sets, the library's statistics, the unfiltered calibration, the truth under every set,
# today's stop swept over psi, the replay. Log: /home/user/liminal-data/work/filt1/study_NAME.log, ending in "end <code>".
# STEPS (optional): a subset of "open vis export calib truth today replay".
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=$1
PY=/home/user/liminal-data/venv/filt1/bin/python
H=/home/user/liminal-data/heavy
L=/home/user/liminal-data/work/filt1/study_$NAME.log
KINDS=item; [ "$NAME" = laion ] && KINDS="image text"
STEPS=${STEPS:-open vis export calib truth today replay}
has() { [[ " $STEPS " == *" $1 "* ]]; }
(
  set -e
  cd $HERE
  mkdir -p /home/user/liminal-data/work/filt1/$NAME
  if has open; then
    flock /home/user/liminal-data/TIME.lock flock /home/user/liminal-data/BUILD.lock env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
      RAYON_NUM_THREADS=1 taskset -c 3 $PY -c "import pyliminal; ix = pyliminal.Index('/home/user/liminal-data/idx/filt1-$NAME-pcby-n-s0', rebuild=False, core=3); print('opened', ix.clusters, ix.measured_costs)"
  fi
  has vis && $H $PY vis_sets.py $NAME
  has export && $H $PY export_f.py $NAME
  has calib && $H $PY calib_f.py $NAME
  for k in $KINDS; do has truth && $H $PY truth.py $NAME $k; done
  for k in $KINDS; do has today && $H $PY today_f.py $NAME $k; done
  for k in $KINDS; do has replay && $H $PY replay_f.py $NAME $k; done
  true
) >> $L 2>&1
echo "end $?" >> $L
