#!/bin/bash
# cost.sh NAME KIND OPTS... : calprof.py then costchk.py for each calibration options string (one at a time, through
# heavy, single-threaded unless the options say threads=N). "base": the bindings' default; with the bindings of the
# cost runs (commit 9494114) the curve as first built (every k measured). The options strings need those bindings.
HERE=$(cd "$(dirname "$0")" && pwd)
PY=/home/user/liminal-data/venv/filt2/bin/python
H=/home/user/liminal-data/heavy
W=/home/user/liminal-data/work/filt2
while pgrep -f "queue2.sh" > /dev/null; do sleep 20; done
cd $HERE
name=$1; kind=$2; shift 2
for v in "$@"; do
  if [ "$v" = base ]; then o=""; tag=base; else o="$v"; tag=$(echo "$v" | sed 's/,/_/g; s/=//g; s/:/-/g'); fi
  $H env OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 $PY calprof.py $name $kind "$o" > $W/calprof_${name}_${kind}_$tag.log 2>&1
  echo "$(date +%H:%M:%S) calprof $name $kind $tag exit $?" >> $W/queue.log
  $H env OMP_NUM_THREADS=3 $PY costchk.py $name $kind $tag > $W/costchk_${name}_${kind}_$tag.log 2>&1
  echo "$(date +%H:%M:%S) costchk $name $kind $tag exit $?" >> $W/queue.log
done
