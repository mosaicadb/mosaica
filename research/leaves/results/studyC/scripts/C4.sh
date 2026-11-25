#!/bin/bash
# C4.sh: after C3, 200-row clusters at 0.1M (seeds 0 to 2): 300 was the best there, below 500.
E=/home/joe/code/liminal-leaves-env
until grep -q "C3\] done" $E/C3.log; do sleep 30; done
for sd in 0 1 2; do $E/driveC.sh gv-0.1m 200 $sd; done
echo "[C4] done"
