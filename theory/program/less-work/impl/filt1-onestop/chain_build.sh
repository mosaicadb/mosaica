#!/bin/bash
# chain_build.sh : after this worktree's CLI build (cargo_cli.log ends in "exit 0"), the filt1 indexes (glove, LAION
# 1M; build_idx.sh) and pyliminal into the venv /home/user/liminal-data/venv/filt1. Every heavy step through heavy.
# Log: /home/user/liminal-data/work/filt1/chain_build.log, ending in "end <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
W=/home/user/liminal-data/work/filt1
WH=/home/user/liminal-data/wheels/filt1
until grep -q '^exit' $W/cargo_cli.log 2>/dev/null; do sleep 20; done
(
  set -e
  grep -q '^exit 0' $W/cargo_cli.log
  cd $REPO/python
  rm -f $WH/pyliminal-*.whl
  /home/user/liminal-data/heavy maturin build --release -o $WH
  /home/user/liminal-data/venv/filt1/bin/pip install --force-reinstall --no-deps $WH/pyliminal-*.whl
  $HERE/build_idx.sh glove
  $HERE/build_idx.sh laion
) > $W/chain_build.log 2>&1
echo "end $?" >> $W/chain_build.log
