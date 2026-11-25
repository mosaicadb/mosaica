#!/bin/bash
# phase 3: per dataset, plain 2,000-row clusters, phase-2 leaves in 8,000-row clusters (and the same with leaf bounds,
# exact only, for the build time), and the leaf fit (leaves coded as clusters, 8,000-row clusters as routing parents).
E=/home/joe/code/liminal-leaves-env
free_gb() { df -BG --output=avail / | tail -1 | tr -dc 0-9; }
run() { # SUITE DS SYS FILTERS TYPES PROFILE
  cd $E/bench/suite
  local F=(); [ -n "$4" ] && F=(--filters $4)
  for try in 1 2; do
    $E/venv/bin/python -I run.py $1 --stages run --datasets $2 --systems $3 --core 11 --build-cores 0-10 --data $E/data --keep-work --types $5 "${F[@]}" 2>&1 | tee $E/logs/$2-$3-try$try.log | grep -E ': done|built in|failed|Traceback'
    grep -q "$3 on $2: done" $E/logs/$2-$3-try$try.log && break
    echo "[phase3] $3 on $2 not done on try $try; repeating"
  done
  L=0; case $3 in *-leaves*) L=2000;; esac
  if [ "$6" = 1 ] && [ -d $E/data/work/$2/$3/index ]; then
    SUITE_DATA=$E/data taskset -c 11 $E/venv/bin/python -I profile_size.py $2 $E/data/work/$2/$3/index $E/profile/$2-$3.csv --psi 4,4.5,5,5.5,6,7,8 --core 11 --label $3 --leaves $L > $E/profile/$2-$3.log 2>&1
  fi
  rm -rf $E/data/work/$2/$3
}
for spec in "leaves-size laion-p10-1m - 0" "leaves-size laion-p10-2m - 1" "leaves-compare laion-clip-512-normalized none,random-25,region-25 0" "leaves-compare yahoo-minilm-384-normalized none,random-25,region-25 0"; do
  set -- $spec; S=$1; DS=$2; FL=$3; [ "$FL" = - ] && FL=""; PR=$4
  echo "[phase3] $DS: $(free_gb) GB free"
  [ "$(free_gb)" -lt 15 ] && { echo "[phase3] STOP: disk"; exit 1; }
  $E/fit.sh $DS 2000 && run $S $DS vx-pc2000 "$FL" exact,threshold,approx $PR; rm -rf $E/data/fit-pc2000/$DS
  $E/fit.sh $DS 8000 || exit 1
  run $S $DS vx-pc8000-leaves "$FL" exact,threshold,approx $PR
  run $S $DS vx-pc8000-leaves-bounds "$FL" exact 0
  t0=$(date +%s); taskset -c 0-10 $E/venv/bin/python -I $E/rust/tools/leaf_fit.py $E/data/fit-pc8000/$DS $E/data/fit-lf8000/$DS --leaf 2000 && echo "[phase3] $DS leaf fit in $(( $(date +%s) - t0 )) s"
  rm -rf $E/data/fit-pc8000/$DS
  run $S $DS vx-lf8000 "$FL" exact,threshold,approx $PR
  rm -rf $E/data/fit-lf8000/$DS
  echo "[phase3] $DS done: $(free_gb) GB free"
done
echo "[phase3] done"
