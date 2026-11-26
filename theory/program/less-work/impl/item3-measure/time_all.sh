#!/bin/bash
# time_all.sh : item 3's timings with the shared harness (lw.py; it takes TIME.lock and BUILD.lock exclusive itself).
# Arms on one opened index of this build: today (mask 0), MEASURE_PRICED (1), MEASURE_SHARE (256, sharing alone).
# Each index's first open (counts, on the quiet machine) times both sets of cost constants.
LW=/home/user/liminal/theory/program/less-work/impl/bench/lw.py
[ -f "$(dirname $0)/../bench/lw.py" ] && LW=$(readlink -f $(dirname $0)/../bench/lw.py)
PY=/home/user/liminal-data/venv/item3/bin/python
OPT="--passes 5 --tol 0.2 --max-redo 6"
arms() { echo "today=$1@$PY priced=$1+1@$PY share=$1+256@$PY"; }
for idx in ${IDXS:-item3-glove_pcby-n_s0 item3-glove_pcby-n_g24_s0 item3-laion_pcby-n_s0}; do
  python3 $LW time $(arms $idx) --out item3_$idx $OPT
  python3 $LW exact today=$idx@$PY priced=$idx+1@$PY share=$idx+256@$PY --out item3_exact_$idx --passes 5 --tol 0.2 --max-redo 6
done
