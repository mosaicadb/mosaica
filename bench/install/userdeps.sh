#!/bin/bash
# The native systems' build libraries without root: Ubuntu's packages (the ones diskann.sh and nemoann.sh name for
# apt) downloaded with `apt-get download` and unpacked into PREFIX, for a machine where apt-get install is not
# allowed. The install scripts take DEPS=PREFIX and then compile and link against PREFIX/usr, with an RPATH (which also
# serves the libraries' own dependencies), so the binaries run without LD_LIBRARY_PATH. It assumes Ubuntu 22.04
# (jammy): the package names below are jammy's, and another release names boost and some libraries differently.
# usage: bash bench/install/userdeps.sh PREFIX
set -euo pipefail
PREFIX=$(mkdir -p "$1" && cd "$1" && pwd)
DEBS=$PREFIX/debs
mkdir -p "$DEBS"
cd "$DEBS"
apt-get download libopenblas-dev libopenblas0-pthread libopenblas-pthread-dev libgfortran5 liblapack3 \
  liblapacke liblapacke-dev libtmglib3 libtmglib-dev libaio1 libaio-dev libgoogle-perftools-dev \
  libgoogle-perftools4 libtcmalloc-minimal4 libunwind8 libboost-program-options1.74-dev \
  libboost-program-options1.74.0 libboost1.74-dev
for f in *.deb; do dpkg -x "$f" "$PREFIX"; done
# the unversioned names apt's alternatives would make
L=$PREFIX/usr/lib/x86_64-linux-gnu
ln -sf openblas-pthread/libopenblas.so.0 "$L/libopenblas.so"
ln -sf openblas-pthread/libopenblas.so.0 "$L/libopenblas.so.0"
ln -sf openblas-pthread/libblas.so.3 "$L/libblas.so.3"
ln -sf libboost_program_options.so.1.74.0 "$L/libboost_program_options.so"
echo "unpacked into $PREFIX; pass DEPS=$PREFIX to install/diskann.sh and install/nemoann.sh"
