#!/bin/bash
# Reruns after orders.py gained the one-price stop and stops.py the stop-situation law (yahoo had run before).
cd "$(dirname "$0")"
L=/home/user/liminal-data/work/cluster-law
run() { taskset -c 0 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 "$@"; }
for s in 0 1 2; do run orders.py yahoo 2000 $s > $L/orders_yahoo_2000_${s}b.log 2>&1; done
run stops.py yahoo 2000 1 > $L/stops_yahoo_2000_1b.log 2>&1
