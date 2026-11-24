#!/bin/bash
for N in 25000 50000 200000 400000; do
  OPENBLAS_NUM_THREADS=2 python3 coloc_sim2.py clumped 0 $N short=1 > scale_clumped_$N.txt 2>&1
done
