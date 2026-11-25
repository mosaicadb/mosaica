#!/bin/bash
# B4.sh: after B3, the 9.65M 2,356 seed-1 arm again (its exact and approximate stages crashed three times under B3),
# then seeds 3 and 4 for the closest pair at 0.96M (1,000 and 1,500 rows a cluster).
E=/home/joe/code/liminal-leaves-env
until grep -q "B3\] done\|B3\] stopped" $E/B3.log; do sleep 30; done
$E/driveB2.sh lp-9.65m 2356 1; [ $? -eq 3 ] && { echo "[B4] stopped on disk"; exit 3; }
for sd in 3 4; do for S in 1000 1500; do
  $E/driveB2.sh lp-0.96m $S $sd; [ $? -eq 3 ] && { echo "[B4] stopped on disk"; exit 3; }
done; done
echo "[B4] done"
