#!/bin/bash
# yahoo, second session (the first, at the 5% gate, kept 1 pass of 11): counts (cached), then one interleaved session: today's 9 groups (first: the ratios are to it), 4 and 18.
W=$(cd "$(dirname "$0")/../../../../.." && pwd)
LW=$W/theory/program/less-work/impl/bench/lw.py
P=/home/user/liminal-data/venv/item2/bin/python
A=""
for G in 9 4 18; do A="$A g$G=item2-yahoo_g${G}_s0@$P"; done
python3 "$LW" counts $A || exit 1
python3 "$LW" time $A --out item2_yahoo_groups2 --passes 6 --tol 0.2 --max-redo 10
