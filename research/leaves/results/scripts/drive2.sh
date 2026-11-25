#!/bin/bash
# drive.sh SUITE DATASET "PCS" [FILTERS]: for each cluster size in PCS, fit, run that size's arms of the leaves study
# (with and without leaves; 2000 alone), then delete the fit. Builds on cores 6-10, queries pinned to core 11.
set -uo pipefail
E=/home/joe/code/liminal-leaves-env
SUITE=$1; DS=$2; PCS=$3; FILT=${4:-}
cd $E/bench/suite
for PC in $PCS; do
  if [ ! -e $E/data/fit-pc$PC/$DS/meta.json ] || ! grep -q 'saved {' $E/data/fit-pc$PC/$DS.log; then
    $E/fit.sh $DS $PC || { echo "fit $DS $PC failed"; continue; }
  fi
  if [ $PC = 2000 ]; then SYS=vx-pc2000; else SYS=vx-pc$PC,vx-pc$PC-leaves,vx-pc$PC-leafcut; fi
  F=(); [ -n "$FILT" ] && F=(--filters $FILT)
  $E/venv/bin/python -I run.py $SUITE --stages run --datasets $DS --systems $SYS --core 11 --build-cores 0-10 --data $E/data "${F[@]}"
  rm -rf $E/data/fit-pc$PC/$DS
  df -h / | tail -1
done
echo "drive $SUITE $DS done"
