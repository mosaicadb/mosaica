#!/bin/bash
# make_tables.sh [OUT]: this directory's tables from its logs; with OUT, first takes the logs in from the studies'
# output (OUT/<name>.log, OUT/<name>-probe.log) and makes the shift statistics from its dumps (OUT/<name>/clusters.tsv
# and queries.tsv, too large to keep here). PY: a python with numpy for the shift statistics.
set -e
OUT=${1:-}
PY=${PY:-python3}
HERE=$(cd "$(dirname "$0")" && pwd)
cd "$HERE"
ALL="yahoo laion arxiv landmark bioclip inat glove sift"
mkdir -p logs tables shift
for d in $ALL; do
  if [ -n "$OUT" ]; then
    grep -E '^(==|  |check)' $OUT/$d.log > logs/$d.log
    grep '^probe' $OUT/$d-probe.log > logs/$d-probe.log
    $PY -I shift_stats.py $OUT/$d > shift/$d.txt
  fi
  python3 table.py logs/$d.log > tables/$d.rows.txt
  python3 table.py logs/$d.log --clusters > tables/$d.clusters.txt
done
python3 summary.py logs $ALL > summary-replay-stop.md
python3 summary.py --order --ref "mu+3sigma" logs $ALL > summary-replay-order.md
python3 summary.py --abs logs $ALL > summary-replay-stop-rows.md
python3 summary.py --probe logs $ALL > summary-probe.md
python3 summary.py --probe --abs logs $ALL > summary-probe-rows.md
python3 summary.py --probe --abs --clusters logs $ALL > summary-probe-clusters.md
python3 summary.py --abs --clusters logs $ALL > summary-replay-stop-clusters.md
python3 summary.py --order --abs --clusters logs $ALL > summary-replay-order-clusters.md
python3 summary.py --order --abs logs $ALL > summary-replay-order-rows.md
[ -z "$OUT" ] || $PY -I stats_table.py $OUT none random-25 region-25 region-1 bottom-25 -- $ALL > shift-summary.md
