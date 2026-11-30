#!/bin/bash
# Build NemoANN (github.com/GyuyeongKim/NemoANN-public, MIT, SoCC 2026: a modified PipeANN with filter checks before
# each SSD read and graph tunneling) at a pinned commit, with install/nemoann.patch, against OpenBLAS (its CMake takes
# any BLAS; MKL is not needed), and the suite's driver ../native/nemoann_bench.cpp. Point the suite at the directory
# with NEMOANN_DIR=DIR (the adapter runs DIR/build/tests/{build_disk_index,build_memory_index,utils/gen_random_slice}
# and DIR/nemoann_bench).
# The patch: (1) NEMO_SQPOLL_CPU pins each io_uring ring's kernel polling thread to that CPU (IORING_SETUP_SQ_AFF),
# so the poller does not share the search thread's core; without it the kernel lets the poller run on any online CPU;
# a ring that cannot be set up aborts with the reason (upstream ignores the error). (2) The neighbour store is read into
# anonymous memory instead of being mapped from its file (MAP_PRIVATE | MAP_POPULATE), so that a memory cgroup cannot
# drop it as page cache: the store is meant to be held in memory, and the paper counts it so.
# usage: [DEPS=PREFIX] [JOBS=N] bash bench/install/nemoann.sh DIR
#   Needs g++ (C++17, OpenMP), cmake 3.13+ (pip install cmake will do), and (apt) libopenblas-dev
#   libgoogle-perftools-dev; liburing 2.10 is built from the repository's submodule. Without root, DEPS=PREFIX
#   points at what install/userdeps.sh unpacked. About 2 minutes on 6 cores.
set -euo pipefail
DIR=$1
HERE=$(cd "$(dirname "$0")" && pwd)
NATIVE=$HERE/../native
JOBS=${JOBS:-$(nproc)}
COMMIT=da369fedef2fd13ea70110ed6c8ff707ed6c8f45   # main on 2026-11-29 ("Add an animation of filtered search")
[ -e "$DIR/.git" ] || git clone https://github.com/GyuyeongKim/NemoANN-public.git "$DIR"
DIR=$(cd "$DIR" && pwd)
cd "$DIR"
git checkout -q -- . && git checkout -q "$COMMIT"
git submodule update --init third_party/liburing   # liburing 2.10 (a75ea24)
git apply "$HERE/nemoann.patch"
if [ ! -f third_party/liburing/src/liburing.a ]; then
  (cd third_party/liburing && ./configure && make -C src -j"$JOBS")
fi
INC=() LIB=() RP=""
if [ -n "${DEPS:-}" ]; then
  U=$DEPS/usr
  L=$U/lib/x86_64-linux-gnu
  INC=(-I"$U/include" -I"$U/include/x86_64-linux-gnu" -I"$U/include/x86_64-linux-gnu/openblas-pthread")
  RP="$L:$L/openblas-pthread:$L/lapack"
  LIB=(-L"$L" -L"$L/openblas-pthread" -Wl,--disable-new-dtags,-rpath,"$RP")
fi
CFLAGS="${INC[*]:-}"
LFLAGS="${LIB[*]:-}"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBLA_VENDOR=OpenBLAS \
  ${DEPS:+-DCMAKE_PREFIX_PATH="$DEPS/usr"} \
  ${DEPS:+-DBLAS_LIBRARIES="$DEPS/usr/lib/x86_64-linux-gnu/openblas-pthread/libopenblas.so"} \
  -DCMAKE_CXX_FLAGS="$CFLAGS" -DCMAKE_EXE_LINKER_FLAGS="$LFLAGS"
cmake --build build -j"$JOBS"
# the driver, against the library the build made (the same flags as its CMakeLists.txt)
# (ADDITIONAL_DEFINITIONS, which NemoANN's CMakeLists.txt adds to the library, goes to the driver too: the two must
# agree on the structures they share)
g++ -std=c++17 -O3 -march=native -mtune=native -fopenmp -DNDEBUG -DBG_IO_THREAD -DOVERLAP_INIT \
  ${ADDITIONAL_DEFINITIONS:-} \
  $(grep -q USE_AVX2 build/src/CMakeFiles/nemoann.dir/flags.make 2>/dev/null && echo -DUSE_AVX2) \
  -Iinclude -Iinclude/tsl/include -Ithird_party/liburing/src/include ${INC[@]+"${INC[@]}"} \
  "$NATIVE/nemoann_bench.cpp" build/src/libnemoann.a -o nemoann_bench \
  -Lthird_party/liburing/src ${LIB[@]+"${LIB[@]}"} -luring -ltcmalloc -lopenblas
echo "built $DIR/nemoann_bench; export NEMOANN_DIR=$DIR"
