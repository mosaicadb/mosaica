#!/bin/bash
# B3.sh: study B's remaining arms, with the cuts for the 17-hour budget (4.82M to two seeds; 9.65M 3,000 and 4,000 one
# seed; 1,000 with anchors dropped), thresholds with the base wheel (driveB2.sh).
E=/home/joe/code/liminal-leaves-env
run() { $E/driveB2.sh "$@"; [ $? -eq 3 ] && { echo "[B3] stopped on disk"; exit 3; }; }
run lp-4.82m 2356 1
run lp-4.82m 3000 1
run lp-9.65m 2356 1
run lp-9.65m 2356 2
run lp-9.65m 2356 0 a
run lp-9.65m 2356 1 a
run lp-9.65m 1500 0 a
run lp-9.65m 1500 1 a
run lp-9.65m 3000 0
run lp-9.65m 4000 0
run lp-9.65m 2356 2 a
run lp-9.65m 1500 2 a
echo "[B3] done"
