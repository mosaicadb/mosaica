#!/bin/bash
# The 4.82M exact k-NN check: pc4000 with and without leaves timed again by the suite (the first run kept aside),
# then knn2 split into seed, sweep and selection on both indexes, alternately, on core 11.
set -uo pipefail
E=/home/joe/code/liminal-leaves-env; DS=laion-p10-5m; R=$E/bench/suite/results/leaves-size/$DS
until grep -q '\[phase2b\]' $E/phase2b.log; do sleep 10; done
mkdir -p $E/results-5m-first && cp $R/vx-pc4000.csv $R/vx-pc4000-leaves.csv $R/builds.csv $E/results-5m-first/
$E/fit.sh $DS 4000 || exit 1
cd $E/bench/suite
for A in vx-pc4000 vx-pc4000-leaves; do
  $E/venv/bin/python -I run.py leaves-size --stages run --datasets $DS --systems $A --core 11 --build-cores 0-10 --data $E/data --keep-work --types exact 2>&1 | tail -3
done
Q=$E/data/prep/$DS/queries.npy
for round in 1 2; do
  for A in vx-pc4000 vx-pc4000-leaves; do
    echo "$A round $round text: $(taskset -c 11 $E/target/release/knnprobe $E/data/work/$DS/$A/index $Q 0 100 3)"
    echo "$A round $round image: $(taskset -c 11 $E/target/release/knnprobe $E/data/work/$DS/$A/index $Q 100 200 3)"
  done
done
rm -rf $E/data/work/$DS $E/data/fit-pc4000/$DS
echo "[ab5m] done; $(df -BG --output=avail / | tail -1) free"
