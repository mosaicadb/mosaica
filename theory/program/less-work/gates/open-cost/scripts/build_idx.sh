#!/bin/bash
# build_idx.sh DATA PC SEED : an index as the harness's run_lib.py builds it (fit.py --basis dual, then the Rust encode),
# into /home/user/liminal-data/work/open-cost/idx/DATA_pcPC_sSEED, on the cores in $CORES (default 1), 1 thread.
# NGROUPS=G (env; GROUPS is a read-only bash variable, so the first version of this script never passed it) fits G groups instead of the rule by N (suffix _gG). The CLI is the harness's native build (read-only use); the fit's Xs.npy is deleted after the encode, as run_lib does.
set -e
DATA=$1; PC=$2; SEED=$3
REPO=/home/user/liminal
OUT=/home/user/liminal-data/work/open-cost/idx/${DATA}_pc${PC}_s${SEED}${NGROUPS:+_g$NGROUPS}
CLI=/home/user/liminal-data/work/harness/target/release/liminal
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
mkdir -p $OUT
QS=""
if [ "$DATA" = laion ]; then QS="--query-sample /home/user/liminal-data/prep/laion/qtrain_text.npy"; fi
t0=$(date +%s)
taskset -c ${CORES:-1} python3 $REPO/crates/liminal/tools/fit.py /home/user/liminal-data/prep/$DATA/corpus.npy $OUT \
  --metric angular --basis dual --per-cluster $PC --seed $((1000 + SEED)) $QS ${NGROUPS:+--groups $NGROUPS} > $OUT/fit.log 2>&1
t1=$(date +%s)
taskset -c ${CORES:-1} $CLI --v2 --index $OUT --rebuild > $OUT/rebuild.log 2>&1
t2=$(date +%s)
rm -f $OUT/Xs.npy
echo "{\"data\": \"$DATA\", \"pc\": $PC, \"seed\": $SEED, \"fit_s\": $((t1 - t0)), \"encode_s\": $((t2 - t1))}" > $OUT/build.json
echo built $OUT fit $((t1 - t0)) s encode $((t2 - t1)) s
