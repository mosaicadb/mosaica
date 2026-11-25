#!/bin/bash
# cleanup.sh <name> <seed> <sizes...>: delete per-query accumulations no longer needed (disk budget 5 GB)
W=/home/user/liminal-data/work/small-cells/$1; s=$2; shift 2
for b in "$@"; do rm -f $W/acc_nest_pc${b}_s$s.npz $W/acc_flat_pc${b}_s$s.npz; done
