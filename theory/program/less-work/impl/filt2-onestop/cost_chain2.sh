#!/bin/bash
# The second round of calibration-cost runs (after refining at k = 1 over-fitted LAION text's 0.99 in cost_chain.sh):
# the refinement carried below the own k and measured at the largest k only (on 200 queries), with today's or the
# default width at the own k, and with 3 bisection steps.
cd "$(dirname "$0")"
V="high,line,sub=100:200 bisect=3,high,line,sub=100:200 nowidth,high,line,sub=100:200"
bash cost.sh laion text $V
bash cost.sh laion image $V
bash cost.sh glove item $V
