#!/bin/bash
# After the container restart (01:15, 25 November). Order set by the coordinator: shape and tail source on yahoo and
# LAION; then stops and partial reads; then orders, glove. Each step skipped if its output exists.
cd "$(dirname "$0")"
L=/home/user/liminal-data/work/cluster-law
run() { echo "$(date +%H:%M) start $*" >> $L/chain_after.log; taskset -c 0 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 "$@"; echo "$(date +%H:%M) end $* ($?)" >> $L/chain_after.log; }
P() { [ -f $L/$1/pass_pc$2_s$3.npz ] || run pass.py $1 $2 $3 > $L/pass_$1_$2_$3.log 2>&1; }
P laion 2000 0
[ -f $L/laion/tailsrc_pc2000.npz ] || run tailsrc.py laion 2000 > $L/tailsrc_laion.log 2>&1
run prop.py laion 2000 > $L/prop_laion.log 2>&1
P laion 2000 1
P laion 2000 2
for s in 0 1 2; do [ -f out/stops_laion_pc2000_s$s.csv ] || run stops.py laion 2000 $s > $L/stops_laion_$s.log 2>&1; done
for s in 0 1 2; do [ -f out/partial_laion_pc2000_s$s.csv ] || run partial.py laion 2000 $s > $L/partial_laion_$s.log 2>&1; done
run stops.py yahoo 2000 0 > $L/stops_yahoo_0c.log 2>&1
run stops.py yahoo 2000 1 > $L/stops_yahoo_1c.log 2>&1
for s in 0 1 2; do run partial.py yahoo 2000 $s > $L/partial_yahoo_${s}c.log 2>&1; done
for s in 0 1 2; do run orders.py laion 2000 $s > $L/orders_laion_$s.log 2>&1; done
run orders.py yahoo 2000 2 > $L/orders_yahoo_2c.log 2>&1
P glove 2000 2
[ -f $L/glove/tailsrc_pc2000.npz ] || run tailsrc.py glove 2000 > $L/tailsrc_glove.log 2>&1
for s in 0 1 2; do run stops.py glove 2000 $s > $L/stops_glove_${s}c.log 2>&1; run partial.py glove 2000 $s > $L/partial_glove_${s}c.log 2>&1; done
for s in 0 1 2; do run orders.py glove 2000 $s > $L/orders_glove_${s}c.log 2>&1; done
echo ALL DONE >> $L/chain_after.log
