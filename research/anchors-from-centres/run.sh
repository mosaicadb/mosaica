#!/bin/bash
# The study's runs, in order (PLAN.md phases 0 to 2). Data under $ANCHORS_DATA (common.py); raw downloads under $RAW.
#   LAION:  $RAW/laion/{img_emb_0..10,text_emb_0}.npy from LAION's release (bench/datasets.py LAION_URL)
#   glove:  $RAW/annb/glove-100-angular.hdf5 (ann-benchmarks.com)
#   arxiv:  $RAW/vibe/arxiv-nomic-768-normalized.hdf5 (VIBE on Hugging Face)
set -euo pipefail
cd "$(dirname "$0")"
RAW=${RAW:-/home/user/data}
D=${ANCHORS_DATA:-/home/user/data/anchors}
py() { python3 -I "$@"; }

[ -f "$D/glove/corpus16.npy" ] || py prep.py glove "$RAW/annb/glove-100-angular.hdf5"
[ -f "$D/arxiv/corpus16.npy" ] || py prep.py arxiv "$RAW/vibe/arxiv-nomic-768-normalized.hdf5"
[ -f "$D/laion/corpus16.npy" ] || py prep.py laion "$RAW/laion"

one() {  # ds size_index fit_dir A_list counted_args...
  local ds=$1 si=$2 fd=$3 al=$4; shift 4
  [ -f "$D/$ds/$fd/meta.json" ] || py fit.py "$ds" "$si"
  [ -f "$D/$ds/$fd/covering.json" ] || py covering.py "$ds" "$fd" --A "$al" 2>&1 | grep -v WARNING
  [ -f "$D/$ds/$fd/counted.json" ] || py counted.py "$ds" "$fd" "$@" > "$D/$ds/$fd/counted.log" 2>&1
}

# phases 0 and 1 at about 1M rows
one glove 0 fit_glove-100_s1500_1 16,64,256 --nq 200 --q8 '^(centres-789|snapped-256)$' --cbits 8,4
one arxiv 0 fit_arxiv-nomic-768_s1500_1 16,64,256 --nq 200 --q8 '^(centres-883|snapped-256)$' --cbits 8,4
one laion 1 fit_laion-p10-1m_s1500_1 16,64,256 --nq 200 --q8 '^(centres-643|snapped-256|centres-643\+query-text-256)$' --cbits 8,4
# phase 2: the nested LAION sizes (K = 322, 643, 1286, 2196, 3106), image queries only (text queries leave every row
# undecided in every arm at 0.96M), the k-means and snapped series and every centre
P2="--kinds image --sets ^(kmeans|snapped)-|^centres-[0-9]+$"
one laion 0 fit_laion-p10-500k_s1500_1 16,64,256 --nq 200 $P2
one laion 2 fit_laion-p10-2m_s1500_1 16,64,256,1024 --nq 200 $P2
one laion 3 fit_laion-p10-5m_s2196_1 16,64,256,1024 --nq 100 $P2
one laion 4 fit_laion-p10-10m_s3106_1 16,64,256,1024 --nq 100 $P2
# phase 2b: the per-row ladder and the centres read in blocks (ladder.py), image queries; the 9.65M size also at a second
# seed of the fit. One thread a process, several at once.
lad() { [ -f "$D/laion/$1/ladder.json" ] || OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 py ladder.py laion "$1" --nq 200 --nqc 50 > "$D/laion/$1/ladder.log" 2>&1; }
[ -f "$D/laion/fit_laion-p10-10m_s3106_2/meta.json" ] || py fit.py laion 4 --seed 2
[ -f "$D/laion/fit_laion-p10-10m_s3106_2/covering.json" ] || py covering.py laion fit_laion-p10-10m_s3106_2 --A 1024 2>&1 | grep -v WARNING
lad fit_laion-p10-2m_s1500_1 & lad fit_laion-p10-5m_s2196_1 & lad fit_laion-p10-10m_s3106_1 & lad fit_laion-p10-10m_s3106_2 & wait
