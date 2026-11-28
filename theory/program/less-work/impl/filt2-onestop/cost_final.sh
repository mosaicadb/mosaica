#!/bin/bash
# The library's calibration after the cost phase: cargo test, rebuild and re-encode (queue2.sh), then per query set
# the calibration of k = 10 alone and across k at the bindings' defaults (calprof.py ... lib one), checked at the
# held-out k and at k = 10 (costchk.py, tag "lib").
cd "$(dirname "$0")"
H=/home/user/liminal-data/heavy; PY=/home/user/liminal-data/venv/filt2/bin/python; W=/home/user/liminal-data/work/filt2
while pgrep -f "cost_chain|cost.sh" > /dev/null; do sleep 20; done
bash queue2.sh test newbuild enc-glove enc-laion open-glove open-laion
for s in "glove item" "laion image" "laion text"; do
  set -- $s
  $H env OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 $PY calprof.py $1 $2 lib one > $W/calprof_$1_$2_lib.log 2>&1
  echo "$(date +%H:%M:%S) calprof $1 $2 lib exit $?" >> $W/queue.log
  $H env OMP_NUM_THREADS=3 KS=1,2,5,10,20,50,200,500,1000 $PY costchk.py $1 $2 lib > $W/costchk_$1_$2_lib.log 2>&1
  echo "$(date +%H:%M:%S) costchk $1 $2 lib exit $?" >> $W/queue.log
done
