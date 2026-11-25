#!/bin/bash
# queue2.sh <file of steps>: each line a command run in order on core 2; "wait <path>" waits for a file.
R="taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1"
while read -r a rest; do
  [ -z "$a" ] && continue
  if [ "$a" = "wait" ]; then until [ -f "$rest" ]; do sleep 30; done; continue; fi
  echo "=== $(date +%H:%M) $a $rest"
  $R $a $rest
done < "$1"
