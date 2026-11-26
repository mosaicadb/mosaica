#!/bin/sh
# Step A: profile one index's approximate k-NN at the psi grid points bracketing recall 0.9 / 0.95 / 0.99.
#   run_prof.sh INDEX DATA KIND [NQ] [PASSES]
# Needs the index's lw.py counts cache (run `lw.py counts INDEX@$PY` first: it also does the index's first open, which
# times the cost constants, on the quiet machine). Holds TIME.lock and BUILD.lock (exclusive) on core 3, one thread.
set -e
IDX=$1; DATA=$2; KIND=$3; NQ=${4:-1000}; PASSES=${5:-3}
PY=/home/user/liminal-data/venv/item6/bin/python
HERE=$(cd "$(dirname "$0")" && pwd)
FP=$($PY -c "import pyliminal; print(pyliminal.lib_fingerprint())")
C=/home/user/liminal-data/bench/counts/${IDX}__m0__${FP}__${KIND}.json
PSIS=$(python3 "$HERE/brackets.py" "$C")
OUT=/home/user/liminal-data/work/item6/prof
mkdir -p $OUT
echo "$(date +%T) $IDX $KIND psis $PSIS"
flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 \
  env RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  $PY -I "$HERE/prof6.py" /home/user/liminal-data/idx/$IDX $DATA $KIND "$PSIS" $NQ $PASSES > $OUT/${IDX}__${KIND}.json
echo "$(date +%T) done $OUT/${IDX}__${KIND}.json"
