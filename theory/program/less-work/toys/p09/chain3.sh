#!/bin/bash
# after chain2: the neighbour weight on LAION, and the router ablation on the other seeds
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /home/user/liminal/theory/program/less-work/toys/p09
W=/home/user/liminal-data/work/p09
until [ -f $W/chain2.done ]; do sleep 10; done
P09_CANDS=base,smooth P09_LAMBDAS=0.1,0.3 P09_TAG=_lam taskset -c 3 python3 cand.py laion 2000 0,1,2 > $W/cand_laion_2000_lam.log 2>&1
for s in 1 2; do for nm in laion yahoo; do taskset -c 3 python3 route_ablate.py $nm $s 2>&1 | grep -v Warn > out/route_ablate_${nm}_s$s.txt; done; done
echo done > $W/chain3.done
