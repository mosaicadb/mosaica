#!/bin/bash
# drive3.sh DS PC "ARMS" ANCHORS MIN_FREE_GB: one fit at PC rows a cluster (with the default anchors written into it
# when ANCHORS is 1), then each arm alone: built and timed by the suite (kept), profiled (profile_size.py), deleted;
# then the fit deleted. Stops before the fit when fewer than MIN_FREE_GB are free on /.
set -uo pipefail
E=/home/joe/code/liminal-leaves-env
DS=$1; PC=$2; ARMS=$3; ANCH=$4; MINF=$5
free_gb() { df -BG --output=avail / | tail -1 | tr -dc 0-9; }
echo "[drive3] $DS pc$PC: $(free_gb) GB free before the fit"
if [ "$(free_gb)" -lt "$MINF" ]; then echo "[drive3] STOP: fewer than $MINF GB free"; exit 3; fi
$E/fit.sh $DS $PC || { echo "[drive3] fit failed"; exit 1; }
if [ "$ANCH" = 1 ]; then
  t0=$(date +%s); taskset -c 0-10 $E/target/release/anchors-tool $E/data/fit-pc$PC/$DS || { echo "[drive3] anchors failed"; exit 1; }
  echo "[drive3] anchors written in $(( $(date +%s) - t0 )) s"
fi
cd $E/bench/suite
for A in $ARMS; do
  echo "[drive3] $DS $A: $(free_gb) GB free before the build"
  for try in 1 2; do
    $E/venv/bin/python -I run.py leaves-size --stages run --datasets $DS --systems $A --core 11 --build-cores 0-10 --data $E/data --keep-work 2>&1 | tee $E/logs/$DS-$A-try$try.log
    grep -q "$A on $DS: done" $E/logs/$DS-$A-try$try.log && break
    echo "[drive3] $A: not done on try $try; repeating (a crash?)"
  done
  L=0; case $A in *-leaves) L=2000;; esac
  IX=$E/data/work/$DS/$A/index
  if [ -d $IX ]; then
    SUITE_DATA=$E/data taskset -c 11 $E/venv/bin/python -I profile_size.py $DS $IX $E/profile/$DS-$A.csv --psi 4,4.5,5,5.5,6,7,8 --core 11 --label $A --leaves $L > $E/profile/$DS-$A.log 2>&1
    echo "[drive3] profiled $A: $(tail -1 $E/profile/$DS-$A.log)"
  fi
  echo "[drive3] $DS $A: peak use, $(free_gb) GB free with the index"
  rm -rf $E/data/work/$DS/$A
done
rm -rf $E/data/fit-pc$PC/$DS
echo "[drive3] $DS pc$PC done; $(free_gb) GB free"
