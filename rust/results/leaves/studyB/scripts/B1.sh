#!/bin/bash
E=/home/joe/code/liminal-leaves-env
for S in 1000 1500 2000 2356 3000 4000 8000; do for s in 0 1 2; do $E/driveB.sh lp-0.96m $S $s || exit 1; done; done
for S in 1000 1500 2356 3000 8000; do $E/driveB.sh lp-4.82m $S 0 || exit 1; done
echo "[B1] done $(date +%H:%M)"
