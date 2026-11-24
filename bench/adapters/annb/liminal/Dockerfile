FROM ann-benchmarks

RUN apt-get update && apt-get install -y curl
RUN curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain 1.97.0
ENV PATH=/root/.cargo/bin:$PATH
RUN pip install scipy 'maturin>=1.7,<2'

# the library at the pinned revision and the bindings (python/), put here by bench/adapters/annb/install.sh
COPY ann_benchmarks/algorithms/liminal/src /home/app/liminal
RUN cd /home/app/liminal/python \
 && RUSTFLAGS="-C target-cpu=native" CARGO_TARGET_DIR=/tmp/target maturin build --release -o /tmp/wheels \
 && pip install /tmp/wheels/*.whl && rm -rf /tmp/target /tmp/wheels
RUN python -c 'import pyliminal'
