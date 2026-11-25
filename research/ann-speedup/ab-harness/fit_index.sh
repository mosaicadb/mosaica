#!/bin/bash
# Fit a prepared dataset and build the suite's kept vexact index from it, as the compare suite did:
#   1. $SUITE_DATA/fit/<ds>: crates/liminal/tools/fit.py <prep>/corpus32.npy --metric angular --basis dual --groups G
#      (+ --query-sample <prep>/learn.npy on out-of-distribution sets: what systems/vexact.py passes); clusters by N
#      (fit.py's default, 2,000 per cluster up to 2M) and G by THE EARLIER by-n RULE, G = min(64, K, N // (20 n0)):
#      yahoo 64, LAION 64, glove 64, arxiv 64, iNaturalist 12. That is what the owner's compare-suite fits under
#      fit/ have (checked: the yahoo work dir at G = 64 is 1.2054 GiB against the published builds.csv's 1.205; at
#      fit.py's current default, round(N / (0.5 n0^2)) = 9, it is 1.174), and PLAN.md's "pinned count". This
#      directory stays a pure fit (never opened): copy it per build.
#   2. $SUITE_DATA/work/<ds>/vexact/index: systems/vexact.py `_from_fit` (large .npy hard-linked, the rest copied),
#      opened with the baseline wheel at the library's default build (deterministic levels 16 and 32 bytes), which
#      encodes it into index/encoded (kept when it is already this fit's). Encode on cores 0-2; the measured
#      constants are then deleted and timed again on core 3 under the timing lock (as w-rule/run_w.sh does).
# usage: fit_index.sh DATASET [VENV]   (VENV: default /home/user/ann-work/venv-base-avx2)
#   env FITROOT (default $SUITE_DATA/fit), WORKROOT (default $SUITE_DATA/work), NGROUPS (default: the earlier rule;
#   "default" = fit.py's current by-n rule)
set -euo pipefail
DS=$1
VENV=${2:-/home/user/ann-work/venv-base-avx2}
export SUITE_DATA=${SUITE_DATA:-/home/user/suite-data}
WT=/home/user/ann-work/wt/base
PREP=$SUITE_DATA/prep/$DS
FIT=${FITROOT:-$SUITE_DATA/fit}/$DS
WDIR=${WORKROOT:-$SUITE_DATA/work}/$DS
IDX=$WDIR/vexact/index
PY=$VENV/bin/python
[ -f "$PREP/meta.json" ] || { echo "no prep at $PREP" >&2; exit 2; }
if [ ! -f "$FIT/meta.json" ]; then
  QS=()
  [ -f "$PREP/learn.npy" ] && QS=(--query-sample "$PREP/learn.npy")
  G=${NGROUPS:-$(python3 -c "import json,sys; m=json.load(open(sys.argv[1])); print(max(1, min(64, m['N'] // (20 * m['d']))))" "$PREP/meta.json")}
  GA=(--groups "$G")
  [ "$G" = default ] && GA=()
  rm -rf "$FIT.tmp"
  mkdir -p "$(dirname "$FIT")"
  echo "== $(date +%T) fit $DS ${GA[*]:-} ${QS[*]:-}"
  T0=$(date +%s)
  OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 python3 /home/user/ann-work/infra/timev.py taskset -c 0-2 \
    $PY -I $WT/rust/tools/fit.py "$PREP/corpus32.npy" "$FIT.tmp" --metric angular --basis dual "${GA[@]}" "${QS[@]}" \
    2> "$(dirname "$FIT")/fit-$DS.time" | tail -20
  grep -E "Maximum resident|Elapsed" "$(dirname "$FIT")/fit-$DS.time"
  mv "$FIT.tmp" "$FIT"
  echo "== $(date +%T) fit done in $(( $(date +%s) - T0 )) s"
fi
until $PY -I -c "import vexact_py" 2>/dev/null; do sleep 10; done  # the wheel may still be building
same=$(python3 -c "import os,sys; a,b=sys.argv[1:]; print(int(os.path.exists(b) and os.stat(a).st_ino == os.stat(b).st_ino))" "$FIT/Xs.npy" "$IDX/Xs.npy")
if [ "$same" != 1 ]; then
  echo "== $(date +%T) index $IDX from $FIT"
  rm -rf "$IDX"
  mkdir -p "$IDX"
  $PY -I - "$FIT" "$IDX" <<'EOF'
import os, shutil, sys
src, out = sys.argv[1], sys.argv[2]
for f in os.listdir(src):
    p = os.path.join(src, f)
    if os.path.isfile(p) and f.endswith(".npy") and os.path.getsize(p) >= 1 << 26:
        os.link(p, os.path.join(out, f))
    elif os.path.isfile(p):
        shutil.copy2(p, os.path.join(out, f))
EOF
fi
echo "== $(date +%T) open/encode on cores 0-2"
T0=$(date +%s)
python3 /home/user/ann-work/infra/timev.py taskset -c 0-2 $PY -I -c "import sys, vexact_py; ix = vexact_py.Index(sys.argv[1]); print('clusters', ix.clusters, 'n', ix.n, 'dim', ix.dim)" "$IDX" \
  2> "$WDIR/encode.log"
grep -E "Maximum resident|Elapsed|\[build2\] encoded" "$WDIR/encode.log" || true
echo "== $(date +%T) opened/encoded in $(( $(date +%s) - T0 )) s; constants re-timed on core 3 under the lock"
rm -f "$IDX/compute-constants.txt"
flock /home/user/ann-work/timing.lock taskset -c 3 $PY -I -c "import sys, vexact_py; ix = vexact_py.Index(sys.argv[1], core=3); print(ix.measured_costs)" "$IDX" \
  2> "$WDIR/constants.log"
cat "$IDX/compute-constants.txt"
python3 -c "import json,sys; m=json.load(open(sys.argv[1])); print('K', m['K'], 'G', m['G'])" "$FIT/meta.json"
du -sh "$FIT" "$IDX" "$IDX/encoded"
