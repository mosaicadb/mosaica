"""Clairvoyant factor in a normal M3 model at the suite's shape (K = 500, 2,000 rows a cluster). numpy only."""
import sys
import numpy as np
sys.path.insert(0, "/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad")
import ladder_sim_lib as L
targets = (0.8, 0.9, 0.95)
for sb in (1.0, 1.75, 3.0):
    L.run(500, 2000, 10, sb, 0.0, 0.2, 30, (), targets, f"normal shape, K=500, n_c=2000, centres spread {sb}")
for sb in (1.0, 3.0):
    L.run(500, 2000, 10, sb, 0.15, 0.2, 30, (), targets, f"radial cv 0.15, K=500, n_c=2000, centres spread {sb}")
