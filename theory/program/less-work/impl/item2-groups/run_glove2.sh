#!/bin/bash
# glove, a second interleaved session of the leading arms (the first kept only 4 of 5 passes): today's 237, 24, 16, 8.
W=$(cd "$(dirname "$0")/../../../../.." && pwd)
LW=$W/theory/program/less-work/impl/bench/lw.py
P=/home/user/liminal-data/venv/item2/bin/python
A=""
for G in 237 24 16 8; do A="$A g$G=item2-glove_g${G}_s0@$P"; done
python3 "$LW" time $A --out item2_glove_groups2 --passes 6 --tol 0.1 --max-redo 10
