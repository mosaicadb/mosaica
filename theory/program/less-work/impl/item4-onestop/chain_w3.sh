#!/bin/bash
# The third build (calibration refinement excluding corpus-row queries from their own answers): unit tests of the stop,
# this build's CLI and pyliminal and the three default-size indexes re-encoded (build_lib.sh; their Xs.npy kept now),
# then per index counts / calibration / interleaved timing /
# the tau-hat share, the exact-mode check on glove and cargo test. Log: /home/user/liminal-data/work/item4/chain_w3.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
W=/home/user/liminal-data/work/item4
PY=/home/user/liminal-data/venv/item4/bin/python
LW=$HERE/../bench/lw.py
H=/home/user/liminal-data/heavy
TL="flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1"
(cd $REPO && $H cargo test --release -p liminal-index -- one_price oneprice > $W/cargo_test_op.log 2>&1)
grep -q "test result: ok. [1-9]" $W/cargo_test_op.log && ! grep -q FAILED $W/cargo_test_op.log || { echo "tests failed"; exit 1; }
echo tested
$HERE/build_lib.sh
grep -q '^exit 0' $W/build_lib.log || { echo "build failed"; exit 1; }
echo built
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
echo "all done"
