#!/bin/bash
# The measurements of research/centre-own-codes/REPORT.md, in one quiet slot: build LAION 9.65M with the centre code
# from the suite's fit (10 threads), then single-thread counts and timings pinned to one core.
# usage: BIN=... TEST=... WORK=... PREP=... sh run.sh   (OUT and the cores may be overridden)
set -eu
BIN=${BIN:?set BIN to the liminal binary (target/release/liminal of this branch)}
TEST=${TEST:?set TEST to the liminal-index test binary of this branch (target/release/deps/liminal-<hash>)}
WORK=${WORK:?set WORK to the work directory holding index/ (a copy of the suite fit)}
PREP=${PREP:?set PREP to the prep directory of the dataset}
OUT=${OUT:-$(cd "$(dirname "$0")" && pwd)/results}
BUILD_CORES=${BUILD_CORES:-2-11}
CORE=${CORE:-6}
mkdir -p "$OUT"
export OMP_NUM_THREADS=1
date; free -g | head -2
# 1. the index: the fit re-encoded with the centre code at 32 bytes a centre
if [ ! -f "$WORK/index/encoded/centre_code.bin" ]; then
  ( cd "$WORK" && /usr/bin/time -v env RAYON_NUM_THREADS=10 taskset -c "$BUILD_CORES" "$BIN" --v2 --index index --rebuild --centre-code 32 ) > "$OUT/build.log" 2>&1
fi
date
run() { env RAYON_NUM_THREADS=1 CC_INDEX="$WORK/index" CC_PREP="$PREP" "$@" taskset -c "$CORE" "$TEST" centre_code_profile --ignored --nocapture; }
# 2. counts: code lengths and widenings, unfiltered and random-25 (also times the measured constants at open)
run CC_OUT="$OUT/counts" CC_TIME=0 CC_VIS=random-25 CC_VARIANTS=16x32,16x64,24x64,32x64,32x128,48x128,64x128 CC_CPSI=q,2,2.5,3,4 > "$OUT/counts.log" 2>&1
date
# 3. timings: today against the code, approximate k-NN at every psi, unfiltered and random-25; exact k-NN k = 10 at random-25
run CC_OUT="$OUT/time" CC_REPS=3 CC_VIS=random-25 CC_VARIANTS=16x64,32x128,64x128 CC_CPSI=q,3 CC_EXACT=100 > "$OUT/time.log" 2>&1
date
# 4. a few unfiltered exact queries
run CC_OUT="$OUT/exact-none" CC_REPS=3 CC_APPROX=0 CC_EXACT=5 > "$OUT/exact-none.log" 2>&1
date
