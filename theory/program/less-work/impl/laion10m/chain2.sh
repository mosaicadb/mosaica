#!/bin/bash
# The G=19 and G=10 arms at 4.82M (fit, re-order to the 37 arm's cluster order, Xs from the 37 index, encode sharing its
# vectors, the 37 arm's cost constants, counts), one at a time, then the A/A' self-test of the 37 arm. Each step takes
# and releases the locks itself. Stops if less than 12 GB is free before an arm (its peak adds ~5 GB; another agent may
# hold 4 GB).
set -x
H=/home/user/liminal/theory/program/less-work/impl/laion10m
R="$H/run5m.sh"
free() { df --output=avail -B1000000000 /home/user/liminal-data | tail -1 | tr -d ' '; }
for G in ${ARMS:-19 10}; do
  if [ -f /home/user/liminal-data/idx/laion5m_g${G}o37_s0/build.json ]; then echo "arm $G built"; else
    f=$(free); if (( f < 12 )); then echo "STOP: $f GB free before arm $G (need 12)"; exit 2; fi
    [ -f /home/user/liminal-data/idx/laion5m_g${G}_s0/fit.json ] || [ -d /home/user/liminal-data/idx/laion5m_g${G}o37_s0 ] || $R fit $G || exit 1
    [ -d /home/user/liminal-data/idx/laion5m_g${G}o37_s0 ] || $R reorder $G 37 || exit 1
    rm -rf /home/user/liminal-data/idx/laion5m_g${G}_s0
    [ -f /home/user/liminal-data/idx/laion5m_g${G}o37_s0/Xs.npy ] || $R xs ${G}o37 by-n || exit 1
    $R encode ${G}o37 by-n || exit 1
  fi
  [ -f /home/user/liminal-data/idx/laion5m_g${G}o37_s0/compute-constants.own.txt ] || $R constants ${G}o37 by-n || exit 1
  $R counts ${G}o37 || exit 1
  $R status
done
[ "${SELFTEST:-1}" = 1 ] || exit 0
PY=/home/user/liminal-data/venv/laion5m/bin/python
python3 /home/user/liminal/theory/program/less-work/impl/bench/lw.py time A=laion5m_g37_s0@$PY B=laion5m_g37_s0@$PY \
  --out laion5m_selftest_g37 --passes 5 --tol 0.2 --max-redo 12
