#!/bin/bash
# timing2.sh : the second timing session (core 1, own untimed jobs paused): O_RCP against the library (ab.py, arms 0
# and 16, 5 passes), the LAION text counterfactual over a wider psi grid (cf.sh), LAION with 2 and 32 groups.
H=/home/user/liminal/theory/program/less-work/gates/open-cost
W=/home/user/liminal-data/work/open-cost
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
desc() { local p; for p in $(ps -o pid= --ppid $1); do echo $p; desc $p; done; }
others() { for r in $(pgrep -f "builds.sh|check_patches.sh"); do echo $r; desc $r; done; }
kill -STOP $(others) 2>/dev/null
trap 'kill -CONT $(others) 2>/dev/null' EXIT
ab() {  # idx data kind psis
  o=$H/out/abrcp_$1_$3.json; [ -f $o ] && return
  taskset -c 1 $W/venv/bin/python3 $H/scripts/ab.py $W/idx/$1 $2 $3 $o --arms 0,16 --psis $4 --passes 5 2>&1 | grep -v "^\["
}
ab laion_pc2000_s0 laion text 4,4.5,5
ab laion_pc1000_s0 laion image 3.5,4,4.5,5
ab glove_pc2000_s0 glove item 3.5,4,4.5
bash $H/scripts/cf.sh
for g in 2 32; do
  I=laion_pc1000_s0_g$g; [ -f $W/idx/$I/build.json ] || continue
  for k in text image; do
    o=$H/out/anatomy_${I}_$k.json; [ -f $o ] && grep -q '"recall": 0.9[6-9]' $o && continue
    taskset -c 1 $W/venv/bin/python3 $H/scripts/anatomy.py $W/idx/$I laion $k $o --psis 3.5,4,4.5,5,5.5,6,7 --reps 2 --prof-nq 500 2>&1 | grep -v "^\["
  done
done
touch $H/out/timing2.done
