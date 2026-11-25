#!/bin/bash
# part2.sh : the arms timed against the library (arm 0), interleaved, 5 passes, on core 1; then the counterfactual
# with opening and group set-up priced at nothing (constants edited in a copy of the cache file, restored after).
H=/home/user/liminal/theory/program/less-work/gates/open-cost
W=/home/user/liminal-data/work/open-cost
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
ab() {  # idx data kind psis
  [ -f $H/out/ab_$1_$3.json ] && return
  taskset -c 1 $W/venv/bin/python3 $H/scripts/ab.py $W/idx/$1 $2 $3 $H/out/ab_$1_$3.json --arms 0,1,2,4,8,15 --psis $4 --passes 5 2>&1 | grep -v "^\["
}
ab glove_pc2000_s0 glove item 3.5,4,4.5
ab glove_pc1000_s0 glove item 3.5,4,4.5
ab laion_pc2000_s0 laion text 4,4.5,5
ab laion_pc1000_s0 laion text 4.5,5,5.5
ab laion_pc2000_s0 laion image 4,4.5,5
ab laion_pc1000_s0 laion image 3.5,4,4.5,5
echo part2 done
