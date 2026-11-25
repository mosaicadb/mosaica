#!/bin/bash
E=/home/joe/code/liminal-leaves-env
until grep -q "B1\] done" $E/B1.log; do sleep 30; done
run() { $E/driveB.sh "$@"; [ $? = 3 ] && { echo "[B2] stopped on disk"; exit 3; }; }
for s in 0 1 2; do run lp-0.96m 700 $s; done
for S in 1000 1500 2356 3000; do for s in 1 2; do run lp-4.82m $S $s; done; done
run lp-4.82m 2000 2; run lp-4.82m 4000 2
for s in 1 2; do run lp-9.65m 2356 $s; done
for s in 0 1 2; do run lp-9.65m 2356 $s a; done
for s in 0 1 2; do run lp-9.65m 1500 $s a; done
for s in 0 1 2; do run lp-9.65m 1000 $s a; done
run lp-9.65m 3000 0; run lp-9.65m 4000 0
echo "[B2] done $(date +%H:%M)"
