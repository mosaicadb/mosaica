#!/bin/bash
# Do two builds give identical answers? (an "exact" refactor must: same approximate answers when the plans are the
# same, same exact answers). Uses ab.sh's per-build index copies ($SUITE_DATA/ab/<ds>/<venv name>, made/encoded here
# if missing), opens B on A's measured constants (rewritten under B's own key; both caches restored afterwards), and
# compares knn_approx ids and plans (explain_approx) at each psi, exact knn, and exact threshold at the prep's
# thresholds, per filter and query. Untimed: cores 0-2, no lock. Exit 1 if any answer differs.
# usage: check.sh DATASET VENV_A VENV_B [ab_check.py options: --psi 2,3,4,5,6,8 --filters ... --nq N --no-exact
#        --own-constants]
set -euo pipefail
INFRA=/home/user/ann-work/infra
export SUITE_DATA=${SUITE_DATA:-/home/user/suite-data}
DS=$1
VA=$(cd "$2" && pwd)
VB=$(cd "$3" && pwd)
shift 3
LA=$(basename "$VA")
LB=$(basename "$VB")
[ "$LA" = "$LB" ] && LB=$LB-2
FIT=$SUITE_DATA/fit/$DS
IA=$SUITE_DATA/ab/$DS/$LA
IB=$SUITE_DATA/ab/$DS/$LB
for X in "$VA:$IA" "$VB:$IB"; do
  V=${X%%:*}; I=${X#*:}
  taskset -c 0-2 "$V/bin/python" -I $INFRA/ab_prepare.py "$FIT" "$I"  # encodes when missing or stale
done
taskset -c 0-2 "$VA/bin/python" -I $INFRA/ab_check.py "$DS" --a "$VA:$IA" --b "$VB:$IB" "$@"
