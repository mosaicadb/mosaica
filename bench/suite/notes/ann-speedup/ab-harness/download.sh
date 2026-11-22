#!/bin/bash
# Download the suite's HDF5 files into $SUITE_DATA/hdf5 (where prep.py looks for them), one after another.
# usage: download.sh NAME...   (VIBE names from huggingface; glove/sift/nytimes from ann-benchmarks.com)
set -uo pipefail
D=${SUITE_DATA:-/home/user/suite-data}/hdf5
mkdir -p "$D"
for n in "$@"; do
  p=$D/$n.hdf5
  [ -f "$p" ] && { echo "$(date +%T) have $p"; continue; }
  case $n in glove-*|sift-*|nytimes-*) u=http://ann-benchmarks.com/$n.hdf5;; *) u=https://huggingface.co/datasets/vector-index-bench/vibe/resolve/main/$n.hdf5;; esac
  echo "$(date +%T) downloading $u"
  ok=0
  for attempt in 1 2 3 4; do
    if taskset -c 0-2 curl -sSL --fail -C - -o "$p.part" "$u"; then ok=1; break; fi
    echo "$(date +%T) attempt $attempt failed"; sleep $((attempt * 5))
  done
  [ $ok = 1 ] && mv "$p.part" "$p" && echo "$(date +%T) done $p ($(du -h "$p" | cut -f1))"
done
