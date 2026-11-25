#!/bin/bash
# After the 2,000-row chains: seed 0 at 1,000, 4,000 and 8,000 rows a cluster; pass, then orders, stops, partial.
cd "$(dirname "$0")"
L=/home/user/liminal-data/work/cluster-law
run() { taskset -c 0 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 "$@"; }
while pgrep -f chain_pass.sh > /dev/null || pgrep -f chain_analyse.sh > /dev/null; do sleep 60; done
run stops.py yahoo 2000 0 > $L/stops_yahoo_2000_0b.log 2>&1
for name in yahoo glove laion; do
  for pc in 1000 4000 8000; do
    [ -f $L/$name/pass_pc${pc}_s0.npz ] || run pass.py $name $pc 0 > $L/pass_${name}_${pc}_0.log 2>&1
    run orders.py $name $pc 0 > $L/orders_${name}_${pc}_0.log 2>&1
    run stops.py $name $pc 0 > $L/stops_${name}_${pc}_0.log 2>&1
    run partial.py $name $pc 0 > $L/partial_${name}_${pc}_0.log 2>&1
  done
done
