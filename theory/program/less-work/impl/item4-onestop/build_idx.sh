#!/bin/bash
# build_idx.sh DATA PC : a library index as gates/open-cost/scripts/build_idx.sh makes one (fit.py --basis dual, LAION
# with --query-sample qtrain_text.npy, then the CLI's encode), PC rows a cluster
# (a number, or by-n for the library's default rule), into /home/user/liminal-data/idx/item4-DATA-pcPC-sSEED (env SEED, default 0; fit --seed 1000 + SEED).
# Cores 0-2, one thread, each heavy step through /home/user/liminal-data/heavy (CONVENTIONS 65233b5). Xs.npy is kept (pyliminal rebuilds from it if it finds the saved index stale). The CLI is this worktree's release build.
set -e
DATA=$1; PC=$2
REPO=$(cd "$(dirname "$0")/../../../../.." && pwd)
SEED=${SEED:-0}
OUT=/home/user/liminal-data/idx/item4-${DATA}-pc${PC}-s${SEED}
CLI=$REPO/target/release/liminal
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
mkdir -p $OUT
QS=""
if [ "$DATA" = laion ]; then QS="--query-sample /home/user/liminal-data/prep/laion/qtrain_text.npy"; fi
t0=$(date +%s)
/home/user/liminal-data/heavy python3 $REPO/crates/liminal/tools/fit.py /home/user/liminal-data/prep/$DATA/corpus.npy $OUT \
  --metric angular --basis dual --per-cluster $PC --seed $((1000 + SEED)) $QS > $OUT/fit.log 2>&1
t1=$(date +%s)
# wait for this worktree's CLI build (cargo log ends in 'exit 0')
until grep -q '^exit 0' /home/user/liminal-data/work/item4/cargo_cli.log 2>/dev/null; do sleep 20; done
/home/user/liminal-data/heavy $CLI --v2 --index $OUT --rebuild > $OUT/rebuild.log 2>&1
t2=$(date +%s)
echo "{\"data\": \"$DATA\", \"pc\": \"$PC\", \"seed\": $SEED, \"fit_s\": $((t1 - t0)), \"encode_s\": $((t2 - t1))}" > $OUT/build.json
echo built $OUT fit $((t1 - t0)) s encode $((t2 - t1)) s
