#!/bin/bash
# study_w_rule (this branch, target-replay) per index on the benchmark queries and on the 400 corpus-row queries, first
# 20 clusters each (the replay's); cores 0-7 at nice 19. usage: w_rule.sh [NAME ...] (default all five)
set -uo pipefail
S=/home/joe/code/vexact-data/suite; W=/home/joe/code/vexact-data/sampled; E=/home/joe/code/vexact-visitorder-env
BIN=$(ls -t $E/target-replay/release/deps/vexact-* | grep -v "\.d$" | head -1)
O=$W/dump; mkdir -p $O $W/idx
run() { (cd /home/joe/code/vexact-sampled/rust && env RAYON_NUM_THREADS=8 "$@" nice -n 19 taskset -c 0-7 $BIN --ignored --nocapture --exact v2::e2e::study_w_rule 2>&1 | grep -v "^  \|^$\|^running\|^test ") ; }
declare -A SPEC=([inat]="fit inaturalist-resnet-2048-cosine" [inat-g]="fit-g inaturalist-resnet-2048-cosine" [yahoo]="fit yahoo-minilm-384-normalized" [laion]="fit laion-clip-512-normalized" [laion-g]="fit-g laion-clip-512-normalized")
for name in ${@:-inat inat-g yahoo laion laion-g}; do
  set -- ${SPEC[$name]}
  I=$W/idx/$name; rm -rf "$I"; cp -al $S/$1/$2 $I
  run DIAG_DIR=$I DIAG_PREP=$S/prep/$2 DIAG_OUT=$O/w-$name-test.txt DIAG_M=20 > $O/w-$name-test.log
  run DIAG_DIR=$I DIAG_PREP=$W/prep/$2-data DIAG_OUT=$O/w-$name-data.txt DIAG_M=20 > $O/w-$name-data.log
  rm -rf "$I"
  echo "$(date +%T) $name"
done
echo "$(date +%T) ALL DONE"
