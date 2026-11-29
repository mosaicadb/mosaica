#!/bin/bash
# Phase 3 (PLAN.md): the support table timed in the library, on the timing machine (not a shared or cloud machine).
# Three arms on one fit per seed (bench/suites.py, suite anchors-10m), so they differ only in the table:
#   liminal          the fit's own anchors: its 3,106 centres (a K x K table, the default at 9.65M)
#   liminal-anchors  1,024 k-means anchors of the centre directions
#   liminal-notable  no table (BuildOptions::no_table: every cluster cut from its centre's bound alone)
# on scale-size's laion-p10-10m (100 text and 100 image queries, unfiltered): exact k-NN at k = 10, threshold queries at
# shares 1e-4 and 1e-2, approximate k-NN on the compare suite's psi grid. Seeds 1 to 3 of the fit, each fitted as the
# bench's adapter fits (crates/liminal/tools/fit.py --basis dual with the learn sample), then the three arms built,
# reopened and timed by the suite, their results moved to results/phase3/s<seed>/.
#
# Needs: the suite's prep of laion-p10-10m under DATA (bench/run.py scale-size --stages prep --datasets laion-p10-10m),
# pyliminal built from this branch into the Python that runs the suite (python/: maturin), and about 25 GB free on DATA
# for one fit and its three indexes at a time.
# usage: research/anchors-from-centres/phase3.sh DATA [CORE] [BUILD_CORES] [SEEDS]
#   e.g. phase3.sh ~/data 11 0-10 "1 2 3"   (the cores study B used on the Ryzen 9 5900X)
set -euo pipefail
DATA=$(realpath "$1"); CORE=${2:-11}; BUILD=${3:-0-10}; SEEDS=${4:-"1 2 3"}
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
DS=laion-p10-10m; PREP=$DATA/prep/$DS
PY=${PYTHON:-python3}
[ -f "$PREP/learn.npy" ] || { echo "no prep of $DS under $DATA (bench/run.py scale-size --stages prep --datasets $DS)"; exit 1; }
CORPUS=$PREP/corpus32.npy; [ -f "$CORPUS" ] || CORPUS=$PREP/corpus16.npy
for S in $SEEDS; do
  FIT=$DATA/fit-anchors/$DS
  rm -rf "$FIT"; mkdir -p "$(dirname "$FIT")"
  echo "[phase3] seed $S: fit $(date)"
  OPENBLAS_NUM_THREADS=11 OMP_NUM_THREADS=11 taskset -c "$BUILD" $PY -I "$REPO/crates/liminal/tools/fit.py" "$CORPUS" "$FIT" \
    --metric angular --basis dual --query-sample "$PREP/learn.npy" --seed "$((20261112 + S - 1))" > "$HERE/results/phase3-fit-s$S.log" 2>&1
  echo "[phase3] seed $S: suite $(date)"
  (cd "$REPO/bench" && $PY -I run.py anchors-10m --stages run,report --datasets $DS --data "$DATA" \
     --core "$CORE" --build-cores "$BUILD")
  mkdir -p "$HERE/results/phase3/s$S"
  cp -r "$REPO/bench/results/anchors-10m/." "$HERE/results/phase3/s$S/"
  rm -rf "$REPO/bench/results/anchors-10m" "$FIT"
  echo "[phase3] seed $S done $(date); $(df -BG --output=avail "$DATA" | tail -1) free"
done
echo "[phase3] done"
