#!/bin/bash
# phase4a.sh STAGE: the LAION validation run, stage 1 (0.48M, 0.96M, 1.93M; 4.82M with seeds 0 and 1) or stage 2
# (2.5M; 7.5M and 9.65M with seeds 0 to 2, plain 2,356 and phase 2's leaves at 9.65M). Each arm is built from its own
# fit, timed by the suite (leaves-val), profiled on the 200-query subset, then its index and fit deleted.
set -uo pipefail
E=/home/joe/code/liminal-leaves-env
SEED0=20261112
free_gb() { df -BG --output=avail / | tail -1 | tr -dc 0-9; }
need() { # GB the next step needs, besides 8 GB left over
  local f=$(free_gb); echo "[4a] $(date +%H:%M) $1: $f GB free, needs $2 + 8"
  if [ "$f" -lt $(( $2 + 8 )) ]; then echo "[4a] STOP: disk"; exit 3; fi
}
arm() { # DS SYS LEAVES(0|2000)
  cd $E/bench/suite
  for try in 1 2; do
    $E/venv/bin/python -I run.py leaves-val --stages run --datasets $1 --systems $2 --core 11 --build-cores 0-10 --data $E/data --keep-work > $E/logs/4a-$1-$2-try$try.log 2>&1
    grep -E ': done|built in|Traceback|failed' $E/logs/4a-$1-$2-try$try.log | cut -c1-200
    grep -q "$2 on $1: done" $E/logs/4a-$1-$2-try$try.log && break
    echo "[4a] $2 on $1 not done on try $try; repeating (a crash?)"
  done
  if [ -d $E/data/work/$1/$2/index ]; then
    SUITE_DATA=$E/data taskset -c 11 $E/venv/bin/python -I profile_size.py $1 $E/data/work/$1/$2/index $E/profile/4a-$1-$2.csv --psi 3,4,4.5,5,5.5,6,7,8 --core 11 --reps 3 --label $2 --leaves $3 > $E/profile/4a-$1-$2.log 2>&1
    echo "[4a] profiled $2 on $1"
  fi
  rm -rf $E/data/work/$1/$2
}
anchors_if() { # FITDIR: the default anchors when the fit has more than 4,096 clusters
  local k=$(python3 -c "import json;print(json.load(open('$1/meta.json'))['K'])")
  if [ "$k" -gt 4096 ]; then taskset -c 0-10 $E/target/release/anchors-tool $1; fi
}
size() { # DS GB_OF_ONE_FIT SEEDS EXTRA ; leaves and plain 2,000 only where the rule's clusters exceed 2,000 rows
  local DS=$1 G=$2 SEEDS=$3 EXTRA=${4:-}
  local N=$(python3 -c "import json;print(json.load(open('$E/data/prep/$DS/meta.json'))['N'])")
  for s in $SEEDS; do
    local SD=$(( SEED0 + s ))
    need "$DS def s$s fit" $(( 2 * G + 1 ))
    $E/fit4.sh $DS fit-def-s$s by-n $SD || { echo "[4a] fit failed"; continue; }
    local PC=$(python3 -c "import json;print(json.load(open('$E/data/fit-def-s$s/$DS/meta.json'))['clusters']['per_cluster'])")
    local K=$(python3 -c "import json;print(json.load(open('$E/data/fit-def-s$s/$DS/meta.json'))['K'])")
    echo "[4a] $DS default: $K clusters (per_cluster $PC, N $N)"
    arm $DS vx-def-s$s 0
    if [ $(( N / K )) -gt 3000 ]; then
      if [ "$EXTRA" = p2l ] && [ $s = 0 ]; then arm $DS vx-p2l-s0 2000; fi
      need "$DS leaf fit s$s" $G
      t0=$(date +%s); taskset -c 0-10 $E/venv/bin/python -I $E/rust/tools/leaf_fit.py $E/data/fit-def-s$s/$DS $E/data/fit-lf-s$s/$DS --leaf 2000 --seed $SD
      echo "[4a] $DS leaf fit s$s in $(( $(date +%s) - t0 )) s"
      rm -rf $E/data/fit-def-s$s/$DS
      anchors_if $E/data/fit-lf-s$s/$DS
      arm $DS vx-lf-s$s 0
      rm -rf $E/data/fit-lf-s$s/$DS
      need "$DS p2k s$s fit" $(( 2 * G + 1 ))
      $E/fit4.sh $DS fit-p2k-s$s 2000 $SD && anchors_if $E/data/fit-p2k-s$s/$DS && arm $DS vx-p2k-s$s 0
      rm -rf $E/data/fit-p2k-s$s/$DS
    fi
    rm -rf $E/data/fit-def-s$s/$DS
  done
  if [ "$EXTRA" = p2l ]; then
    need "$DS p2356 fit" $(( 2 * G + 1 ))
    $E/fit4.sh $DS fit-p2356 2356 $SEED0 && arm $DS vx-p2356 0
    rm -rf $E/data/fit-p2356/$DS
  fi
}
case $1 in
  1) size lp-0.48m 1 0; size lp-0.96m 1 0; size lp-1.93m 2 0; size lp-4.82m 5 "0 1" ;;
  2) size lp-2.5m 3 0; size lp-7.5m 8 "0 1 2"; size lp-9.65m 10 "0 1 2" p2l ;;
esac
echo "[4a] stage $1 done $(date +%H:%M)"
