#!/bin/bash
# Exponent in N (item 4): LAION, nested subsamples (first N of one seeded permutation), 2,000 rows a cluster,
# truth and k-means (the build's, as prep.py) recomputed at each N by routers_test.py; 3 seeds; image and text queries.
# The full corpus (999,448) uses prep's partitions, which are the same k-means at that N.
G=/home/user/liminal/theory/program/less-work/gates/B-row-routers
P=/home/user/liminal-data/prep/laion
R="taskset -c 1 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 $G/routers_test.py --corpus $P/corpus.npy \
   --queries image=$P/q_image.npy --queries text=$P/q_text.npy --per-cluster 2000 --seeds 3 --list-len 8,32 \
   --mem-gb 1.5 --no-timing"
for N in 125000 250000 500000; do
  $R --rows $N --rows-seed 0 --work /home/user/liminal-data/work/gateB/laion_scale_$N --out $G/out/laionscale_$N
done
