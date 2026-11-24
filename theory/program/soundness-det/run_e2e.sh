#!/usr/bin/env bash
# The end-to-end attack and the tables attack on three synthetic corpora, two level schedules each.
# usage: run_e2e.sh <scratch dir holding target/release/emu> ; writes out_e2e_*.txt and out_tables_*.txt here
set -u
S="$1"; here="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$S/data" "$S/ix"
for spec in "gauss 64 6000 1" "dup 64 6000 2" "aniso 64 6000 3" "gauss 128 8000 4"; do
  set -- $spec
  f="$S/data/$1$2.npy"; [ -f "$f" ] || python3 "$here/gen_corpus.py" $1 $2 $3 "$f" $4
  for d in "16,32:d2" "4,8,12,16,24,32:d6"; do
    dl="${d%%:*}"; tag="${d##*:}"
    "$S/target/release/emu" e2e "$f" "$S/ix/$1$2_$tag" "$dl" 40 > "$here/out_e2e_$1$2_$tag.txt" 2>&1
    "$S/target/release/emu" tables "$f" "$S/ix/$1$2_$tag" "$dl" > "$here/out_tables_$1$2_$tag.txt" 2>&1
  done
done
