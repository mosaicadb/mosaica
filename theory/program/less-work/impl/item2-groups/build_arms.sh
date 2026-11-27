#!/bin/bash
# Build the group-count arms of item 2: build_arms.sh DATA G [G ...]
# Default cluster size (by-n), seed 0 (fit seed 1000): the same partition in every arm, only the groups (and their
# bases) change. Encoded by this item's pre-change build (a frozen copy of the CLI, the same library source as the
# pyliminal in /home/user/liminal-data/venv/item2 that times them). Index names: item2-<data>_g<G>_s0.
W=$(cd "$(dirname "$0")/../../../../.." && pwd)
LW=$W/theory/program/less-work/impl/bench/lw.py
CLI=/home/user/liminal-data/work/item2/liminal-pre
D=$1; shift
for G in "$@"; do
  python3 "$LW" build --data "$D" --groups "$G" --name "item2-${D}_g${G}_s0" --cli "$CLI" --fit "$W/crates/liminal/tools/fit.py" || exit 1
done
