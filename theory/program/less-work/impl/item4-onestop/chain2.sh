#!/bin/bash
# After the glove/yahoo build chain: LAION indexes (2,000 rows a cluster and the by-n default), then the replays of
# every index not yet replayed, one after another. Log: /home/user/liminal-data/work/item4/chain2.log.
HERE=$(cd "$(dirname "$0")" && pwd)
W=/home/user/liminal-data/work/item4
until grep -q '^exit' $W/build_chain1.log 2>/dev/null; do sleep 30; done
$HERE/run_one.sh glove item4-glove-pcby-n-s0
$HERE/run_one.sh yahoo item4-yahoo-pcby-n-s0
$HERE/build_idx.sh laion 2000
$HERE/run_one.sh laion item4-laion-pc2000-s0
$HERE/build_idx.sh laion by-n
$HERE/run_one.sh laion item4-laion-pcby-n-s0
echo "exit 0"
