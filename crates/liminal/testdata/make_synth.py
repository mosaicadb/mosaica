# Makes testdata/synth4k, the fitted index the end-to-end tests build: 4,000 unit vectors in 64 dimensions drawn
# around 40 directions with a spread that varies by direction, fitted by tools/fit.py at 125 items per cluster.
# usage: python3 -I make_synth.py [--record]   (needs numpy and scipy; writes beside this file; deterministic)
# The arrays are not committed; their checksums are (synth4k.fnv), because the tests that compare against values recorded
# on this fixture (synth4k_reference_hashes, knn2_fast_is_unchanged, the_exact_paths_are_unchanged) hold only for the
# arrays they were recorded on, and numpy's or scipy's version can change what this script writes. After writing the
# arrays it says whether they are the recorded ones; --record writes their checksums to synth4k.fnv instead (only when
# the reference values are recorded again).
import json, os, platform, subprocess, sys, tempfile
import scipy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "synth4k")
N, D, C = 4000, 64, 40

rng = np.random.default_rng(20261115)
centres = rng.standard_normal((C, D))
centres /= np.linalg.norm(centres, axis=1, keepdims=True)
spread = rng.uniform(0.15, 0.6, C)
which = rng.integers(0, C, N)
X = centres[which] + spread[which, None] * rng.standard_normal((N, D)) / np.sqrt(D)
X /= np.linalg.norm(X, axis=1, keepdims=True)

with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "synth4k.npy")
    np.save(src, X.astype(np.float32))
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "tools", "fit.py"), src, OUT, "--per-cluster", "125",
                    "--basis", "pca", "--groups", "by-k8", "--cert-time", "120"], check=True)
meta_path = os.path.join(OUT, "meta.json")
meta = json.load(open(meta_path))
meta["source"] = "testdata/make_synth.py"
json.dump(meta, open(meta_path, "w"), indent=1)


def fnv(name):
    """FNV-1a (64-bit) of an array as e2e.rs's `fixture_sums` takes it: its type and shape as "<f2 [4000, 64]\n",
    then its bytes in C order."""
    a = np.load(os.path.join(OUT, name))
    h = 0xCBF29CE484222325
    for b in f"{a.dtype.str} [{', '.join(map(str, a.shape))}]\n".encode() + np.ascontiguousarray(a).tobytes():
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016x}"


SUMS = os.path.join(HERE, "synth4k.fnv")
got = {f: fnv(f) for f in sorted(os.listdir(OUT)) if f.endswith(".npy")}
made = f"numpy {np.__version__}, scipy {scipy.__version__}, Python {platform.python_version()}"
if "--record" in sys.argv[1:]:
    with open(SUMS, "w") as fh:
        fh.write(f"# synth4k's arrays as make_synth.py wrote them ({made}); FNV-1a of type, shape and bytes\n")
        fh.writelines(f"{f} {h}\n" for f, h in got.items())
    print(f"recorded the checksums of {len(got)} arrays in {SUMS}")
else:
    lines = [l.split() for l in open(SUMS) if l.strip() and not l.startswith("#")]
    want = {f: h for f, h in lines}
    bad = sorted(f for f in set(got) | set(want) if got.get(f) != want.get(f))
    if bad:
        print(f"synth4k DIFFERS from the recorded fixture in {', '.join(bad)} ({made}; recorded with "
              f"{open(SUMS).readline().strip()}): the tests that compare against recorded values will say so and fail")
    else:
        print(f"synth4k matches the recorded fixture ({len(got)} arrays; {made})")
