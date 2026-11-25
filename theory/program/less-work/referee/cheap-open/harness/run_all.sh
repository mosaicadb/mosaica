#!/bin/bash
# run_all.sh IDXNAME DATA KINDS NQ : the referee's harness on a private copy of an open-cost index (vectors by link).
# Core 0, one thread. Outputs $W/out/IDXNAME_{kind}.jsonl; adversarial sets centre (a cluster's centre direction),
# row (a corpus row, in-corpus item query) and adv3 (a centre with the deterministic coordinates projected out).
W=/home/user/liminal-data/work/referee-cheap-open
export RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
NAME=$1; DATA=$2; KINDS=$3; NQ=${4:-1000}
B="taskset -c 0 $W/target/release/liminal --v2 --index $W/idx/$NAME --results $W/out/res --no-approx"
for k in $KINDS; do
  CHEAP_OUT=$W/out/${NAME}_$k.jsonl CHEAP_CL=16 $B --queries /home/user/liminal-data/prep/$DATA/q_$k.npy cheap --nq $NQ | grep "cheap\] query" | tail -1
done
CHEAP_OUT=$W/out/${NAME}_centre.jsonl CHEAP_CL=4 CHEAP_ADV=1 $B cheap --nq 300 | tail -1
CHEAP_OUT=$W/out/${NAME}_row.jsonl    CHEAP_CL=4 CHEAP_ADV=2 $B cheap --nq 300 | tail -1
CHEAP_OUT=$W/out/${NAME}_adv3.jsonl   CHEAP_CL=4 CHEAP_ADV=3 $B cheap --nq 300 | tail -1
echo ALLDONE $NAME
