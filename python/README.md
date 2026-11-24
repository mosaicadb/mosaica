# pyliminal

Python bindings (pyo3) over the LIMINAL library in [`../crates/liminal`](../crates/liminal). Today they serve the
benchmarks: they open an index directory written by
[`crates/liminal/tools/fit.py`](../crates/liminal/tools/fit.py), build and save the index on first open, and answer
exact and approximate k-NN and threshold queries one at a time, within a visible set
(`Index(dir)`, `knn`, `knn_approx`, `threshold`, `threshold_approx`, `set_visible`). The API will change as this
becomes the public Python library.

## Build

Needs Rust and [maturin](https://www.maturin.rs/). Build for the machine you will run on:

```bash
cd python
RUSTFLAGS="-C target-cpu=native" maturin build --release -o /tmp/wheels
pip install /tmp/wheels/pyliminal-*.whl
```

The package is outside the repository's Cargo workspace and keeps its own `Cargo.lock`: the library's source
fingerprint covers the workspace's lock file, so pyo3's versions do not make saved indexes stale.
