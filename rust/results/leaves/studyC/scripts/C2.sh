#!/bin/bash
# C2.sh: after C1, 300-row clusters at 0.1M (seeds 0 to 2): 500 was the smallest S tried and the best there.
E=/home/joe/code/liminal-leaves-env
until grep -q "C1\] done\|C1\] stopped" $E/C1.log; do sleep 30; done
for sd in 0 1 2; do $E/driveC.sh gv-0.1m 300 $sd; done
echo "[C2] done"
