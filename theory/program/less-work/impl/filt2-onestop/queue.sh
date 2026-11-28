#!/bin/bash
# queue.sh STEP... : filt2's offline steps in order, each its own heavy command (one at a time), logging to
# W2/queue.log ("step NAME exit CODE"). Steps:
#   synth      crates/liminal/testdata/make_synth.py (the tests' data)
#   test       cargo test --release (W2/cargo_test.log)
#   laion      chain2.sh laion: first open, partition check, k = 10 calibration, today's sweeps (image, text)
#   tilt-T     tilt.py for laion T (image or text) / glove item (tilt-glove)
#   ttoday-N-K today's sweep on the tilted sets (today_shards.sh N K tilt)
#   rep-N-K    kcurve.py, keff.py, tiltrep.py on N K
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
PY=/home/user/liminal-data/venv/filt2/bin/python
H=/home/user/liminal-data/heavy
W=/home/user/liminal-data/work/filt2
cd $HERE
for s in "$@"; do
  case $s in
    synth) (cd $REPO && $H python3 -I crates/liminal/testdata/make_synth.py > $W/make_synth.log 2>&1) ;;
    test) (cd $REPO && $H cargo test --release > $W/cargo_test.log 2>&1) ;;
    laion) STEPS="open check calib today" ./chain2.sh laion ;;
    tilt-glove) $H env OMP_NUM_THREADS=3 $PY tilt.py glove item >> $W/tilt.log 2>&1 ;;
    tilt-*) $H env OMP_NUM_THREADS=3 $PY tilt.py laion ${s#tilt-} >> $W/tilt.log 2>&1 ;;
    ttoday-*) IFS=- read -r _ n k <<< "$s"; $H ./today_shards.sh $n $k tilt > $W/today_tilt_${n}_$k.log 2>&1 ;;
    rep-*) IFS=- read -r _ n k <<< "$s"
      $H env OMP_NUM_THREADS=3 $PY kcurve.py $n $k > $W/kcurve_${n}_$k.log 2>&1 &&
      $H env OMP_NUM_THREADS=3 $PY keff.py $n $k > $W/keff_${n}_$k.log 2>&1 &&
      $H env OMP_NUM_THREADS=3 $PY tiltrep.py $n $k > $W/tiltrep_${n}_$k.log 2>&1 ;;
    *) echo "unknown step $s"; false ;;
  esac
  echo "$(date +%H:%M:%S) step $s exit $?" >> $W/queue.log
done
