#!/bin/bash
E=/home/joe/code/liminal-leaves-env
run() { $E/drive3.sh "$@" || { echo "[phase2] stopped at: $* (exit $?)"; exit 1; }; }
run laion-p10-5m 4000 "vx-pc4000 vx-pc4000-leaves" 0 12
run laion-p10-5m 16000 "vx-pc16000-leaves" 0 12
run laion-p10-5m 2000 "vx-pc2000" 0 12
run laion-p10-10m 8000 "vx-pc8000 vx-pc8000-leaves" 0 25
run laion-p10-10m 16000 "vx-pc16000-leaves" 0 25
run laion-p10-10m 2356 "vx-pc2356" 0 25
run laion-p10-10m 2000 "vx-pc2000" 1 25
echo "[phase2] done"
