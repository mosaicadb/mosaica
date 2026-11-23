#!/bin/bash
# Final benchmark: base (e27453a) against the integration tip, AVX2 primary, own constants retimed, two runs each.
set -u
cd /home/user/ann-work
R=results/final
TIP=${TIP:-b52b861}
git -C wt/int checkout -q --detach "$TIP"
echo "tip $(git -C wt/int log --oneline -1)" > $R/tip.txt
taskset -c 0-2 infra/build_wheel.sh /home/user/ann-work/wt/int /home/user/ann-work/venv-final-avx2 avx2 > $R/wheel-avx2.txt 2>&1 || { echo "wheel failed"; exit 1; }
taskset -c 0-2 infra/build_wheel.sh /home/user/ann-work/wt/int /home/user/ann-work/venv-final-native native > $R/wheel-native.txt 2>&1 || echo "native wheel failed" >> $R/wheel-native.txt
( cd wt/int/rust && CARGO_BUILD_JOBS=2 RUSTFLAGS="-C target-cpu=native" CARGO_TARGET_DIR=/home/user/ann-work/int/target-native taskset -c 0-2 cargo test --release > /home/user/ann-work/$R/test-native.txt 2>&1; echo "exit $?" >> /home/user/ann-work/$R/test-native.txt )
for run in 1 2; do
  for ds in yahoo-minilm-384-normalized laion-clip-512-normalized arxiv-nomic-768-normalized inaturalist-resnet-2048-cosine glove-100-angular; do
    infra/ab.sh $ds venv-base-avx2 venv-final-avx2 --retime --out $R/ab-$ds-$run.txt > $R/ab-$ds-$run.log 2>&1
  done
done
for ds in yahoo-minilm-384-normalized laion-clip-512-normalized arxiv-nomic-768-normalized; do
  infra/ab.sh $ds venv-base-avx2 venv-final-avx2 --exact --out $R/exact-$ds.txt > $R/exact-$ds.log 2>&1
done
infra/ab.sh yahoo-minilm-384-normalized venv-base-native venv-final-native --retime --out $R/ab-native-yahoo.txt > $R/ab-native-yahoo.log 2>&1
echo done > $R/done.txt
