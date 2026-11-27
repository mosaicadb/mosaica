#!/bin/bash
# The LAION 4.82M check (laion5m; was run10m.sh for 9.65M), one stage per call (PLAN.md): ./run5m.sh STAGE [ARGS]
# Every stage that writes checks the free disk it needs first. Heavy steps go through /home/user/liminal-data/heavy
# (prep10m.py here; b10.py wraps its own); lw.py counts and time10m.py take TIME.lock and BUILD.lock themselves: never
# wrap them in heavy (a nested flock on BUILD.lock deadlocks).
#   DATA=laion5m (4.82M, default) or laion10m (9.65M). An arm label is a group count (19), by-n (today's rule: 37 at
#   4.82M, 74 at 9.65M) or a re-ordered arm (19o37: arm 19's fit in arm 37's cluster order, reorder.py);
#   its index is /home/user/liminal-data/idx/${DATA}_g<label>_s0.
#
#   prep                  stream the 10 parts, truth for 6,000 queries   laion5m ~6 GB peak, 4.9 at rest (laion10m ~11 / 9.9)
#   fpcheck               the CLI's library fingerprint = the system pyliminal's (else the indexes will not open)
#   fit G [--keep-xs]     fit.py; Xs.npy checked against the corpus on 100k rows, then dropped   corpus + Xs (4.9 GB)
#   reorder G REF         arm G's fit in REF's cluster order -> label GoREF (light; no Xs)
#   xs G FROM             Xs.npy of arm G from FROM: corpus, or the label of an index on disk     + 4.9 GB
#   drop-corpus           after the last fit (re-prep reproduces it exactly)                       - 9.9 GB
#   encode G [REF]        encode, Xs dropped; with REF: share REF's vectors.bin (PLAN.md 3.3)     + 6.4 (shared: + 1.5)
#   sum G                 b2sum of G's vectors.bin, recorded in its index directory
#   counts G [--force]    lw.py counts, text and image (the first open times the cost constants: quiet machine)
#   constants G REF       give arm G the cost constants REF measured (same partition: only noise differs; constants.py)
#   drop G                delete G's encoded index (fit files kept; a shared vectors.bin loses one name)
#   selftest G            lw.py time G against itself (A/A'), then the residency of its files: ratios to trust?
#   time G1 G2 [G3]       lw.py time, interleaved (WARM=1: time10m.py's warm slots and fault counts instead)
#   status
set -euo pipefail
H=/home/user/liminal/theory/program/less-work/impl/laion10m
LW=/home/user/liminal/theory/program/less-work/impl/bench/lw.py
D=/home/user/liminal-data
DATA=${DATA:-laion5m}
B10="python3 -I $H/b10.py"
# the library build used (PLAN.md A): a snapshot of the branch head built outside the repository, its CLI and fit.py,
# and its pyliminal in a venv of this check's own (the system pyliminal stays the main build of the baseline indexes)
SRC=${SRC:-$(cat $D/work/laion10m/SRC)}
CLI=${CLI:-$SRC/target/release/liminal}
FIT=${FIT:-$SRC/crates/liminal/tools/fit.py}
PY=${PY:-$D/venv/laion5m/bin/python}

need() {  # need GB WHAT
    local free
    free=$(df --output=avail -B1000000000 "$D" | tail -1 | tr -d ' ')
    echo "[run10m] $2: needs ${1} GB free, ${free} GB free"
    if (( free < $1 )); then echo "[run10m] not enough disk for $2"; exit 1; fi
}
byn() { python3 -I -c "import json; m = json.load(open('$D/prep/$DATA/meta.json')); print(int(m['N'] / (0.5 * m['n'] ** 2) + 0.5))"; }
name() { local g=$1; [ "$g" = by-n ] && g=$(byn); echo "${DATA}_g${g}_s0"; }
case "$DATA" in laion10m) GB_X=10; GB_IX=13; GB_CODES=3 ;; laion5m) GB_X=5; GB_IX=7; GB_CODES=2 ;; *) echo "DATA?"; exit 2 ;; esac

stage=${1:-status}; shift || true
case "$stage" in
  prep)
    if [ "$DATA" = laion10m ]; then need 13 prep; $D/heavy python3 -I $H/prep10m.py --fractions 1.0 --names laion10m
    else need 8 prep; $D/heavy python3 -I $H/prep10m.py --fractions 0.5 --names laion5m; fi ;;
  fpcheck)
    $B10 fpcheck --data "$DATA" --cli "$CLI" --fit "$FIT" --python "$PY" ;;
  fit)
    need $((GB_X + 2)) "fit $1"
    $B10 fit --groups "$1" --data "$DATA" --name "$(name "$1")" --fit "$FIT" --check-from "$D/prep/$DATA/corpus.npy" ${2:-} ;;
  reorder)
    python3 -I $H/reorder.py "$D/idx/$(name "$1")" "$D/idx/$(name "$2")" "$D/idx/${DATA}_g${1}o${2}_s0" ;;
  xs)
    need $((GB_X + 1)) "xs $1"
    if [ "$2" = corpus ]; then src=$D/prep/$DATA/corpus.npy; else src=$D/idx/$(name "$2"); fi
    $B10 xs "$(name "$1")" --from "$src" ;;
  drop-corpus)
    ls $D/idx/${DATA}_g*_s0/fit.json >/dev/null && rm -v "$D/prep/$DATA/corpus.npy" ;;
  encode)
    if [ -n "${2:-}" ]; then
      need $((GB_CODES + 2)) "encode $1 sharing the vectors of $2"
      $B10 encode "$(name "$1")" --cli "$CLI" --share-with "$(name "$2")"
    else
      need $((GB_IX + 2)) "encode $1"
      $B10 encode "$(name "$1")" --cli "$CLI"
    fi
    # the codes into the page cache before the first open times the cost constants (not the stored vectors)
    cat $D/idx/$(name "$1")/encoded/{code,scal}*.bin > /dev/null ;;
  sum)
    $B10 sum "$(name "$1")" ;;
  constants)  # G REF: G gets REF's measured cost constants (constants.py); G is opened once first so its key exists
    ix=$D/idx/$(name "$1")
    [ -f "$ix/compute-constants.txt" ] || flock $D/TIME.lock flock -x $D/BUILD.lock taskset -c 3 env OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
        "$PY" -I -c "import pyliminal; pyliminal.Index('$ix', core=None, rebuild=False)"
    python3 -I $H/constants.py share "$(name "$2")" "$(name "$1")"
    python3 -I $H/constants.py show "$(name "$2")" "$(name "$1")" ;;
  counts)
    python3 $LW counts "$(name "$1")@$PY" ${2:-} ;;
  drop)
    ix=$D/idx/$(name "$1")
    rm -rf "$ix/encoded" "$ix/encoded.lock" "$ix/encoded.install.lock" "$ix/compute-constants.txt" "$ix/build.json" "$ix/vectors.b2"
    echo "[run10m] dropped the index of $ix (fit files kept)" ;;
  selftest)
    python3 $LW time "$(name "$1")@$PY" "$(name "$1")@$PY" --out "${DATA}_selftest_g$1" --passes 5 --tol 0.2 --max-redo 6
    python3 -I $H/resident.py "$(name "$1")" ;;
  time)
    arms=(); for g in "$@"; do arms+=("$(name "$g")@$PY"); done
    out="${DATA}_groups_$(IFS=-; echo "$*")"
    if [ "${WARM:-0}" = 1 ]; then python3 -I $H/time10m.py time "${arms[@]}" --out "$out" --passes 5
    else python3 $LW time "${arms[@]}" --out "$out" --passes 5 --tol 0.2 --max-redo 6; fi
    python3 -I $H/resident.py "${arms[@]%@*}" ;;
  status)
    $B10 status; df -h "$D" ;;
  *) echo "unknown stage $stage"; exit 2 ;;
esac
