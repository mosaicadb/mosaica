#!/bin/bash
# The widening-4 measurements: LAION 9.65M rebuilt by this branch with the default options (the centre code on, 32 B
# over at most 128 directions), then today's path (opts::CENTRE_CODE_OFF) against the code at its default widening of
# 4, interleaved on the same index, single thread on one core, on a psi grid fine enough to compare time at matched
# recall (tables2.py). usage: sh run2.sh   (BIN, TEST, WORK, PREP, OUT and the cores may be overridden)
set -eu
BIN=${BIN:?set BIN to the liminal binary (target/release/liminal of this branch)}
TEST=${TEST:?set TEST to the liminal-index test binary of this branch (target/release/deps/liminal-<hash>)}
WORK=${WORK:?set WORK to the work directory holding index/ (a copy of the suite fit)}
PREP=${PREP:?set PREP to the prep directory of the dataset}
OUT=${OUT:-$(cd "$(dirname "$0")" && pwd)/results2}
BUILD_CORES=${BUILD_CORES:-2-11}
CORE=${CORE:-6}
mkdir -p "$OUT"
export OMP_NUM_THREADS=1
date; free -g | head -2; uptime
# 1. the index, rebuilt with the default options (the library changed, so the one saved before is stale)
( cd "$WORK" && /usr/bin/time -v env RAYON_NUM_THREADS=10 taskset -c "$BUILD_CORES" "$BIN" --v2 --index index --rebuild ) > "$OUT/build.log" 2>&1
date
# 2. today against the code at widening 4 (the defaults), unfiltered and random-25 (also times the measured constants)
env RAYON_NUM_THREADS=1 CC_INDEX="$WORK/index" CC_PREP="$PREP" CC_OUT="$OUT/time" CC_REPS=3 CC_VIS=random-25 \
  CC_PSI=1.5,3,4,4.5,5,5.25,5.5,5.75,6,6.5 taskset -c "$CORE" "$TEST" centre_code_profile --ignored --nocapture > "$OUT/time.log" 2>&1
date
