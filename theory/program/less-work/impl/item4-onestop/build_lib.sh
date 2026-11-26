#!/bin/bash
# build_lib.sh : this worktree's CLI and pyliminal (into the item-4 venv), then the default-size indexes re-encoded by
# this build (their fits unchanged). Each heavy step through /home/user/liminal-data/heavy (exclusive, cores 0-2,
# thread pools at 3; CONVENTIONS 65233b5). Log: /home/user/liminal-data/work/item4/build_lib.log, ending in "exit <code>".
REPO=$(cd "$(dirname "$0")/../../../../.." && pwd)
H=/home/user/liminal-data/heavy
VENV=/home/user/liminal-data/venv/item4
WH=/home/user/liminal-data/wheels/item4
(
  set -e
  cd $REPO
  $H cargo build --release -p liminal-cli
  cd python
  rm -f $WH/pyliminal-*.whl
  $H maturin build --release -o $WH
  $VENV/bin/pip install --force-reinstall --no-deps $WH/pyliminal-*.whl
  for d in ${INDEXES:-item4-glove-pcby-n-s0 item4-yahoo-pcby-n-s0 item4-laion-pcby-n-s0}; do
    rm -f /home/user/liminal-data/idx/$d/compute-constants.txt
    $H $REPO/target/release/liminal --v2 --index /home/user/liminal-data/idx/$d --rebuild > /home/user/liminal-data/idx/$d/rebuild.log 2>&1
    echo rebuilt $d
  done
) > /home/user/liminal-data/work/item4/build_lib.log 2>&1
echo "exit $?" >> /home/user/liminal-data/work/item4/build_lib.log
