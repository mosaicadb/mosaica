#!/bin/bash
# C3.sh: after C2, seeds 3 and 4 for the closest pair at each size: 1,000 and 1,500 at 1.18M, 500 and 700 at 0.3M,
# 300 and 500 at 0.1M.
E=/home/joe/code/liminal-leaves-env
until grep -q "C2\] done" $E/C2.log; do sleep 30; done
for sd in 3 4; do
  for S in 1000 1500; do $E/driveC.sh gv-1.18m $S $sd; done
  for S in 500 700; do $E/driveC.sh gv-0.3m $S $sd; done
  for S in 300 500; do $E/driveC.sh gv-0.1m $S $sd; done
done
echo "[C3] done"
