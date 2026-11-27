#!/bin/bash
# usage: run_e2e.sh BIN TAG [extra args...]; process on cores 1-3, timing pinned to core 2
D=~/data; BIN=$1; TAG=$2; shift 2; mkdir -p ~/res
taskset -c 1-3 $BIN --v2 --int --no-approx --index ${IDX:-~/idx/c1m} --queries $D/text_q.npy --item-queries $D/c1m_item_q.npy \
  --results ~/res/$TAG --gtab --flags ${FLAGS:-repack} --pin 2 --threads 1 "$@" > ~/res/$TAG.out 2>&1
echo "exit $?"
grep -E "^e2e2 [a-d],|^e2e2 bytes|panicked|error" ~/res/$TAG.out | cut -c1-300
