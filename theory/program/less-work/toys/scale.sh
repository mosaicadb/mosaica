#!/bin/bash
# scaling in N at about 1,000 rows a cluster: static, clairvoyant, oracle router, row lists
F="d_loc=2 s3=2.5 s2=0.4 s4=0.3 n_sup=3 n_cls=400 short=1"
for N in 25000 50000 200000 400000; do
  OPENBLAS_NUM_THREADS=2 python3 coloc_sim2.py filament 0 $N $F > scale_filament_$N.txt 2>&1
done
