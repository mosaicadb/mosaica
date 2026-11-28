#!/bin/bash
# The calibration-cost runs in order (see RESULTS "Calibration cost"): profiles and checks per options string
# (cost.sh), the truth's cost (truthcost.py), and a rebuild before the options added later.
cd "$(dirname "$0")"
H=/home/user/liminal-data/heavy; PY=/home/user/liminal-data/venv/filt2/bin/python; W=/home/user/liminal-data/work/filt2
bash cost.sh laion image carry,line bisect=3,carry,line
$H env OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 $PY truthcost.py glove > $W/truthcost_glove.log 2>&1
$H env OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 $PY truthcost.py laion > $W/truthcost_laion.log 2>&1
echo "$(date +%H:%M:%S) truthcost exit $?" >> $W/queue.log
bash queue2.sh newbuild enc-glove enc-laion open-glove open-laion
V2="ends,line ends,line,sub=100:200 bisect=3,ends,line,sub=100:200 nowidth,ends,line,sub=100:200"
bash cost.sh laion image $V2
bash cost.sh glove item $V2
bash cost.sh laion text base carry,line $V2
