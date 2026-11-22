#!/bin/bash
# Build the vexact_py wheel (bench/annb/vexact-py, which compiles WORKTREE/rust) from a worktree and install it into a
# venv, in one command. Builds run on cores 0-2 with 2 cargo jobs (BRIEF.md etiquette).
#
# usage: build_wheel.sh WORKTREE VENV [avx2|native]
#   WORKTREE  a checkout of the repository (e.g. /home/user/ann-work/wt/<you>)
#   VENV      a venv path; created (python 3.13 + numpy h5py matplotlib pyyaml maturin scipy) if missing
#   avx2      (default) RUSTFLAGS="-C target-cpu=x86-64-v3": the owner's machine class, PRIMARY for timings
#   native    RUSTFLAGS="-C target-cpu=native": AVX-512 on this Xeon (secondary check)
# Each flavour has its own cargo target dir (WORKTREE/bench/annb/vexact-py/target-<flavour>), so switching flavours
# does not rebuild from scratch. The wheel lands in WORKTREE/bench/annb/vexact-py/wheels-<flavour>/ and is
# force-reinstalled into VENV; VENV/vexact-build.txt records what was built (commit, dirty diff hash, flags).
# Note: RUSTFLAGS overrides rust/.cargo/config.toml (which says native) -- and that config is not even read when
# building from bench/annb/vexact-py, so a flavour must always be given explicitly (this script does).
set -euo pipefail
WT=$(cd "$1" && pwd)
VENV=$2
FLAVOUR=${3:-avx2}
case $FLAVOUR in
  avx2) RF="-C target-cpu=x86-64-v3";;
  native) RF="-C target-cpu=native";;
  *) echo "flavour is avx2 or native, not $FLAVOUR" >&2; exit 2;;
esac
PYDIR=$WT/bench/annb/vexact-py
[ -f "$PYDIR/Cargo.toml" ] || { echo "$WT has no bench/annb/vexact-py" >&2; exit 2; }
if [ ! -x "$VENV/bin/python" ]; then
  echo "== creating $VENV"
  taskset -c 0-2 uv venv --python 3.13 "$VENV"
  taskset -c 0-2 uv pip install --python "$VENV/bin/python" numpy h5py matplotlib pyyaml 'maturin>=1.7,<2' scipy
fi
VENV=$(cd "$VENV" && pwd)
OUT=$PYDIR/wheels-$FLAVOUR
rm -rf "$OUT"
T0=$(date +%s)
echo "== building $WT ($(git -C "$WT" rev-parse --short HEAD)) flavour $FLAVOUR: RUSTFLAGS=\"$RF\""
(
  cd "$PYDIR"
  RUSTFLAGS="$RF" CARGO_BUILD_JOBS=2 CARGO_TARGET_DIR="$PYDIR/target-$FLAVOUR" \
    taskset -c 0-2 "$VENV/bin/maturin" build --release -o "$OUT" --interpreter "$VENV/bin/python"
)
WHL=$(ls "$OUT"/vexact_py-*.whl)
taskset -c 0-2 uv pip install --python "$VENV/bin/python" --force-reinstall --no-deps "$WHL"
T1=$(date +%s)
DIRTY=$(git -C "$WT" status --porcelain --untracked-files=no -- rust bench/annb/vexact-py | wc -l)
DIFFH=$(git -C "$WT" diff HEAD -- rust bench/annb/vexact-py | sha1sum | cut -c1-12)
cat > "$VENV/vexact-build.txt" <<EOF
worktree=$WT
commit=$(git -C "$WT" rev-parse HEAD)
dirty_files=$DIRTY
diff_sha1=$DIFFH
flavour=$FLAVOUR
rustflags=$RF
wheel=$WHL
built=$(date -Iseconds)
build_seconds=$((T1 - T0))
EOF
"$VENV/bin/python" -I -c "import vexact_py, sys; print('installed', vexact_py.__file__)"
echo "== done in $((T1 - T0)) s; recorded in $VENV/vexact-build.txt"
