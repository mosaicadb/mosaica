#!/bin/bash
# The second library build: the level width coupled to the dial (OnePrice::width, 2 gamma - 1.3). After chain_lib.sh
# (the first build, fixed width 4.5, whose outputs are kept with the suffix _w45): this build's CLI and pyliminal, the
# three default-size indexes re-encoded, then per index counts / calibration / interleaved timing, the tau-hat share,
# the exact-mode check on glove and cargo test. Log: /home/user/liminal-data/work/item4/chain_w.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
W=/home/user/liminal-data/work/item4
PY=/home/user/liminal-data/venv/item4/bin/python
LW=$HERE/../bench/lw.py
H=/home/user/liminal-data/heavy
TL="flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1"
until grep -q '^cargo test' $W/chain_lib.log 2>/dev/null; do sleep 60; done
# keep the first build's outputs
for f in $HERE/out/calib_item4-*-pcby-n-s0.json $HERE/out/tau_share_item4-*-pcby-n-s0.json; do
  [ -f "$f" ] && mv "$f" "${f%.json}_w45.json"
done
for x in $W/lib_item4-*-pcby-n-s0.log; do mv "$x" "${x%.log}_w45.log"; done
mv $W/build_lib.log $W/build_lib_w45.log
$HERE/build_lib.sh
grep -q '^exit 0' $W/build_lib.log || { echo "build failed"; exit 1; }
echo built
rm -f /home/user/liminal-data/idx/item4-*/Xs.npy
for x in "glove item4-glove-pcby-n-s0" "yahoo item4-yahoo-pcby-n-s0" "laion item4-laion-pcby-n-s0"; do
  set -- $x
  A="today=$2@$PY"
  B="oneprice=$2+ONE_PRICE_STOP#1.5:6:0.25@$PY"
  L=$W/libw_$2.log
  python3 $LW counts "$A" "$B" > $L 2>&1
  (cd $HERE && $H $PY calib.py $1 $2) >> $L 2>&1
  python3 $LW time "$A" "$B" --out item4w_$2 --passes 5 --tol 0.2 --max-redo 8 >> $L 2>&1
  (cd $HERE && $TL $PY tau_share.py $1 $2) >> $L 2>&1
  echo "done $2 $?"
done
python3 $LW exact "today=item4-glove-pcby-n-s0@$PY" "oneprice=item4-glove-pcby-n-s0+ONE_PRICE_STOP@$PY" \
  --out item4w_exact_glove --passes 5 --tol 0.2 --max-redo 8 > $W/exactw_glove.log 2>&1
echo "exact $?"
cd $REPO && $H cargo test --release -p liminal-index > $W/cargo_testw.log 2>&1
echo "cargo test $?"
echo "all done"
