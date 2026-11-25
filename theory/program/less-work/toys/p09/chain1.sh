#!/bin/bash
# held-out arrangements for the prediction test (PREREG.md): run after the functional was fixed
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /home/user/liminal/theory/program/less-work/toys/p09
taskset -c 3 python3 run_arr.py yahoo 0 31 nest,flat,add9 > /home/user/liminal-data/work/p09/run_yahoo_31_s0.log 2>&1
taskset -c 3 python3 run_arr.py laion 0 31 nest,flat,add8 > /home/user/liminal-data/work/p09/run_laion_31_s0.log 2>&1
taskset -c 3 python3 run_arr.py laion 0 125 nest,flat,add8 > /home/user/liminal-data/work/p09/run_laion_125_s0.log 2>&1
echo done > /home/user/liminal-data/work/p09/chain1.done
