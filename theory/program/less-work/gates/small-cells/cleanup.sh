#!/bin/bash
# cleanup.sh <name> <seed> <sizes...> [flatonly]: delete per-query accumulations no longer needed (disk budget 5 GB)
W=/home/user/liminal-data/work/small-cells/$1; s=$2; shift 2
only=""; [ "${@: -1}" = "flatonly" ] && only=flat
for b in "$@"; do
  [ "$b" = "flatonly" ] && continue
  rm -f $W/acc_flat_pc${b}_s$s.npz
  [ -z "$only" ] && [ "$b" != "2000" ] && rm -f $W/acc_nest_pc${b}_s$s.npz
done
true
