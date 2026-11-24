# LIMINAL

**LIMINAL: A Level-wise Interval Membership Index for Nearness Above a Limit** — exact, per-viewer threshold retrieval
over billions of vectors.

Given a query vector q and a threshold t, LIMINAL returns every item whose similarity to q is at least t, and from the
same index the exact k nearest, computed only over the items a viewer may see (a Roaring bitmap), while reading a small
fraction of the data. Each item is decided by a bound that holds for that item alone, so the result is a plain set that
composes with any other filter. An approximate mode trades a measured recall for speed.

LIMINAL is a research prototype on its way to a Rust crate (`liminal-index`) and a Python library (`pyliminal`). It
started as a possible feature for Mosaica and may become its own project; this repository holds no Mosaica code.

## Layout

| Path | What |
|---|---|
| [`crates/liminal/`](crates/liminal/) | The library, package `liminal-index` (imported as `liminal`), and its Python tools (`tools/`: the numpy fit the benchmarks and the test fixture use, and the certificate tables) |
| [`crates/liminal-cli/`](crates/liminal-cli/) | The `liminal` binary: create an index, query it, and run the studies on it |
| [`python/`](python/) | `pyliminal`, the Python bindings (pyo3, built with maturin) |
| [`design/`](design/) | The index as built ([`system.md`](design/system.md)), the decisions it is held to, and the roadmap |
| [`theory/`](theory/) | The mathematics: certificates, floors, the randomised levels, cost laws, approximate k-NN, open problems, what was ruled out; every claim tagged proved, refereed, measured or conjectured ([`LEDGER.md`](theory/LEDGER.md)) |
| [`bench/`](bench/) | The benchmark suite against faiss, HNSW, ACORN, DiskANN, PDX-BOND and pgvector on public datasets, with its reports and plots (`results/`), and LIMINAL as an algorithm in ANN-Benchmarks and VIBE (`adapters/`) |
| [`research/`](research/) | The studies that led here, frozen as the record: scripts, logs and reports, indexed in its README |
| `docs/` | User documentation, to come with a stable API |

## Start here

- [`design/system.md`](design/system.md): what LIMINAL answers, what it stores, how a query runs, and what it costs.
- [`theory/README.md`](theory/README.md): the notes on the mathematics, chapter by chapter, and how claims are tagged.
- [`bench/README.md`](bench/README.md) and [`bench/results/`](bench/results/): how it compares with other systems.

## Building

Stable Rust, release builds with `-C target-cpu=native` (set in `.cargo/config.toml`); AVX2 with FMA and F16C, or
AVX-512. Making an index (`liminal ... create`) runs in Rust alone; the test fixture and the benchmarks use the numpy fit
in `crates/liminal/tools/` (numpy and scipy).

```bash
cargo build --release                                   # the library and the liminal binary
python3 -I crates/liminal/testdata/make_synth.py        # once, before the tests: the test fixture's arrays
cargo test --release
```

See [`crates/liminal/README.md`](crates/liminal/README.md) to make and query an index, and
[`python/README.md`](python/README.md) for the Python package.
