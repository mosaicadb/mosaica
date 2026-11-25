#!/bin/bash
# run_r4.sh DS [ARMS...]: arms back to back on core 11, each on its own copy of the fit (opened once beforehand,
# constants timed alone on core 11); arms: 1fc22a5, ef8ae58-lp3, ef8ae58-lo15, d999606 (default: all four)
set -uo pipefail
DS=$1; shift
ARMS=${*:-"1fc22a5 ef8ae58-lp3 ef8ae58-lo15 d999606"}
E=/home/joe/code/vexact-visitorder-env
S=/home/joe/code/vexact-data/suite
I=/home/joe/code/vexact-data/sampled/idx
R=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/results/rand-sample
T=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/results/level-psi-r
AB=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/scripts/ab_orders.py
echo "== $DS $(date +%T): $ARMS"
for REV in $(for a in $ARMS; do echo ${a%%-*}; done | sort -u); do
  X=$I/$DS-$REV
  [ -d $X ] && [ -f $X/compute-constants.txt ] && continue
  rm -rf $X; cp -al $S/fit/$DS $X; rm -f $X/compute-constants.txt
  nice -n 19 taskset -c 0-7 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X')" 2> $R/open-$DS-$REV.err
  rm -f $X/compute-constants.txt
  taskset -c 11 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X', core=11)" 2>> $R/open-$DS-$REV.err
done
for NAME in $ARMS; do
  REV=${NAME%%-*}
  case $NAME in *-lp3) FL="--level-psi 3";; *-lo15) FL="--level-psi-offset 1.5";; *) FL="";; esac
  echo "-- ab $NAME $(date +%T)"
  SUITE_DATA=$S taskset -c 11 $E/b$REV/bin/python -I $AB $DS spread adaptive --psi 2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,8,9 --reps 3 --core 11 --index $I/$DS-$REV $FL > $R/ab-knn-$DS-$NAME.txt 2> $R/ab-knn-$DS-$NAME.err
  echo "   exit $? $(date +%T)"
done
echo "== timed runs done $DS $(date +%T)"
B=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/scripts/builds_table.py
{ for last in ef8ae58-lp3 ef8ae58-lo15; do python3 -I $B $R d999606,1fc22a5,$last --targets 0.9,0.95,0.99 --datasets $DS | sed -n '/^== k-NN/,/^$/p'; done; } > $T/$DS-table.txt 2>&1
