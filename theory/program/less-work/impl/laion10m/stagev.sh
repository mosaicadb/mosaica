#!/bin/bash
# Stage V (PLAN.md 3.4): on glove 1M, does a fit re-ordered to another arm's cluster order (reorder.py) encode to a
# byte-identical vectors.bin (so group arms can share one copy), and does that layout leave the counts and the query
# time unchanged? Own indexes l10v-glove_*; each heavy step takes and releases the lock (b10.py); counts and time take
# TIME.lock and BUILD.lock themselves. Uses run5m.sh's build (SRC, CLI, FIT, PY).
set -euo pipefail
H=/home/user/liminal/theory/program/less-work/impl/laion10m
LW=/home/user/liminal/theory/program/less-work/impl/bench/lw.py
D=/home/user/liminal-data
SRC=${SRC:-$(cat $D/work/laion10m/SRC)}
CLI=$SRC/target/release/liminal; FIT=$SRC/crates/liminal/tools/fit.py; PY=$D/venv/laion5m/bin/python
B10="python3 -I $H/b10.py"
I=$D/idx
step=${1:-all}
if [[ $step == all || $step == build ]]; then
  for g in 16 64; do [ -f $I/l10v-glove_g${g}_s0/fit.json ] || $B10 fit --data glove --groups $g --name l10v-glove_g${g}_s0 --fit $FIT --keep-xs; done
  [ -d $I/l10v-glove_g64o16_s0 ] || python3 -I $H/reorder.py $I/l10v-glove_g64_s0 $I/l10v-glove_g16_s0 $I/l10v-glove_g64o16_s0
  [ -f $I/l10v-glove_g64o16_s0/Xs.npy ] || [ -f $I/l10v-glove_g64o16_s0/build.json ] || $B10 xs l10v-glove_g64o16_s0 --from $I/l10v-glove_g64_s0
  for g in 16 64; do [ -f $I/l10v-glove_g${g}_s0/build.json ] || $B10 encode l10v-glove_g${g}_s0 --cli $CLI; done
  [ -f $I/l10v-glove_g64o16_s0/build.json ] || $B10 encode l10v-glove_g64o16_s0 --cli $CLI --share-with l10v-glove_g16_s0
  stat -c '%h links  %i inode  %s B  %n' $I/l10v-glove_g16_s0/encoded/vectors.bin $I/l10v-glove_g64o16_s0/encoded/vectors.bin
fi
if [[ $step == all || $step == counts ]]; then
  python3 $LW counts l10v-glove_g64_s0@$PY l10v-glove_g64o16_s0@$PY
fi
if [[ $step == all || $step == time ]]; then
  python3 $LW time native=l10v-glove_g64_s0@$PY reordered=l10v-glove_g64o16_s0@$PY --out l10v_layout --passes 5 --tol 0.2 --max-redo 6
fi
