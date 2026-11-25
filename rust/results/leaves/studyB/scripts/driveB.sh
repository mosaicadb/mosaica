#!/bin/bash
# driveB.sh DS S SEED [a]: study B's arm vx-bS[a]-sSEED at DS: fit S rows a cluster with the fit seed 20261112 + SEED,
# the default anchors written into it when "a" is given (or when the fit has more than 4,096 clusters), built and timed
# by the suite (leaves-val: 2,000 approximate queries, 200 exact and threshold), then its index and fit deleted.
E=/home/joe/code/liminal-leaves-env
DS=$1; S=$2; SD=$3; AN=${4:-}
A=vx-b$S$AN-s$SD; F=$E/data/fit-b$S$AN-s$SD/$DS
N=$(python3 -c "import json;print(json.load(open('$E/data/prep/$DS/meta.json'))['N'])")
G=$(( N * 1100 / 1000000000 + 1 ))
f=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
echo "[B] $(date +%H:%M) $DS $A: $f GB free, needs $(( 2 * G )) + 8"
[ "$f" -lt $(( 2 * G + 8 )) ] && { echo "[B] STOP: disk"; exit 3; }
if [ -s $E/bench/suite/results/leaves-val/$DS/$A.csv ] && grep -q "^$A,ok" $E/bench/suite/results/leaves-val/$DS/builds.csv 2>/dev/null; then echo "[B] $A on $DS: already run"; exit 0; fi
$E/fit4.sh $DS fit-b$S$AN-s$SD $S $(( 20261112 + SD )) || { echo "[B] fit failed"; exit 1; }
K=$(python3 -c "import json;print(json.load(open('$F/meta.json'))['K'])")
if [ "$AN" = a ] || [ "$K" -gt 4096 ]; then taskset -c 0-10 $E/target/release/anchors-tool $F; fi
cd $E/bench/suite
for try in 1 2; do
  $E/venv/bin/python -I run.py leaves-val --stages run --datasets $DS --systems $A --core 11 --build-cores 0-10 --data $E/data > $E/logs/B-$DS-$A-try$try.log 2>&1
  grep -E ': done|Traceback|failed' $E/logs/B-$DS-$A-try$try.log | cut -c1-160
  grep -q "$A on $DS: done" $E/logs/B-$DS-$A-try$try.log && break
  echo "[B] $A on $DS not done on try $try; repeating (a crash?)"
done
rm -rf $E/data/fit-b$S$AN-s$SD
