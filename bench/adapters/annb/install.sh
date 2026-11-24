#!/bin/bash
# Add the fast-scan index to an ANN-Benchmarks checkout as the algorithm `vexact` and build its image.
# usage: bash bench/adapters/annb/install.sh ANN_BENCHMARKS_DIR [REV]
#   crates/liminal/ and research/combined-design/ come from REV (default: the pinned revision below), so work on crates/liminal/ does not change what is
#   benchmarked until the pin moves; the bindings (vexact-py) and the algorithm files come from this working tree.
#   The image is built with -C target-cpu=native: build it on the machine that runs the benchmark.
set -euo pipefail
PIN=d9996062bda436fa399b981e24dd77b739df11bc
AB=$(cd "$1" && pwd)
REV=${2:-$PIN}
# the bindings in this tree need the library's approximate queries (crates/liminal/src/v2/adaptive.rs): refuse an older crates/liminal/
git -C "$(dirname "$0")" cat-file -e "$REV:rust/src/v2/adaptive.rs" 2>/dev/null || {
  echo "crates/liminal/ at $REV is older than the bindings in this tree need (it has no crates/liminal/src/v2/adaptive.rs): pass a newer REV, or move PIN in bench/adapters/annb/install.sh" >&2
  exit 2
}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
ALG=$AB/ann_benchmarks/algorithms/vexact
[ -f "$AB/install.py" ] || { echo "$AB is not an ANN-Benchmarks checkout (no install.py)" >&2; exit 2; }
rm -rf "$ALG"
mkdir -p "$ALG/src/bench/annb"
cp "$HERE"/vexact/{__init__.py,module.py,config.yml,Dockerfile} "$ALG/"
git -C "$ROOT" archive "$REV" crates/liminal/build.rs crates/liminal/src crates/liminal/tools crates/liminal/Cargo.toml Cargo.lock research/combined-design/core.py | tar -x -C "$ALG/src"
cp -r "$HERE/vexact-py" "$ALG/src/bench/annb/"
echo "$REV" > "$ALG/src/REV"
cd "$AB"
docker image inspect ann-benchmarks >/dev/null 2>&1 || docker build --rm -t ann-benchmarks -f ann_benchmarks/algorithms/base/Dockerfile .
docker build --rm -t ann-benchmarks-vexact -f ann_benchmarks/algorithms/vexact/Dockerfile .
