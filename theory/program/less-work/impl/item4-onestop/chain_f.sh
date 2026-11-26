#!/bin/bash
# Follow-ups 2 and 3: this build's CLI and pyliminal (no index re-encoded here), then seeds.sh for glove, yahoo and
# LAION, one data set after another. Log: /home/user/liminal-data/work/item4/chain_f.log.
H=$(cd "$(dirname "$0")" && pwd)
INDEXES=" " $H/build_lib.sh
grep -q '^exit 0' /home/user/liminal-data/work/item4/build_lib.log || { echo "build failed"; exit 1; }
echo built
for d in ${DATASETS:-glove yahoo laion}; do $H/seeds.sh $d; echo "seeds $d done"; done
echo "all done"
