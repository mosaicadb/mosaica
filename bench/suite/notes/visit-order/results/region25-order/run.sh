#!/bin/bash
# run.sh DATASET SHORT [study_region_probe]: study_region_order (or the probe study) on a hard-linked copy of the
# dataset's fit (an index opened from a fit writes into its directory), niced and held to cores 0 to 7
set -e
DS=$1; S=$2
I=/home/joe/code/vexact-data/sc-study/idx/$DS
[ -d $I ] || cp -al /home/joe/code/vexact-data/suite/fit/$DS $I
cd /home/joe/code/vexact-sc/rust
CARGO_TARGET_DIR=/home/joe/code/vexact-sc-target CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 RAYON_NUM_THREADS=8 \
DIAG_DIR=$I DIAG_PREP=/home/joe/code/vexact-data/suite/prep/$DS DIAG_OUT=/home/joe/code/vexact-data/sc-study/out/$S \
nice -n 19 taskset -c 0-7 cargo test --release --lib -j 8 -- --ignored ${3:-study_region_order} --nocapture > /home/joe/code/vexact-data/sc-study/out/$S${3:+-probe}.log 2>&1
