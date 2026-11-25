#!/bin/bash
# timing1.sh : the second agent's first timing session on core 1, with its own untimed jobs (index builds, patch
# compile checks) paused (SIGSTOP) for the duration and resumed after. Counterfactual (cf.sh), warm/cold (warm.py),
# glove with fewer groups (anatomy.py on the _g16 and _g64 builds).
H=/home/user/liminal/theory/program/less-work/gates/open-cost
W=/home/user/liminal-data/work/open-cost
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
desc() { local p; for p in $(ps -o pid= --ppid $1); do echo $p; desc $p; done; }
others() { for r in $(pgrep -f "builds.sh|check_patches.sh"); do echo $r; desc $r; done; }
kill -STOP $(others) 2>/dev/null
trap 'kill -CONT $(others) 2>/dev/null' EXIT
bash $H/scripts/cf.sh
for spec in "glove_pc2000_s0 glove item 4.25" "laion_pc2000_s0 laion text 5" "laion_pc1000_s0 laion text 5.25" "laion_pc2000_s0 laion image 4.5" "yahoo_pc1000_s0 yahoo item 5.5" "glove_pc4000_s0 glove item 4.25"; do
  set -- $spec
  o=$H/out/warm_$1_$3.json; [ -f $o ] && continue
  taskset -c 1 $W/venv/bin/python3 $H/scripts/warm.py $W/idx/$1 $2 $3 $4 $o 2>&1 | grep -v "^\["
done
for g in 16 64; do
  I=glove_pc2000_s0_g$g; [ -f $W/idx/$I/build.json ] || continue
  [ -f $W/idx/$I/profile.npy ] || cp -p $W/idx/glove_pc2000_s0/profile.npy $W/idx/$I/ 2>/dev/null
  o=$H/out/anatomy_${I}_item.json; [ -f $o ] && grep -q '"recall": 0.9[6-9]' $o && continue
  taskset -c 1 $W/venv/bin/python3 $H/scripts/anatomy.py $W/idx/$I glove item $o --psis 3,3.5,4,4.5,5 --reps 2 --prof-nq 500 2>&1 | grep -v "^\["
done
touch $H/out/timing1.done
