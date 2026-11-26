#!/bin/bash
# glove: counts of every arm, then one interleaved timing session of all six arms (today's 237 groups first, so the
# ratios are to it), then the exact modes of today's arm against 24 and 16 groups. All with this item's pyliminal.
W=$(cd "$(dirname "$0")/../../../../.." && pwd)
LW=$W/theory/program/less-work/impl/bench/lw.py
P=/home/user/liminal-data/venv/item2/bin/python
A=""
for G in 237 64 32 24 16 8; do A="$A g$G=item2-glove_g${G}_s0@$P"; done
python3 "$LW" counts $A || exit 1
python3 "$LW" time $A --out item2_glove_groups --passes 5 --max-redo 6 || exit 1
python3 "$LW" exact g237=item2-glove_g237_s0@$P g24=item2-glove_g24_s0@$P g16=item2-glove_g16_s0@$P --out item2_glove_exact --passes 5 --max-redo 6
