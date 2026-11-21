#!/bin/bash
# profile_laion.sh: diag.py phase profiles on LAION, unfiltered, psi 6, each arm on its copy, core 11
E=/home/joe/code/vexact-visitorder-env; I=/home/joe/code/vexact-data/sampled/idx; P=/home/joe/code/vexact-data/suite/prep/laion-clip-512-normalized
D=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/results/level-psi/diag.py
for ARM in "d999606" "1fc22a5" "ef8ae58 3" "ef8ae58 4.5"; do
  set -- $ARM; echo "$1 level_psi ${2:-psi}"
  taskset -c 11 $E/b$1/bin/python -I $D $I/laion-clip-512-normalized-$1 $P 6 ${2:-} 2>&1 | grep -v "^\["
done
