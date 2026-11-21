#!/bin/bash
# run_r.sh DS: 1fc22a5, ef8ae58 at level_psi 3 and at level_psi max(0, psi - 1.5), back to back on core 11
set -uo pipefail
DS=$1
E=/home/joe/code/vexact-visitorder-env
S=/home/joe/code/vexact-data/suite
I=/home/joe/code/vexact-data/sampled/idx
R=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/results/rand-sample
AB=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/scripts/ab_orders.py
echo "== $DS $(date +%T)"
for REV in 1fc22a5 ef8ae58; do
  X=$I/$DS-$REV
  rm -rf $X; cp -al $S/fit/$DS $X; rm -f $X/compute-constants.txt
  nice -n 19 taskset -c 0-7 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X')" 2> $R/open-$DS-$REV.err
  rm -f $X/compute-constants.txt
  taskset -c 11 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X', core=11)" 2>> $R/open-$DS-$REV.err
done
for RUN in "1fc22a5 1fc22a5" "ef8ae58 ef8ae58-lp3 --level-psi 3" "ef8ae58 ef8ae58-lo15 --level-psi-offset 1.5"; do
  set -- $RUN; REV=$1; NAME=$2; shift 2
  echo "-- ab $NAME $(date +%T)"
  SUITE_DATA=$S taskset -c 11 $E/b$REV/bin/python -I $AB $DS spread adaptive --psi 2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,8,9 --reps 3 --core 11 --index $I/$DS-$REV "$@" > $R/ab-knn-$DS-$NAME.txt 2> $R/ab-knn-$DS-$NAME.err
  echo "   exit $? $(date +%T)"
done
echo "== timed runs done $DS $(date +%T)"
