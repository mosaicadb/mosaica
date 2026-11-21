#!/bin/bash
# profile_split.sh DS REV: diag.py on DS, unfiltered, psi 5 and 6, on core 11: d999606, 1fc22a5, REV at level psi
# max(0, psi - 1.5) and at 3, each arm on its own copy (made here when missing)
DS=$1; REV=$2
E=/home/joe/code/vexact-visitorder-env; I=/home/joe/code/vexact-data/sampled/idx; P=/home/joe/code/vexact-data/suite/prep/$DS
R=/home/joe/code/vexact-sampled/bench/suite/notes/visit-order/results/rand-sample
for B in d999606 1fc22a5 $REV; do
  X=$I/$DS-$B
  if [ ! -f $X/compute-constants.txt ]; then
    rm -rf $X; cp -al /home/joe/code/vexact-data/suite/fit/$DS $X; rm -f $X/compute-constants.txt
    nice -n 19 taskset -c 0-7 $E/b$B/bin/python -I -c "import vexact_py; vexact_py.Index('$X')" 2>/dev/null
    rm -f $X/compute-constants.txt
    taskset -c 11 $E/b$B/bin/python -I -c "import vexact_py; vexact_py.Index('$X', core=11)" 2>/dev/null
  fi
done
for ARM in "d999606" "1fc22a5" "$REV o1.5" "$REV 3"; do
  set -- $ARM; echo "== $DS $1 ${2:-}"
  taskset -c 11 $E/b$1/bin/python -I $R/diag.py $I/$DS-$1 $P 5,6 ${2:-} 2>&1 | grep -v "^\["
done
