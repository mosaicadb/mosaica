#!/bin/bash
# The width follow-up, in order: this build's CLI and pyliminal; LAION 4.82M re-encoded (old encode removed first,
# Xs.npy from the corpus, dropped after) and re-checked; LAION 1M, glove and yahoo seed 0 built, re-checked and deleted
# (glove also the exact-mode check); cargo test. Log: /home/user/liminal-data/work/item4/chain_w3b.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
W=/home/user/liminal-data/work/item4
PY=/home/user/liminal-data/venv/item4/bin/python
B10="python3 -I $HERE/../laion10m/b10.py"
(cd $REPO && /home/user/liminal-data/heavy cargo test --release -p liminal-index -- one_price oneprice > $W/test_w3b.log 2>&1)
grep -q "test result: ok. [1-9]" $W/test_w3b.log && ! grep -q FAILED $W/test_w3b.log || { echo "tests failed"; exit 1; }
INDEXES=" " $HERE/build_lib.sh
grep -q '^exit 0' $W/build_lib.log || { echo "build failed"; exit 1; }
echo built
I5=item4-laion5m_g37_s0; D5=/home/user/liminal-data/idx/$I5
rm -rf $D5/encoded $D5/encoded.lock $D5/encoded.install.lock $D5/compute-constants.txt $D5/compute-constants.lock
$B10 xs $I5 --from /home/user/liminal-data/prep/laion5m/corpus.npy || { echo "xs failed"; exit 1; }
$B10 encode $I5 --cli $REPO/target/release/liminal || { echo "encode failed"; exit 1; }
cat $D5/encoded/{code,scal}*.bin > /dev/null
echo "encoded $I5"
LINE=${LINE:-0} $HERE/run_w3.sh laion5m $I5; tail -n 1 $W/w3_$I5.log
for d in laion glove yahoo; do
  I=item4-$d-pcby-n-s0
  SEED=0 $HERE/build_idx.sh $d by-n || { echo "build $I failed"; exit 1; }
  rm -f /home/user/liminal-data/idx/$I/Xs.npy
  $HERE/run_w3.sh $d $I; tail -n 1 $W/w3_$I.log
  if [ $d = glove ]; then
    python3 $HERE/../bench/lw.py exact "today=$I+ONE_PRICE_OFF@$PY" "stop=$I%cal=item@$PY" --out item4w3_exact_glove --passes 5 --tol 0.2 --max-redo 8 > $W/exact_w3.log 2>&1
    echo "exact $?"
  fi
  rm -rf /home/user/liminal-data/idx/$I
  echo "deleted $I"
done
cd $REPO && /home/user/liminal-data/heavy cargo test --release -p liminal-index > $W/cargo_test_w3.log 2>&1
echo "cargo test $?"
echo "all done"
rm -rf /home/user/liminal-data/idx/item4-laion5m_g37_s0; echo "deleted item4-laion5m_g37_s0"
