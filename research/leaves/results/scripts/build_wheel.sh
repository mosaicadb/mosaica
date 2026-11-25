#!/bin/bash
# build_wheel.sh: the bindings and library from the liminal-leaves worktree (working tree as is), a release wheel for
# this CPU, installed into this env's venv. Cores 6-10.
set -euo pipefail
E=/home/joe/code/liminal-leaves-env; W=/home/joe/code/liminal-leaves
cd $W/bench/annb/vexact-py
CARGO_TARGET_DIR=$E/target-wheel RUSTFLAGS="-C target-cpu=native" CARGO_PROFILE_RELEASE_DEBUG=0 taskset -c 0-10 \
  $E/venv/bin/maturin build --release -o $E/wheels 2>&1 | tail -2
$E/venv/bin/pip -q install --force-reinstall --no-deps $(ls -t $E/wheels/vexact_py-*.whl | head -1)
git -C $W rev-parse --short HEAD > $E/venv/REV
git -C $W status --short >> $E/venv/REV
