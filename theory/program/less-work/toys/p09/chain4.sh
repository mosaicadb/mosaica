#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /home/user/liminal/theory/program/less-work/toys/p09
W=/home/user/liminal-data/work/p09
until [ -f $W/chain3.done ]; do sleep 10; done
taskset -c 3 python3 graphlp.py yahoo 0,1,2 2>&1 | grep -v Warn > out/graphlp_yahoo.txt
taskset -c 3 python3 graphlp.py laion 0,1,2 2>&1 | grep -v Warn > out/graphlp_laion.txt
echo done > $W/chain4.done
