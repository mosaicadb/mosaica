#!/bin/bash
# After the review's fixes (batched screens, one stream for both arms): LAION 9.65M rebuilt with the final code and
# default options, then today (opts::CENTRE_CODE_OFF) against the code, interleaved, single thread on one core:
# approximate k-NN by today's stop on a psi grid (centre_code_profile; tables2.py reads results4/time.approx.csv), and
# the approximate threshold query at its 1% thresholds (centre_code_paths, no one-price stop; tables3.py reads
# results4/paths.paths.csv). The one-price stop is left out until its calibration's truth is fixed.
# usage: BIN=... TEST=... WORK=... PREP=... sh run4.sh   (OUT and the cores may be overridden)
set -eu
BIN=${BIN:?set BIN to the liminal binary (target/release/liminal of this branch)}
TEST=${TEST:?set TEST to the liminal-index test binary of this branch (target/release/deps/liminal-<hash>)}
WORK=${WORK:?set WORK to the work directory holding index/ (a copy of the suite fit)}
PREP=${PREP:?set PREP to the prep directory of the dataset}
OUT=${OUT:-$(cd "$(dirname "$0")" && pwd)/results4}
BUILD_CORES=${BUILD_CORES:-2-11}
CORE=${CORE:-6}
mkdir -p "$OUT"
export OMP_NUM_THREADS=1
date; free -g | head -2; uptime
# 1. the index, rebuilt with the default options
( cd "$WORK" && /usr/bin/time -v env RAYON_NUM_THREADS=10 taskset -c "$BUILD_CORES" "$BIN" --v2 --index index --rebuild ) > "$OUT/build.log" 2>&1
date
# 2. approximate k-NN, today's stop (also times the measured constants at open)
env RAYON_NUM_THREADS=1 CC_INDEX="$WORK/index" CC_PREP="$PREP" CC_OUT="$OUT/time" CC_REPS=3 CC_VIS=random-25 \
  CC_PSI=1.5,3,4.5,5,5.5,6,6.5 taskset -c "$CORE" "$TEST" centre_code_profile --ignored --nocapture > "$OUT/time.log" 2>&1
date
# 3. the approximate threshold query at the 1% thresholds, 40 queries (half of each kind)
env RAYON_NUM_THREADS=1 CC_INDEX="$WORK/index" CC_PREP="$PREP" CC_OUT="$OUT/paths" CC_REPS=3 CC_VIS=random-25 \
  CC_PATHS=threshold CC_THR_NQ=40 CC_THR_PSI=1.5,2.5,3.5 CC_PIN="$CORE" \
  taskset -c "$CORE" "$TEST" centre_code_paths --ignored --nocapture > "$OUT/paths.log" 2>&1
date
