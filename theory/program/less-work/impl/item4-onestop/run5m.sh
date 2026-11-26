#!/bin/bash
# Follow-up 4: the one-price stop at LAION 4.82M. A copy of laion5m_g37_s0's fit (that index, built under the 4.82M
# check's own snapshot build, is not touched) re-encoded by this worktree's build as item4-laion5m_g37_s0: Xs.npy from
# the corpus through the fit's row order (impl/laion10m/b10.py xs, under heavy), the encode (b10.py encode, this CLI;
# Xs dropped after), lw.py counts (today's reader, the stop at m 16 / f 1.15 and at m 8 / f 1.0; the first open times
# the cost constants), the calibration on prep/laion5m qtrain_text and qtrain_image (calib.py), the tau-hat share, then
# lw.py time. Waits for chain_f.sh to finish first (disk: the 1M seed indexes are deleted by then).
# Disk: index about 6.4 GB at rest; Xs.npy 4.9 GB more during the encode only.
# Log: /home/user/liminal-data/work/item4/run5m.log.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
B10="python3 -I $HERE/../laion10m/b10.py"
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item4/bin/python
W=/home/user/liminal-data/work/item4
SRC=/home/user/liminal-data/idx/laion5m_g37_s0
I=item4-laion5m_g37_s0
D=/home/user/liminal-data/idx/$I
G=${GRID:-1.5:6:0.25}
TL="flock /home/user/liminal-data/TIME.lock flock -x /home/user/liminal-data/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1"
until grep -q '^all done\|failed' $W/chain_f.log 2>/dev/null; do sleep 60; done
set -e
if [ ! -d $D/encoded ]; then
  mkdir -p $D
  for f in V.npy cstart.npy fit.json fit.log grp.npy gtree.npy lam.npy meta.json mq8.npy msc.npy perm.npy profile.npy qi.npy r2.npy \
           tree_cent.npy tree_edges.npy build.json; do
    cp -p $SRC/$f $D/$f
  done
  [ -f $D/Xs.npy ] || $B10 xs $I --from /home/user/liminal-data/prep/laion5m/corpus.npy
  $B10 encode $I --cli $REPO/target/release/liminal
  echo "encoded $I"
fi
cat $D/encoded/{code,scal}*.bin > /dev/null
A="today=$I@$PY"; B="op16=$I+ONE_PRICE_STOP#$G%kappa=16,m=16,f=1.15@$PY"; C="op8=$I+ONE_PRICE_STOP#$G%kappa=16,m=8,f=1.0@$PY"
python3 $LW counts "$A" "$B" "$C"
(cd $HERE && /home/user/liminal-data/heavy $PY calib.py laion5m $I)
(cd $HERE && $TL $PY tau_share.py laion5m $I)
python3 $LW time "$A" "$B" "$C" --out item4_$I --passes 5 --tol 0.2 --max-redo 8
echo "end 0"
