#!/bin/bash
# prep_copy.sh DS REV: a hard-linked copy of the fit, encoded on cores 0-7, constants timed alone on core 11
DS=$1; REV=$2; E=/home/joe/code/vexact-visitorder-env; X=/home/joe/code/vexact-data/sampled/idx/$DS-$REV
rm -rf $X; cp -al /home/joe/code/vexact-data/suite/fit/$DS $X; rm -f $X/compute-constants.txt
nice -n 19 taskset -c 0-7 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X')" 2>/dev/null
rm -f $X/compute-constants.txt
taskset -c 11 $E/b$REV/bin/python -I -c "import vexact_py; vexact_py.Index('$X', core=11)" 2>&1 | grep "measured constants" | cut -c1-120
