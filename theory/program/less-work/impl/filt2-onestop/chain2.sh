#!/bin/bash
# chain2.sh NAME : on one filt2 index, each heavy step its own heavy command: build (unless present), the first open
# on core 3 under TIME.lock and BUILD.lock (it times the cost constants), the partition check against filt1's work
# files, the library's unfiltered calibration at k = 10 (calib2.py), today's stop swept (today2.py).
# STEPS (optional): subset of "build open check calib today". Log: W2/chain_NAME.log, ending in "end <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=$1
PY=/home/user/liminal-data/venv/filt2/bin/python
H=/home/user/liminal-data/heavy
L=/home/user/liminal-data/work/filt2/chain_$NAME.log
KINDS=item; [ "$NAME" = laion ] && KINDS="image text"
STEPS=${STEPS:-build open check calib today}
has() { [[ " $STEPS " == *" $1 "* ]]; }
(
  set -e
  cd $HERE
  if has build && [ ! -f /home/user/liminal-data/idx/filt2-$NAME-pcby-n-s0/build.json ]; then ./build_idx2.sh $NAME; fi
  if has open; then
    flock /home/user/liminal-data/TIME.lock flock /home/user/liminal-data/BUILD.lock env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
      RAYON_NUM_THREADS=1 taskset -c 3 $PY -c "import pyliminal; ix = pyliminal.Index('/home/user/liminal-data/idx/filt2-$NAME-pcby-n-s0', rebuild=False, core=3); print('opened', ix.clusters, ix.measured_costs)"
  fi
  if has check; then $H $PY check_part.py $NAME; fi
  if has calib; then $H $PY calib2.py $NAME; fi
  for k in $KINDS; do if has today; then $H ./today_shards.sh $NAME $k; fi; done
  true
) >> $L 2>&1
echo "end $?" >> $L
