#!/bin/bash
# seeds.sh DATA : follow-up 3, the stop against today's reader on build seeds 0, 1, 2 at the default cluster size, one
# seed at a time: the index built (seed 0: re-encoded from its kept fit) by this build, lw.py counts (the first open
# times the cost constants on a quiet machine) and lw.py time (>= 5 passes kept), then the index deleted before the
# next seed is built. Two stop arms: op16 (kappa 16, m 16, f 1.15, the default) and op8 (m 8, f 1.0, the lean
# screen). On seed 0 also the calibration (calib.py) and the tau-hat share (tau_share.py). Log: work/item4/seeds_DATA.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item4/bin/python
TL="flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1"
G=${GRID:-1.5:6:0.25}
L=/home/user/liminal-data/work/item4/seeds_$1.log
for S in ${SEEDS:-0 1 2}; do
  I=item4-$1-pcby-n-s$S
  D=/home/user/liminal-data/idx/$I
  if [ -f $D/Xs.npy ] && [ -f $D/build.json ]; then
    rm -f $D/compute-constants.txt
    /home/user/liminal-data/heavy $REPO/target/release/liminal --v2 --index $D --rebuild > $D/rebuild.log 2>&1 || { echo "encode $I failed" >> $L; exit 1; }
    echo "re-encoded $I" >> $L
  else
    SEED=$S $HERE/build_idx.sh $1 by-n >> $L 2>&1 || { echo "build $I failed" >> $L; exit 1; }
  fi
  rm -f $D/Xs.npy
  A="today=$I@$PY"; B="op16=$I+ONE_PRICE_STOP#$G%kappa=16,m=16,f=1.15@$PY"; C="op8=$I+ONE_PRICE_STOP#$G%kappa=16,m=8,f=1.0@$PY"
  python3 $LW counts "$A" "$B" "$C" >> $L 2>&1
  if [ $S = 0 ]; then
    (cd $HERE && /home/user/liminal-data/heavy $PY calib.py $1 $I) >> $L 2>&1
    (cd $HERE && $TL $PY tau_share.py $1 $I) >> $L 2>&1
  fi
  python3 $LW time "$A" "$B" "$C" --out item4seed_$I --passes 5 --tol 0.2 --max-redo 8 >> $L 2>&1
  echo "timed $I $?" >> $L
  rm -rf $D
  echo "deleted $I" >> $L
done
echo "end $1" >> $L
