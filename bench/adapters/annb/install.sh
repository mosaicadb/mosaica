#!/bin/bash
# Add LIMINAL to an ANN-Benchmarks checkout as the algorithm `liminal` and build its image.
# usage: bash bench/adapters/annb/install.sh ANN_BENCHMARKS_DIR [REV]
#   The library (crates/ and the workspace's Cargo.toml and Cargo.lock) comes from REV (default: the pinned revision
#   below), so work on crates/ does not change what is benchmarked until the pin moves; the bindings (python/) and the
#   algorithm files come from this working tree. The image is built with -C target-cpu=native: build it on the
#   machine that runs the benchmark. Revisions before the workspace layout (crates/liminal) are refused; the pin
#   before it was d9996062bda436fa399b981e24dd77b739df11bc, benchmarked with this script as it was then.
set -euo pipefail
PIN=a1292278dc4e5fa657822b6b513fbfc38922fa32
AB=$(cd "$1" && pwd)
REV=${2:-$PIN}
# the bindings in this tree need the workspace layout and the library's approximate queries
git -C "$(dirname "$0")" cat-file -e "$REV:crates/liminal/src/v2/adaptive.rs" 2>/dev/null || {
  echo "$REV has no crates/liminal/src/v2/adaptive.rs (older than the workspace layout the bindings in this tree need): pass a newer REV, or move PIN in bench/adapters/annb/install.sh" >&2
  exit 2
}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
ALG=$AB/ann_benchmarks/algorithms/liminal
[ -f "$AB/install.py" ] || { echo "$AB is not an ANN-Benchmarks checkout (no install.py)" >&2; exit 2; }
rm -rf "$ALG"
mkdir -p "$ALG/src"
cp "$HERE"/liminal/{__init__.py,module.py,config.yml,Dockerfile} "$ALG/"
git -C "$ROOT" archive "$REV" Cargo.toml Cargo.lock crates/liminal-cli crates/liminal/Cargo.toml crates/liminal/build.rs \
  crates/liminal/src crates/liminal/tools | tar -x -C "$ALG/src"
git -C "$ROOT" ls-files -z python | (cd "$ROOT" && xargs -0 tar -c) | tar -x -C "$ALG/src"
echo "$REV" > "$ALG/src/REV"
cd "$AB"
docker image inspect ann-benchmarks >/dev/null 2>&1 || docker build --rm -t ann-benchmarks -f ann_benchmarks/algorithms/base/Dockerfile .
docker build --rm -t ann-benchmarks-liminal -f ann_benchmarks/algorithms/liminal/Dockerfile .
