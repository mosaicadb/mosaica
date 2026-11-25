#!/bin/bash
# B5.sh: study B's last arms, in place of B3's tail and B4: after the 9.65M 4,000 arm, the third seed of 2,356 with
# anchors, the 2,356 seed-1 arm again (its exact and approximate stages crashed under B3), seeds 1 and 2 of 3,000 (the
# closest pair at 9.65M is 2,356 and 3,000; 1,500 with anchors keeps two seeds), then seeds 3 and 4 of the closest
# pair at 0.96M (1,000 and 1,500).
E=/home/joe/code/liminal-leaves-env
while kill -0 682436 2>/dev/null; do sleep 20; done
run() { $E/driveB2.sh "$@"; [ $? -eq 3 ] && { echo "[B5] stopped on disk"; exit 3; }; }
run lp-9.65m 2356 2 a
run lp-9.65m 2356 1
run lp-9.65m 3000 1
run lp-9.65m 3000 2
for sd in 3 4; do for S in 1000 1500; do run lp-0.96m $S $sd; done; done
echo "[B5] done"
