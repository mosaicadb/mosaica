#!/bin/bash
# queue.sh <file of steps>: runs each line (a command) in order on core 2; a line "wait <path>" waits for a file.
R="taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1"
while read -r a b c; do
  [ -z "$a" ] && continue
  if [ "$a" = "wait" ]; then until [ -f "$b" ]; do sleep 30; done; continue; fi
  echo "=== $(date +%H:%M) $a $b $c"
  $R $a $b $c
done < "$1"
