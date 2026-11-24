#!/bin/bash
# Study A: at LAION 4.82M, 3 seeds x {plain 2,000 (p2k), today's default (def)}; each build opened 6 times on core 11,
# alternating an open that re-times the cost constants (r) with one that uses the constants the first open timed (f).
E=/home/joe/code/liminal-leaves-env; DS=lp-4.82m; SEED0=20261112
cap() { systemd-run --user --scope -q -p MemoryMax=36G -p MemorySwapMax=2G -- "$@"; }
for s in 0 1 2; do
  for spec in p2k:2000 def:by-n; do
    A=${spec%%:*}; PC=${spec##*:}; F=$E/data/fit-A-$A-s$s/$DS
    echo "[A] $(date +%H:%M) $A s$s: $(df -BG --output=avail / | tail -1 | tr -dc 0-9) GB free"
    $E/fit4.sh $DS fit-A-$A-s$s $PC $(( SEED0 + s )) || continue
    t0=$(date +%s); cap taskset -c 0-10 $E/venv/bin/python -I -c "import vexact_py; vexact_py.Index('$F')" > $E/studyA/build-$A-s$s.log 2>&1
    echo "[A] $A s$s built in $(( $(date +%s) - t0 )) s"
    for i in 1 2 3; do
      for mode in r f; do
        if [ $mode = r ]; then X=--retime; else X=; cp $E/studyA/const-$A-s$s.txt $F/compute-constants.txt; fi
        cap $E/venv/bin/python -I $E/studyA.py $F $DS $E/studyA/$A-s$s-$mode$i.csv $E/studyA/$A-s$s-$mode$i.json $X > $E/studyA/$A-s$s-$mode$i.log 2>&1 || echo "[A] $A s$s $mode$i failed ($?)"
        [ $mode = r ] && [ $i = 1 ] && cp $F/compute-constants.txt $E/studyA/const-$A-s$s.txt
        echo "[A] $(date +%H:%M) $A s$s $mode$i done"
      done
    done
    rm -rf $E/data/fit-A-$A-s$s
  done
done
echo "[A] done $(date +%H:%M)"
