#!/bin/bash
# battery.sh : Part 1's anatomy runs, one after another on core 1 (arm 0: the library's reader, instrumented).
H=/home/user/liminal/theory/program/less-work/gates/open-cost
W=/home/user/liminal-data/work/open-cost
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
run() {  # idx data kind psis
  [ -f $H/out/anatomy_$1_$3.json ] && grep -q '"recall": 0.9[6-9]' $H/out/anatomy_$1_$3.json && return
  taskset -c 1 $W/venv/bin/python3 $H/scripts/anatomy.py $W/idx/$1 $2 $3 $H/out/anatomy_$1_$3.json --psis $4 --reps 2 --prof-nq 500 2>&1 | grep -v "^\["
}
G=3,3.5,4,4.5,5,5.5,6,7,8
run glove_pc2000_s0 glove item 3,3.5,4,4.5,5
run laion_pc2000_s0 laion text $G
run laion_pc2000_s0 laion image $G
run laion_pc1000_s0 laion text $G
run laion_pc1000_s0 laion image $G
run laion_pc4000_s0 laion text $G
run laion_pc4000_s0 laion image $G
run glove_pc1000_s0 glove item 3,3.5,4,4.5,5
run glove_pc4000_s0 glove item 3,3.5,4,4.5,5
for pc in 1000 2000; do [ -d $W/idx/yahoo_pc${pc}_s0/encoded ] && run yahoo_pc${pc}_s0 yahoo item $G; done
echo battery done
