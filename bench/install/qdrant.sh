#!/bin/bash
# Fetch Qdrant's server as the static release binary (x86_64, musl: no shared libraries, so it runs anywhere and is
# started by the adapter as a child process inside the run's memory cgroup, as DiskANN's server is; docker would put
# it in the daemon's cgroup instead). Pinned to a release and checked against the SHA-256 recorded here. Point the
# suite at it with QDRANT_BIN=DIR/qdrant. The adapter talks to it over REST with the standard library (no client
# package).
# usage: bash bench/install/qdrant.sh DIR
set -euo pipefail
DIR=$1
VERSION=v1.20.2
SHA256=7c3e956b97830a9faa6391540330380c2fa4aa2f92df99bd8d1880a703b922af   # GitHub's digest for the asset
ASSET=qdrant-x86_64-unknown-linux-musl.tar.gz
mkdir -p "$DIR"
cd "$DIR"
if [ ! -f "$ASSET" ]; then
  curl -fL --retry 5 -o "$ASSET.part" "https://github.com/qdrant/qdrant/releases/download/$VERSION/$ASSET"
  mv "$ASSET.part" "$ASSET"
fi
GOT=$(sha256sum "$ASSET" | cut -d' ' -f1)
if [ "$GOT" != "$SHA256" ]; then
  echo "checksum mismatch for $ASSET: $GOT, expected $SHA256" >&2
  exit 1
fi
tar xzf "$ASSET" qdrant
./qdrant --version
echo "fetched $DIR/qdrant ($VERSION, sha256 $GOT); export QDRANT_BIN=$DIR/qdrant"
