#!/bin/bash
# Main replays on the prep data: run_main.sh NAME KIND=QFILE [KIND=QFILE ...]
# pc 2000 with every policy variant, then pc 1000, 4000, 8000 with the main arms; three seeds each.
set -e
G=/home/user/liminal/theory/program/less-work/gates/B-row-routers
P=/home/user/liminal-data/prep/$1; W=/home/user/liminal-data/work/gateB/$1; shift
QS=""; for q in "$@"; do QS="$QS --queries $q"; done
R="taskset -c 1 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 $G/routers_test.py --corpus $P/corpus.npy $QS \
   --partition-dir $P --nbr-file $P/nbr.npz --work $W --mem-gb 1.5 --seeds 3"
$R --per-cluster 2000 --variants --out $G/out/$(basename $P)_pc2000
$R --per-cluster 1000 --per-cluster 4000 --per-cluster 8000 --out $G/out/$(basename $P)_pcother
