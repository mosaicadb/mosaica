#!/bin/bash
# C1.sh: study C on GloVe, seeds 0 to 2 (seed-major, so the seeds' runs spread over the night), every size, S from 500
# to 3,000.
E=/home/joe/code/liminal-leaves-env
for sd in 0 1 2; do for ds in gv-0.1m gv-0.3m gv-1.18m; do for S in 500 700 1000 1500 2000 3000; do
  $E/driveC.sh $ds $S $sd; [ $? -eq 3 ] && { echo "[C1] stopped on disk"; exit 3; }
done; done; done
echo "[C1] done"
