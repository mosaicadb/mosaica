#!/bin/bash
# A/B timing of two builds (two venvs with vexact_py installed, e.g. by build_wheel.sh) on one dataset, approximate
# k-NN over psi, paired and interleaved in one process on core 3 under the timing lock.
#
# usage: ab.sh DATASET VENV_A VENV_B [ab.py options: --psi 1.5,2,... --filters none,random-1,... --nq 100 --reps 3
#              --share-constants --seed S] [--retime] [--out FILE]
#        ab.sh DATASET VENV_A VENV_B --exact [ab_exact.py options: --counts 10,100,1000,10000 --knn 10 --filter none
#              --nq 100 --reps 3 --block 20] [--out FILE]      (exact threshold + exact k-NN, answers compared)
#   A is the reference (normally /home/user/ann-work/venv-base-avx2), B the candidate; ratios are B / A.
#
# Phase 1 (cores 0-2, no lock): each arm gets its own hard-linked copy of the fit, $SUITE_DATA/ab/<ds>/<venv name>
#   (B gets a "-2" suffix when both venvs are the same), encoded by that arm's build (ab_prepare.py). A copy is
#   re-encoded automatically when the arm's library changed (its fingerprint is part of the saved index's key).
# Phase 2 (core 3, lock per filter): ab.py. Output: --out, default
#   /home/user/ann-work/results/ab/<ds>-<A>-vs-<B>-<time>.txt (and printed).
# Caches per arm copy: <copy>/encoded/ (the saved index), <copy>/compute-constants.txt (measured constants, keyed by
#   machine/ISA/library/index; timed on core 3 the first time ab.py opens the copy, then reused while the build is
#   unchanged; --retime forces a new timing), <copy>/compute-constants.core3.txt (marker: timed on core 3),
#   <copy>.open.log (phase 1 log), <copy>.ab-open.log (phase 2 open log).
set -euo pipefail
INFRA=/home/user/ann-work/infra
export SUITE_DATA=${SUITE_DATA:-/home/user/suite-data}
DS=$1
VA=$(cd "$2" && pwd)
VB=$(cd "$3" && pwd)
shift 3
RETIME=""
OUT=""
SCRIPT=ab.py
TAG=""
ARGS=()
while [ $# -gt 0 ]; do
  case $1 in
    --retime) RETIME=--retime; shift;;
    --exact) SCRIPT=ab_exact.py; TAG=-exact; shift;;
    --out) OUT=$2; shift 2;;
    *) ARGS+=("$1"); shift;;
  esac
done
LA=$(basename "$VA")
LB=$(basename "$VB")
[ "$LA" = "$LB" ] && LB=$LB-2
FIT=$SUITE_DATA/fit/$DS
IA=$SUITE_DATA/ab/$DS/$LA
IB=$SUITE_DATA/ab/$DS/$LB
[ -f "$FIT/meta.json" ] || { echo "no fit at $FIT" >&2; exit 2; }
mkdir -p /home/user/ann-work/results/ab
OUT=${OUT:-/home/user/ann-work/results/ab/$DS-$LA-vs-$LB$TAG-$(date +%m%d-%H%M).txt}
echo "== phase 1 (cores 0-2): $IA, $IB"
for X in "$VA:$IA" "$VB:$IB"; do
  V=${X%%:*}; I=${X#*:}
  taskset -c 0-2 "$V/bin/python" -I $INFRA/ab_prepare.py "$FIT" "$I" $RETIME
done
echo "== phase 2 (core 3, timing lock per filter or block) -> $OUT"
taskset -c 3 "$VA/bin/python" -I $INFRA/$SCRIPT "$DS" --a "$VA:$IA" --b "$VB:$IB" --raw "${OUT%.txt}.npz" "${ARGS[@]}" 2>&1 | tee "$OUT"
