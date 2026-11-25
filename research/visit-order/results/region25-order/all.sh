#!/bin/bash
# every dataset through both studies, one after the other (run.sh beside this file, copied to the study's directory)
cd /home/joe/code/vexact-data/sc-study
for p in "yahoo-minilm-384-normalized yahoo" "laion-clip-512-normalized laion" "arxiv-nomic-768-normalized arxiv" "landmark-dino-768-cosine landmark" "bioclip2-768 bioclip" "inaturalist-resnet-2048-cosine inat" "glove-100-angular glove" "sift-128-euclidean sift"; do
  set -- $p
  ./run.sh $1 $2 || echo "FAILED order $2"
  ./run.sh $1 $2 study_region_probe || echo "FAILED probe $2"
  echo "done $2 $(date +%T)"
done
