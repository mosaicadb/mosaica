#!/bin/bash
# check_patches.sh PATCH... : each patch applied alone to a clean copy of the repository's source (crates/, Cargo.*),
# then `cargo check` and `cargo build --release` of the library (core 1, one job; own target directory). Prints
# APPLY/CHECK results per patch. Never touches the repository.
W=/home/user/liminal-data/work/open-cost/patchcheck
mkdir -p $W
export CARGO_TARGET_DIR=$W/target CARGO_BUILD_JOBS=1 RUSTFLAGS="-C target-cpu=native"
for p in "$@"; do
  b=$(basename $p .diff)
  rm -rf $W/src; mkdir -p $W/src
  (cd /home/user/liminal && tar cf - --exclude=target Cargo.toml Cargo.lock crates python/src python/Cargo.toml) | (cd $W/src && tar xf -)
  if (cd $W/src && patch -p1 --dry-run -s < $p > /dev/null && patch -p1 -s < $p); then echo "$b APPLY ok"; else echo "$b APPLY FAILED"; continue; fi
  if (cd $W/src && taskset -c 1 cargo build --release --offline -p liminal-index 2>&1 | tail -3 | grep -q "Finished"); then echo "$b BUILD ok"; else echo "$b BUILD FAILED"; (cd $W/src && taskset -c 1 cargo build --release --offline -p liminal-index 2>&1 | grep -E "^error" -A6 | head -30); fi
done
