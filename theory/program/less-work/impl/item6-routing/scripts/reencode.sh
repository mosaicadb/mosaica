#!/bin/bash
# Re-encode one of item 6's 1M indexes with the current build, keeping its fit (same partition): the fit's Xs.npy is
# regenerated exactly from the index's own stored vectors (laion10m/b10.py xs: Xs[r] = vectors[ent_row[perm[r]]]),
# the old encoding removed, the CLI run under `heavy`, Xs.npy dropped. Its cost constants are timed again at the next
# first open (lw.py counts, quiet machine).
#   reencode.sh NAME
set -euo pipefail
W=$(cd "$(dirname "$0")/../../../../../.." && pwd)
B10=$W/theory/program/less-work/impl/laion10m/b10.py
D=/home/user/liminal-data/idx/$1
T=/home/user/liminal-data/work/item6/Xs-$1.npy
python3 -I $B10 xs "$D" --from "$D" --out "$T"
rm -rf "$D/encoded" "$D/encoded.lock" "$D/encoded.install.lock" "$D/compute-constants.txt" "$D/compute-constants.lock"
mv "$T" "$D/Xs.npy"
/home/user/liminal-data/heavy "$W/target/release/liminal" --v2 --index "$D" --rebuild > "$D/rebuild.log" 2>&1
rm -f "$D/Xs.npy"
python3 - "$D" <<'EOF'
import json, os, sys
d = sys.argv[1]
b = json.load(open(os.path.join(d, "build.json")))
b["lib"] = json.load(open(os.path.join(d, "encoded", "index.json"))).get("lib")
b["note"] = b.get("note", "") + "; re-encoded from its own fit by item6 reencode.sh"
json.dump(b, open(os.path.join(d, "build.json"), "w"), indent=1)
print(d, "lib", b["lib"])
EOF
