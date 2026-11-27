#!/bin/bash
# After chain_lib.sh: the bindings rebuilt with `explain_profile` (python/ only: the library and so the saved indexes'
# fingerprint unchanged), installed once nothing of this item runs, then tau_share.py on each index under the timing
# protocol (TIME.lock, BUILD.lock exclusive, core 3, one thread). Log: /home/user/liminal-data/work/item4/chain_tail.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
W=/home/user/liminal-data/work/item4
PY=/home/user/liminal-data/venv/item4/bin/python
WH=/home/user/liminal-data/wheels/item4b
cd $REPO/python && rm -rf $WH && /home/user/liminal-data/heavy maturin build --release -o $WH > $W/maturin2.log 2>&1 || { echo "maturin failed"; exit 1; }
until grep -q '^exit' $W/chain_lib.log 2>/dev/null; do sleep 60; done
$PY -m pip install --force-reinstall --no-deps $WH/pyliminal-*.whl > /dev/null 2>&1 || { echo "install failed"; exit 1; }
cd $HERE
for x in "glove item4-glove-pcby-n-s0" "yahoo item4-yahoo-pcby-n-s0" "laion item4-laion-pcby-n-s0"; do
  set -- $x
  flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 \
    env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 $PY tau_share.py $1 $2 > $W/tau_share_$2.log 2>&1
  echo "tau_share $2 $?"
done
echo "exit 0"
