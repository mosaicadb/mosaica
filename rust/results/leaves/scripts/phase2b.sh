#!/bin/bash
# after phase 2: 0.48M, for the slopes from 0.48M
E=/home/joe/code/liminal-leaves-env
until grep -q '\[phase2\]' $E/phase2.log; do sleep 10; done
grep -q '\[phase2\] done' $E/phase2.log || exit 1
$E/drive3.sh laion-p10-500k 2000 "vx-pc2000" 0 12
$E/drive3.sh laion-p10-500k 16000 "vx-pc16000-leaves" 0 12
echo "[phase2b] done"
