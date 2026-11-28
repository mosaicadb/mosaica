#!/bin/bash
# build_idx.sh DATA : a library index as item 4's build_idx.sh makes one (fit.py --basis dual --per-cluster by-n
# --seed 1000, LAION with --query-sample qtrain_text.npy, then this worktree's CLI encode), into
# /home/user/liminal-data/idx/filt1-DATA-pcby-n-s0. Each heavy step through /home/user/liminal-data/heavy. Xs.npy is
# kept until the end of the study (pyliminal rebuilds from it if it finds the saved index stale).
set -e
DATA=$1
REPO=$(cd "$(dirname "$0")/../../../../.." && pwd)
OUT=/home/user/liminal-data/idx/filt1-${DATA}-pcby-n-s0
CLI=$REPO/target/release/liminal
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
mkdir -p $OUT
QS=""
if [ "$DATA" = laion ]; then QS="--query-sample /home/user/liminal-data/prep/laion/qtrain_text.npy"; fi
t0=$(date +%s)
/home/user/liminal-data/heavy python3 $REPO/crates/liminal/tools/fit.py /home/user/liminal-data/prep/$DATA/corpus.npy $OUT \
  --metric angular --basis dual --per-cluster by-n --seed 1000 $QS > $OUT/fit.log 2>&1
t1=$(date +%s)
/home/user/liminal-data/heavy $CLI --v2 --index $OUT --rebuild > $OUT/rebuild.log 2>&1
t2=$(date +%s)
echo "{\"data\": \"$DATA\", \"fit_s\": $((t1 - t0)), \"encode_s\": $((t2 - t1))}" > $OUT/build.json
echo built $OUT fit $((t1 - t0)) s encode $((t2 - t1)) s
