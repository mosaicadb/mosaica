#!/bin/bash
# every set again with the final harness (core 0, one thread)
W=/home/user/liminal-data/work/referee-cheap-open
cd $W
./run_all.sh laion_pc1000_s0 laion "text image" 1000
./run_all.sh glove_pc2000_s0 glove "item" 1000
echo FINALDONE
