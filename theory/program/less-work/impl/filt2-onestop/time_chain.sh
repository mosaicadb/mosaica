#!/bin/bash
# time_chain.sh RUN... : lw.py timings of the stop with the calibration across k ("<kind>-curve") against today's stop
# (ONE_PRICE_OFF), interleaved on one opened index, core 3, 5 passes kept (tolerance 20%), slots of 300 queries,
# counts on all 1,000 test queries. Waits for queue2.sh. RUN = N:KIND:K:SET (SET none or a fixed set), e.g.
# glove:item:1:none. Output: bench/timings/filt2_N_KIND_kK_SET.*; log W2/time.log.
HERE=$(cd "$(dirname "$0")" && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/filt2/bin/python
W=/home/user/liminal-data/work/filt2
while pgrep -f "queue2.sh newbuild|queue.sh synth" > /dev/null; do sleep 30; done
declare -A GRID=([item]="3:5.75:0.25" [image]="1.75:4.5:0.25" [text]="2.25:5:0.25")
for r in "$@"; do
  IFS=: read -r n kind k set <<< "$r"
  IDX=filt2-$n-pcby-n-s0
  VIS=""; [ "$set" != none ] && VIS="--vis $W/$n/lw/vis_$set.npy"
  python3 $LW time "today=$IDX+ONE_PRICE_OFF@$PY" "stop=$IDX%cal=$kind-curve#${GRID[$kind]}@$PY" --kinds $kind --k $k $VIS \
    --truth "$W/$n/lw/truth_${set}_{kind}.npy" --out filt2_${n}_${kind}_k${k}_$set --passes 5 --tol 0.2 --max-redo 6 --nq 300 \
    > $W/time_${n}_${kind}_k${k}_$set.log 2>&1
  echo "$(date +%H:%M:%S) time $r exit $?" >> $W/time.log
done
