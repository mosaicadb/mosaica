#!/bin/bash
# driveC.sh DS S SEED: study C (GloVe, suite leaves-glove, fit5.sh), as driveB2.sh, with the query types split across processes because the branch's wheel
# segfaults at random in run_cluster on some plain-cluster indexes (logs/thr-*.log, dmesg), and the base revision's
# wheel (venv-base, ce07b42a3) did not in the same window; both build the same index from a fit (same store hash) and
# run the same code for clusters without leaves. Approximate queries with the branch's wheel (two tries),
# then with the base wheel if still missing; exact and threshold queries with the base wheel. logs/C-wheels.txt records which.
E=/home/joe/code/liminal-leaves-env
DS=$1; S=$2; SD=$3; AN=${4:-}
A=vx-c$S-s$SD; F=$E/data/fit-c$S-s$SD/$DS
N=$(python3 -c "import json;print(json.load(open('$E/data/prep/$DS/meta.json'))['N'])")
G=$(( N * 1100 / 1000000000 + 1 ))
f=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
echo "[B] $(date +%H:%M) $DS $A: $f GB free, needs $(( 2 * G )) + 8"
[ "$f" -lt $(( 2 * G + 8 )) ] && { echo "[B] STOP: disk"; exit 3; }
R=$E/bench/suite/results/leaves-glove/$DS/$A.csv
has() { [ -s $R ] && grep -q "^$DS,$1," $R; }
if has exact && has approx && has threshold; then echo "[B] $A on $DS: already run"; exit 0; fi
$E/fit5.sh $DS fit-c$S-s$SD $S $(( 20261112 + SD )) || { echo "[B] fit failed"; exit 1; }
K=$(python3 -c "import json;print(json.load(open('$F/meta.json'))['K'])")
if [ "$AN" = a ] || [ "$K" -gt 4096 ]; then taskset -c 0-10 $E/target/release/anchors-tool $F; fi
cd $E/bench/suite
stage() {  # venv types tries
  for try in $(seq 1 $3); do
    L=$E/logs/C-$DS-$A-$2-$1-try$try.log
    $E/$1/bin/python -I run.py leaves-glove --stages run --datasets $DS --systems $A --types $2 --core 11 --build-cores 0-10 --data $E/data > $L 2>&1
    grep -E ': done|Traceback|failed' $L | cut -c1-160
    if grep -q "$A on $DS: done" $L; then echo "$DS $A $2 $1 try$try" >> $E/logs/C-wheels.txt; return 0; fi
    echo "[B] $A on $DS ($2, $1) not done on try $try"
  done
  return 1
}
has approx || stage venv approx 3
has exact || stage venv-base exact 5
has approx || stage venv-base approx 2
has threshold || stage venv-base threshold 5
rm -rf $E/data/fit-c$S-s$SD $E/data/work/$DS/$A
