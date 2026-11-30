#!/bin/bash
# The threshold query and the one-price stop with the centre code: LAION 9.65M rebuilt with the default options, each
# arm's one-price calibration made as the binding makes one by default (centre_code_paths), then today
# (opts::CENTRE_CODE_OFF) against the code, interleaved, single thread on one core: the approximate threshold query
# at the 1% thresholds, k-NN by the one-price stop at its dial, and today's stop at four psi (tables3.py).
# usage: BIN=... TEST=... WORK=... PREP=... sh run3.sh   (OUT and the cores may be overridden)
set -eu
BIN=${BIN:?set BIN to the liminal binary (target/release/liminal of this branch)}
TEST=${TEST:?set TEST to the liminal-index test binary of this branch (target/release/deps/liminal-<hash>)}
WORK=${WORK:?set WORK to the work directory holding index/ (a copy of the suite fit)}
PREP=${PREP:?set PREP to the prep directory of the dataset}
OUT=${OUT:-$(cd "$(dirname "$0")" && pwd)/results3}
BUILD_CORES=${BUILD_CORES:-2-11}
CORE=${CORE:-6}
mkdir -p "$OUT"
export OMP_NUM_THREADS=1
# the slot's hard limit: everything stops by 70 minutes from here (LIMIT_S), leaving a minute to report
START=$(date +%s)
LIMIT_S=${LIMIT_S:-4200}
date; free -g | head -2; uptime
# 1. the index, rebuilt with the default options (the library changed, so the one saved before is stale)
( cd "$WORK" && timeout --signal=TERM "$LIMIT_S" /usr/bin/time -v env RAYON_NUM_THREADS=10 taskset -c "$BUILD_CORES" "$BIN" --v2 --index index --rebuild ) > "$OUT/build.log" 2>&1
date
# 2. the calibrations (10 threads on the build cores), then the timings on one core: the test process runs on the
#    build cores while it calibrates and pins itself to CORE before it times (taskset on its own pid)
LEFT=$(( LIMIT_S - 60 - ($(date +%s) - START) ))
timeout --signal=TERM "$LEFT" env RAYON_NUM_THREADS=1 CC_INDEX="$WORK/index" CC_PREP="$PREP" CC_OUT="$OUT/paths" CC_REPS=3 CC_VIS=random-25 \
  CC_CAL_N=600 CC_CAL_THREADS=10 CC_CAL_SHARED=${CAL_SHARED:-0} CC_THR_NQ=${THR_NQ:-40} CC_THR_PSI=${THR_PSI:-1.5,2,2.5,3,4} CC_PIN="$CORE" \
  CC_OP_OFF=-3,-2,-1.5,-1,-0.5,0,0.5,1,1.5 CC_KNN_PSI=1.5,4.5,5.5,6.5 \
  taskset -c "$BUILD_CORES" "$TEST" centre_code_paths --ignored --nocapture > "$OUT/paths.log" 2>&1 || echo "the runs stopped (status $?): see $OUT/paths.log"
date
# each arm's calibration time, and whether the two calibrations are the same
grep -E 'calibrat' "$OUT/paths.log" || true
if cmp -s "$OUT/paths.cal-today.json" "$OUT/paths.cal-code.json"; then echo "the two calibrations are identical"; else echo "the two calibrations differ"; fi
