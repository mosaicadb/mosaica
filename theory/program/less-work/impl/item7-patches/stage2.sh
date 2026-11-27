#!/bin/bash
# stage2.sh DATA INDEX KIND "PSIS" "GAMMAS" "PPSIS" "PGAMMAS" : after stage1.sh, for one query kind of the index:
#   1. lw.py exact, today's stop: the library against each item 7 timing arm alone and all three; exact k-NN ids and
#      exact threshold row sets (knn10, thr10, thr100) and approximate k-NN ids at PSIS (1,000 queries; one timed pass);
#   2. lw.py exact, the one-price stop by the kind's stored calibration: approximate k-NN ids at GAMMAS (knn10 again);
#   3. ident_thr.py: the approximate threshold query's row sets (through heavy);
#   4. prof.py: each arm's cycles (PROF on) at today's stop (PPSIS: psi at recall 0.9 / 0.95 / 0.99), the one-price
#      stop (PGAMMAS: the calibration's gammas) and the approximate
#      threshold (psi 2 and 4.5, ranks 10 and 100);
#   5. lw.py time: the library against all three arms, today's stop, interleaved (5 passes kept, --psis auto; a first
#      run with both stops took 11 min a pass and discarded most passes on this machine's noise: see NOTEBOOK.md).
# Log: /home/user/liminal-data/work/item7/stage2_INDEX_KIND.log, ending in "end <code>".
HERE=$(cd "$(dirname "$0")" && pwd)
LW=$HERE/../bench/lw.py
PY=/home/user/liminal-data/venv/item7/bin/python
G=${GRID:-1.5:6:0.25}
D=$1; I=$2; K=$3; PSIS=$4; GAMMAS=$5; PPSIS=$6; PGAMMAS=$7
ALL=RCP_OFF,CUT_AGAIN,CAND_ALLOC
L=/home/user/liminal-data/work/item7/stage2_${I}_$K${TAG:-}.log
(
  set -e
  cd $HERE
  if [ -z "$SKIP_EXACT" ]; then
    python3 $LW exact "base=$I@$PY" "cut=$I+CUT_AGAIN@$PY" "rcp=$I+RCP_OFF@$PY" "buf=$I+CAND_ALLOC@$PY" "all=$I+$ALL@$PY" \
      --kinds $K --nq 1000 --passes 1 --approx-psi $PSIS --out item7_ident_today_${I}_$K --tol 0.5 --max-redo 2
    python3 $LW exact "base=$I%cal=$K@$PY" "cut=$I+CUT_AGAIN%cal=$K@$PY" "rcp=$I+RCP_OFF%cal=$K@$PY" "buf=$I+CAND_ALLOC%cal=$K@$PY" "all=$I+$ALL%cal=$K@$PY" \
      --kinds $K --nq 1000 --passes 1 --modes knn10 --approx-psi $GAMMAS --out item7_ident_stop_${I}_$K --tol 0.5 --max-redo 2
    /home/user/liminal-data/heavy $PY ident_thr.py $I $D $K --psis 1,2,4.5,8
  fi
  if [ -z "$SKIP_PROF" ]; then
    $PY prof.py prof_today_${I}_$K $I $D $K --psis $PPSIS
    $PY prof.py prof_stop_${I}_$K $I $D $K --psis $PGAMMAS --cal $K
    $PY prof.py prof_thr_${I}_$K $I $D $K --psis 2,4.5 --thr 10,100 --nq 500
  fi
  if [ -z "$SKIP_TIME" ]; then
    python3 $LW time "today=$I@$PY" "today7off=$I+$ALL@$PY" --kinds $K --out item7_time_${I}_$K --passes 5 --tol 0.3 --max-redo 8
  fi
) > $L 2>&1
echo "end $?" >> $L
