#!/bin/bash
# run_ds.sh DS STUDYBIN: both builds' copies, constants timed on core 11, ab_orders back to back on core 11, study, clean up
set -uo pipefail
DS=$1; STUDY=$2
E=/home/joe/code/vexact-visitorder-env
S=/home/joe/code/vexact-data/suite
I=/home/joe/code/vexact-data/sampled/idx
R=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/results/sampled-width
AB=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/scripts/ab_orders.py
REVS="1fc22a5 7ac09e9"
echo "== $DS $(date +%T)"
for REV in $REVS; do
  X=$I/$DS-$REV
  rm -rf $X; cp -al $S/fit/$DS $X; rm -f $X/compute-constants.txt
  # encode (everything else: low priority, cores 0-7), then the constants timed alone on core 11
  nice -n 19 taskset -c 0-7 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X')" 2> $R/open-$DS-$REV.err
  rm -f $X/compute-constants.txt
  taskset -c 11 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X', core=11)" 2>> $R/open-$DS-$REV.err
  grep "measured constants" $R/open-$DS-$REV.err | tail -1 | cut -c1-200
done
for REV in $REVS; do
  echo "-- ab $REV $(date +%T)"
  SUITE_DATA=$S taskset -c 11 $E/b$REV/bin/python -I $AB $DS spread adaptive --psi 2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,8,9 --reps 3 --core 11 --index $I/$DS-$REV > $R/ab-knn-$DS-$REV.txt 2> $R/ab-knn-$DS-$REV.err
  echo "   exit $? $(date +%T)"
done
echo "-- study $(date +%T)"
DIAG_DIR=$I/$DS-7ac09e9 DIAG_PREP=$S/prep/$DS DIAG_SETS=none,random-1,random-25,region-1,region-25 DIAG_PSIS=4,5,6 nice -n 19 taskset -c 0-7 $STUDY study_sampled_width --ignored --nocapture --test-threads=1 > $R/study-$DS-7ac09e9.txt 2>&1
echo "   exit $? $(date +%T)"
du -sh $I/$DS-* 
rm -rf $I/$DS-*
echo "== done $DS $(date +%T)"
