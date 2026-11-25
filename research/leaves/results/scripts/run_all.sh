#!/bin/bash
# the rest of phase 1, one after another: 2M, then the compare suite's filtered 1M datasets
E=/home/joe/code/liminal-leaves-env
until grep -q 'drive leaves-size laion-p10-1m done' $E/drive2-p10-1m.log; do sleep 10; done
$E/drive2.sh leaves-size laion-p10-2m "16000 8000 2000" > $E/drive2-p10-2m.log 2>&1
$E/drive2.sh leaves-compare laion-clip-512-normalized "16000 8000 2000" > $E/drive2-laion-clip.log 2>&1
$E/drive2.sh leaves-compare yahoo-minilm-384-normalized "16000 8000 2000" > $E/drive2-yahoo.log 2>&1
echo "run_all done" >> $E/run_all.log
