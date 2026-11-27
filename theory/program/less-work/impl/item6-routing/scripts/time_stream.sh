#!/bin/bash
# Step 1: the k-NN stream by partial selection (default) against today's heap (opts::HEAP_STREAM), one opened index
# per run, interleaved; counts of both arms (must be identical), approximate and exact answers compared.
#   time_stream.sh INDEX [INDEX ...]
set -uo pipefail
W=$(cd "$(dirname "$0")/../../../../../.." && pwd)
L=$W/theory/program/less-work/impl/bench/lw.py
PY=/home/user/liminal-data/venv/item6/bin/python
for I in "$@"; do
  echo "=== $I $(date +%T)"
  python3 $L counts "heap=$I+HEAP_STREAM@$PY" "top=$I@$PY"
  python3 $L exact "heap=$I+HEAP_STREAM@$PY" "top=$I@$PY" --out "item6-stream-exact-$I" --nq 200 --passes 3 --approx-psi 3.5,4.5,6 --tol 0.2 --max-redo 6
  python3 $L time "heap=$I+HEAP_STREAM@$PY" "top=$I@$PY" --out "item6-stream-$I" --passes 5 --tol 0.2 --max-redo 6
done
