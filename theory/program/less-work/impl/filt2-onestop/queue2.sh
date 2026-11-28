#!/bin/bash
# queue2.sh STEP... : after queue.sh (the offline sweeps on the first build), the library steps, each through heavy:
#   newbuild   this worktree's CLI (cargo build --release -p liminal-cli) and bindings (maturin, into venv/filt2)
#   enc-N      re-encode index filt2-N-pcby-n-s0 with the new CLI (the library's fingerprint changed)
#   open-N     its first open on core 3 under TIME.lock and BUILD.lock (it times the cost constants)
#   ccurve-N   calib_curve.py N (the calibrations of one k and across k, their cost and size; lw.py's truth files)
#   check-N    check_lib.py N
#   test       cargo test --release (W2/cargo_test2.log)
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
PY=/home/user/liminal-data/venv/filt2/bin/python
H=/home/user/liminal-data/heavy
W=/home/user/liminal-data/work/filt2
WH=/home/user/liminal-data/wheels/filt2
while pgrep -f "queue.sh synth" > /dev/null; do sleep 30; done
cd $HERE
for s in "$@"; do
  case $s in
    newbuild) (cd $REPO && $H cargo build --release -p liminal-cli > $W/cargo_cli2.log 2>&1 &&
               rm -f $WH/pyliminal-*.whl && cd python && $H maturin build --release -o $WH > $W/maturin2.log 2>&1 &&
               $PY -m pip install --force-reinstall --no-deps $WH/pyliminal-*.whl >> $W/maturin2.log 2>&1) ;;
    enc-*) n=${s#enc-}; D=/home/user/liminal-data/idx/filt2-$n-pcby-n-s0
           $H env OMP_NUM_THREADS=3 RAYON_NUM_THREADS=3 $REPO/target/release/liminal --v2 --index $D --rebuild > $D/rebuild2.log 2>&1 ;;
    open-*) n=${s#open-}
           flock /home/user/liminal-data/TIME.lock flock /home/user/liminal-data/BUILD.lock env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
             RAYON_NUM_THREADS=1 taskset -c 3 $PY -c "import pyliminal; ix = pyliminal.Index('/home/user/liminal-data/idx/filt2-$n-pcby-n-s0', rebuild=False, core=3); print('opened', ix.clusters, ix.measured_costs)" > $W/open2_$n.log 2>&1 ;;
    ccurve-*) n=${s#ccurve-}; $H env OMP_NUM_THREADS=3 $PY calib_curve.py $n > $W/calib_curve_$n.log 2>&1 ;;
    check-*) n=${s#check-}; $H env OMP_NUM_THREADS=3 $PY check_lib.py $n > $W/check_lib_$n.log 2>&1 ;;
    test) (cd $REPO && $H cargo test --release > $W/cargo_test2.log 2>&1) ;;
    *) echo "unknown step $s"; false ;;
  esac
  echo "$(date +%H:%M:%S) step2 $s exit $?" >> $W/queue.log
done
