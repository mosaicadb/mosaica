#!/bin/bash
# Add LIMINAL to a VIBE checkout as the algorithm `liminal` and build its Apptainer image.
# usage: bash bench/adapters/vibe/install.sh VIBE_DIR [REV]
#   The library comes from REV (default: the pin in bench/adapters/annb/install.sh); the bindings (python/) and
#   module.py come from this working tree and are shared with the ANN-Benchmarks integration. The image is built with
#   -C target-cpu=native: build it on the machine that runs the benchmark.
set -euo pipefail
PIN=$(sed -n 's/^PIN=//p' "$(dirname "$0")/../annb/install.sh")
VIBE=$(cd "$1" && pwd)
REV=${2:-$PIN}
# the bindings in this tree need the workspace layout and the library's approximate queries
git -C "$(dirname "$0")" cat-file -e "$REV:crates/liminal/src/v2/adaptive.rs" 2>/dev/null || {
  echo "$REV has no crates/liminal/src/v2/adaptive.rs (older than the workspace layout the bindings in this tree need): pass a newer REV, or move PIN in bench/adapters/annb/install.sh" >&2
  exit 2
}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
ALG=$VIBE/vibe/algorithms/liminal
[ -f "$VIBE/install.sh" ] && [ -d "$VIBE/vibe/algorithms" ] || { echo "$VIBE is not a VIBE checkout (no vibe/algorithms)" >&2; exit 2; }
rm -rf "$ALG"
mkdir -p "$ALG/src"
cp "$HERE/../annb/liminal/module.py" "$HERE/liminal/config.yml" "$ALG/"
touch "$ALG/__init__.py"
sed "s|@SRC@|$ALG/src|" "$HERE/liminal/image.def" > "$ALG/image.def"
git -C "$ROOT" archive "$REV" Cargo.toml Cargo.lock crates/liminal-cli crates/liminal/Cargo.toml crates/liminal/build.rs \
  crates/liminal/src crates/liminal/tools | tar -x -C "$ALG/src"
git -C "$ROOT" ls-files -z python | (cd "$ROOT" && xargs -0 tar -c) | tar -x -C "$ALG/src"
echo "$REV" > "$ALG/src/REV"
cd "$VIBE"
./install.sh --algorithm liminal --force
