#!/bin/bash
# After build_lib.sh: run_lib.sh on the three default-size indexes, then the exact-mode identity check (lw.py exact,
# today's reader against ONE_PRICE_STOP on one opened index) and cargo test, through heavy.
# Log: /home/user/liminal-data/work/item4/chain_lib.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
W=/home/user/liminal-data/work/item4
PY=/home/user/liminal-data/venv/item4/bin/python
until grep -q '^exit' $W/build_lib.log 2>/dev/null; do sleep 30; done
grep -q '^exit 0' $W/build_lib.log || { echo "build failed"; exit 1; }
for x in "glove item4-glove-pcby-n-s0" "yahoo item4-yahoo-pcby-n-s0" "laion item4-laion-pcby-n-s0"; do
  set -- $x
  $HERE/run_lib.sh $1 $2
  tail -n 1 $W/lib_$2.log
done
python3 $HERE/../bench/lw.py exact "today=item4-glove-pcby-n-s0@$PY" "oneprice=item4-glove-pcby-n-s0+ONE_PRICE_STOP@$PY" \
  --out item4_exact_glove --passes 5 --tol 0.2 --max-redo 6 > $W/exact_glove.log 2>&1
echo "exact $?"
cd $REPO && /home/user/liminal-data/heavy cargo test --release -p liminal-index > $W/cargo_test2.log 2>&1
echo "cargo test $?"
echo "exit 0"
