#!/bin/bash
# after chain1: the ten seeds, the decompositions, the field's shape, the extras, then the candidates on LAION
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /home/user/liminal/theory/program/less-work/toys/p09
W=/home/user/liminal-data/work/p09
until [ -f $W/chain1.done ]; do sleep 10; done
taskset -c 3 python3 seeds.py > $W/seeds.log 2>&1
for pair in "yahoo 0 31 nest flat" "yahoo 0 31 nest add9" "laion 0 31 nest flat test_image" "laion 0 31 nest add8 test_image" "laion 0 31 nest add8 test_text" "laion 0 31 nest flat test_text" "laion 0 125 nest add8 test_image" "laion 0 125 nest flat test_image"; do
  taskset -c 3 python3 decomp.py $pair >> $W/decomp.log 2>&1
done
taskset -c 3 python3 extras.py yahoo 0 125 9 > $W/extras_yahoo_125.log 2>&1
taskset -c 3 python3 extras.py yahoo 0 31 9 > $W/extras_yahoo_31.log 2>&1
taskset -c 3 python3 field.py yahoo _exact > $W/field_yahoo.log 2>&1
taskset -c 3 python3 field.py laion _exact > $W/field_laion.log 2>&1
echo done > $W/chain2a.done
taskset -c 3 python3 cand.py laion 2000 0,1,2 > $W/cand_laion_2000.log 2>&1
echo done > $W/chain2.done
