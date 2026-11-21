#!/bin/bash
# The dumps for the sample-when-needed replay, from this branch's study tests (target-replay), cores 0-7 at nice 19.
# Per index (iNaturalist at its pinned groups and at 1, yahoo, LAION at 64 and at 8): a hard-linked copy of the fit,
# study_width_decomp (which builds its index first) on the benchmark queries (30 clusters, true 10); for the indexes the suite's
# rand-dump lacks (inat-g, laion-g), study_layered_dump of the benchmark queries at every level (20 clusters); and the
# training dumps (deterministic levels, 20 clusters) of 400 corpus rows and 400 held-out real queries (train_preps.py).
set -uo pipefail
S=/home/joe/code/vexact-data/suite; W=/home/joe/code/vexact-data/sampled; E=/home/joe/code/vexact-visitorder-env
BIN=$(ls -t $E/target-replay/release/deps/vexact-* | grep -v "\.d$" | head -1)
O=$W/dump; mkdir -p $O $W/idx
run() { (cd /home/joe/code/vexact-sampled/rust && env RAYON_NUM_THREADS=8 "$@" nice -n 19 taskset -c 0-7 $BIN --ignored --nocapture --exact $TEST 2>&1 | grep -v "^  \|^$\|^running\|^test ") ; }
for spec in "fit inaturalist-resnet-2048-cosine inat" "fit-g inaturalist-resnet-2048-cosine inat-g" "fit yahoo-minilm-384-normalized yahoo" "fit laion-clip-512-normalized laion" "fit-g laion-clip-512-normalized laion-g"; do
  set -- $spec
  I=$W/idx/$3; rm -rf "$I"; cp -al $S/$1/$2 $I
  cp $S/$1/$2/grp.npy $O/$3.grp.npy
  TEST=v2::e2e::study_width_decomp run DIAG_DIR=$I DIAG_PREP=$S/prep/$2 DIAG_OUT=$O/$3.decomp.txt DIAG_M=30 DIAG_K=10 > $O/$3.decomp.log
  echo "$(date +%T) $3 decomp"
  if [ $3 = inat-g ] || [ $3 = laion-g ]; then
    TEST=v2::e2e::study_layered_dump run DIAG_DIR=$I DIAG_PREP=$S/prep/$2 DIAG_SET=none DIAG_OUT=$O/$3-test DIAG_M=20 DIAG_LEVELS=99 > $O/$3-test.log
    cp $O/$3.grp.npy $O/$3-test.grp.npy
  fi
  for tr in data real; do
    TEST=v2::e2e::study_layered_dump run DIAG_DIR=$I DIAG_PREP=$W/prep/$2-$tr DIAG_SET=none DIAG_OUT=$O/$3-$tr DIAG_M=20 DIAG_LEVELS=2 > $O/$3-$tr.log
    cp $O/$3.grp.npy $O/$3-$tr.grp.npy
  done
  echo "$(date +%T) $3 dumps"
  rm -rf "$I"
  df -h / | tail -1
done
echo "$(date +%T) ALL DONE"
