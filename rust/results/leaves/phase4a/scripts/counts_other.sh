#!/bin/bash
# counts_other.sh: on yahoo, arxiv and BioCLIP at their own N, plain 2,000-row clusters and phase 3's leaves in
# 8,000-row parents: recall, rows touched, stored vectors read and median ms per psi (diag.py, every query, core 11)
E=/home/joe/code/liminal-leaves-env
for DS in yahoo-minilm-384-normalized arxiv-nomic-768-normalized bioclip2-768; do
  $E/fit.sh $DS 2000 && CORE=11 DS=$DS taskset -c 11 $E/venv/bin/python -I $E/diag.py $E/data/fit-pc2000/$DS 0 0 1000000 3 4 4.5 5 5.5 6 7 8 > $E/logs/other-$DS-p2k.log 2>&1
  rm -rf $E/data/fit-pc2000/$DS
  $E/fit.sh $DS 8000 && taskset -c 0-10 $E/venv/bin/python -I $E/rust/tools/leaf_fit.py $E/data/fit-pc8000/$DS $E/data/fit-lf8000/$DS --leaf 2000 && rm -rf $E/data/fit-pc8000/$DS
  CORE=11 DS=$DS taskset -c 11 $E/venv/bin/python -I $E/diag.py $E/data/fit-lf8000/$DS 0 0 1000000 3 4 4.5 5 5.5 6 7 8 > $E/logs/other-$DS-lf.log 2>&1
  rm -rf $E/data/fit-lf8000/$DS
  echo "[other] $DS done"
done
