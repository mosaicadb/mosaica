# LAION large check: plan (target 4.82M; the 9.65M plan below is kept as history)

## A. Change of target, 25 November 2026 (late): 4.82M

The owner's large check is **4.82M, not 9.65M**. The queued 9.65M prep was cancelled before it took the lock (nothing
written). Everything below section A was written for 9.65M and is kept as the record; the scripts take both sizes
(`DATA=laion5m`, now the default of `run5m.sh`, formerly `run10m.sh`, and of `b10.py`).

**Population: as the leaves study.** Its 4.82M is the size suite's `laion-p10-5m` (bench/datasets.py; leaves REPORT,
"Phase 2": "laion-p10-5m (4,823,354 rows)"): a **nested half of the first 10 parts**, not the first 5 parts. Per part i,
rows `perm_i[:round(0.5 n_i)]` of `default_rng(20261117 + i)`, in part order (`prep10m.py --fractions 0.5 --names
laion5m`, the same rule as prep_scale). Queries as section 1 (1,000 text of text_emb_0, 1,000 held-out images of part
10; the leaves study's 100 + 100 are a subset), top-100 truth on the stored values, `qtrain_text` (20,000; truth for
2,000) and `qtrain_image` (2,000).

**Today's rules at N = 4,823,354**: max(1,000, isqrt N) = **2,196 rows a cluster, K = 2,196** (k-means may drop a few
empty clusters; the leaves table lists 2,195 for the rule at 4.82M), and by-n groups round(N / 131,072) = **G = 37**.
The handover's 50,000-row form gives 37 too (n = 512).

**Arms for item 2** (one fit seed, same partition; only `--groups` differs):

| G | clusters a group (K = 2,196) | rows a group | |
|---|---|---|---|
| 37 (`by-n`) | 59 | 130k | today's rule |
| 19 | 116 | 254k | half |
| 10 | 220 | 482k | a quarter (the 10M plan's 74 / 38 / 20 had the same rows a group) |
| 5 (optional) | 439 | 965k | an eighth; near the 1M rule's group count (8) |

**Disk** [est, as section 2.2 scaled to N]: corpus 4.94 GB; Xs.npy 4.94 GB (only during an encode); index ≈ 6.44 GB
(4.94 stored vectors + ~1.50 codes and maps); fit files ~0.08 GB.

| step | peak → at rest (this check's files) |
|---|---|
| prep | 6.0 → 4.94 |
| fits (each: corpus + Xs, Xs then dropped; the last kept for the first encode) | 9.9 → 9.9 |
| encode 37 (Xs + index; corpus kept) | 16.3 → 11.4 |
| shared arms 19o37, then 10o37 (section 3: Xs 4.94, then the index with the shared vectors removed and relinked) | 17.8 → 12.9, then 19.3 → 14.4 |
| or native arms (no sharing): 19, then 10 | 22.8 → 17.8, then 29.2 → 24.3 with the corpus (24.3 → 19.3 if the corpus is dropped after the fits) |

**RAM and timing**: one arm is 6.4 GB of mapped files and stays resident; two native arms 12.9 GB (borderline on an
idle machine), three native 19.3 GB (no); three arms sharing vectors.bin 4.94 + 3 × 1.5 = **9.4 GB (resident)**. So
at 4.82M the 9.65M workarounds are dropped: timing is plain `lw.py time` (its page-in is fine at 9.4 GB), after one
A/A' self-test (`run5m.sh selftest by-n`: 37 against itself, 5 passes, then `resident.py`); `time10m.py` (warm slots,
fault counts; `WARM=1 run5m.sh time ...`) stays only as the fallback if the self-test or the residency says pages are
missing. Stage V (the glove re-order check, section 3.4) still decides between three shared arms timed together
(preferred) and native arms timed in pairs (37 vs 19, 37 vs 10).

**Prep done** (25 Nov, 23:09–23:42, `run5m.sh prep` under `heavy`, 1,989 s): `prep/laion5m/` with corpus.npy
(4,823,354 × 512 f16, 4.94 GB), q_text / q_image (1,000 each), qtrain_text (20,000) / qtrain_image (2,000), truth
for q_* and the first 2,000 of each training sample; τ₁₀ mean 0.338 text, 0.812 image. Checks: truth ids in range and
scores sorted; a full scan for 2 text + 2 image queries gives the same top 10 [checked]. The downloads (9 parts,
100–360 s each, far below the 100 MB/s seen earlier) were most of the time under the lock; next time download the
parts first, outside the lock (+9 GB for a moment, or one part ahead). Free disk after: 23 GB (others' files moved too).

**Build used** (26 Nov): branch head 5c0951b exported to `/home/user/liminal-data/work/laion10m/src-5c0951b` and built
there through `heavy` (CLI `target/release/liminal`, its fit.py, and a pyliminal wheel in `venv/laion5m`), library
fingerprint **afee90436cb425d4**. The system pyliminal (6ffe78, the baseline indexes') and the main checkout's CLI
were left alone; both predated HEAD's `v2/adaptive.rs` changes.

**Stage V (glove 1M, `stagev.sh`) [measured]**: `l10v-glove_g64o16_s0` (g64's fit re-ordered to g16's cluster order)
encoded to a vectors.bin byte-identical to g16's (BLAKE2), now one inode with two names. Counts: recall, clusters
visited and groups set up equal native g64 within 0.3% at every psi; direct reads and stored vectors differed (1.5 vs
1.8 direct, 1,888 vs 2,016 stored at 0.9) only because each index had timed its own cost constants (`cl_us` 5.27 vs
3.58 us). With native g64's constants given to the re-ordered index (`constants.py`), its counts match within 0.6%
(direct 1.8 / 4.6 / 22.3 vs 1.8 / 4.6 / 22.1; stored 2,018 / 3,358 / 10,393 vs 2,016 / 3,354 / 10,336 at 0.9 / 0.95 /
0.99). Timing: inconclusive, 1 of 7 passes kept (calibration moved 24 to 37% with both locks held and only this
worker running: host noise); that one pass gave re-ordered / native 1.036 / 1.048 / 1.013. Repeat when the host is
quieter before relying on shared arms for times.

**Cost constants shared between arms.** The constants (`compute-constants.txt`) are keyed to the index (shape, group
count, plan hash, vectors file: `adaptive.rs` compute_key) and timed on it at first open, but they are per-unit machine
costs; between two indexes of the same vectors they differed by 47% (`cl_us`), which would steer each group arm's
direct / index split at random. So every 4.82M arm gets the 37 arm's constants under its own key (`run5m.sh constants G
by-n`, `constants.py`; own timing kept in `compute-constants.own.txt`), and counts taken before are redone with
`--force`.

**G = 37 arm (`laion5m_g37_s0`) [measured]**: fit 453 s of compute (K = 2,196, clusters of 1 to 7,689 rows, G = 37,
groups of 30k to 300k rows), Xs.npy = corpus-derived on 100k rows; encode 254.5 s, anonymous memory at most 366 MB
(rebuild.log), peak RSS 8.1 GB (fit) and 7.0 GB (encode) including mapped file pages; index 6.46 GB (vectors 4.94,
codes 1.34, rest 0.18). The wall times (1,669 s, 827 s) are mostly waits for BUILD.lock. Constants at its first open:
cl_us 6.31, grp_us 36.1, dir_us 1.11, rot_us 8.98. Counts (1,000 queries; recall 0.9 / 0.95 / 0.99):

| kind | psi | clusters opened | direct | groups set up | candidates | stored vectors |
|---|---|---|---|---|---|---|
| image | 4.20 / 4.86 / 6.52 | 9.7 / 20.3 / 91.3 | 0.0 / 0.1 / 0.6 | 2.6 / 3.8 / 8.9 | 26k / 54k / 234k | 1.8k / 2.1k / 3.6k |
| text | 4.87 / 5.72 / 7.22 | 35.3 / 90.6 / 432 | 1.2 / 3.0 / 13.1 | 7.0 / 12.3 / 25.1 | 82k / 204k / 947k | 6.5k / 13.8k / 66.7k |

The whole index was resident after the counts (resident.py). Disk after: 23 GB free; this check holds 11.5 GB
(prep 4.99, index 6.53) plus 1.4 GB of glove stage V indexes.

**Coordinator's alternative, kept open**: deterministic counts (groups set up, clusters opened) could still be taken
at 9.65M later, one arm at a time, since counts are not I/O-sensitive; not planned now.

**Stages** (`run5m.sh`; not started beyond the prep until the coordinator says): prep → fpcheck → [V] → `fit 19`,
`fit 10`, `fit by-n --keep-xs` → `reorder 19 37`, `reorder 10 37` → `encode by-n`, `sum by-n`, `counts by-n` →
`selftest by-n` → `xs 19o37 by-n`, `encode 19o37 by-n`, `counts 19o37` → same for `10o37` → `time by-n 19o37 10o37`.
CPU [est, scaled from LAION 1M on this machine]: prep 20–40 min, fit 0.75–1.5 h per arm, encode 20–30 min per arm,
counts 15–30 min per arm, timing 1–2 h: ~8–12 h of exclusive machine time.

---

# LAION ~10M check: plan (history; written for 9.65M)

25 November 2026. For `../../HANDOVER-implementation.md` item 2 (group rule at 10M, before fixing a cap), and the same
population and index for later checks of item 4 (one-price stop at K ≈ 3,100) and item 5 (cheap open). Follows
`../CONVENTIONS.md`. Scripts here; data under `/home/user/liminal-data/`. Tags: [checked] = run here on existing data,
read-only; [est] = estimate, to be replaced by the first measurement.

## 0. Verdict

- **Population**: the size suite's `laion-p10-10m` (the leaves study's 9.65M): all rows of LAION-400M img_emb parts
  0 to 9, **N = 9,646,707** (headers fetched [checked]). Today's rules give **3,105 rows a cluster, K = 3,107, and
  G = round(N / 131,072) = 74** (the handover's "76" is for 10.0M). The handover's proposed form
  max(1, min(round(N / (0.5 n²)), round(N / 50,000))) also gives **74** on LAION: at n = 512, 0.5 n² = 131,072 rows is
  above 50,000, so the min picks today's rule. The 50,000-row floor only binds below n ≈ 316 (glove, yahoo); at 10M
  LAION the only open question is the cap, so the arms are 74 / 38 / 20 (and 10).
- **Disk**: corpus 9.88 GB; one index 12.9 GB (9.88 stored vectors + ~3.0 codes and maps) [est from LAION 1M per-row
  sizes]; the fit's Xs.npy (9.88 GB) is only needed during an encode and is regenerated exactly when needed [checked],
  so **a build peaks at 22.8 GB** (Xs + index) once the corpus is gone, and fits peak at 19.8 GB (corpus + Xs).
  With the vectors shared between group arms (section 3), each further arm adds **3.0 GB at rest and 3 GB to the peak**.
- **RAM**: building fits (fit.py reads the f16 corpus through a memory map, no f32 copy, ~2–3 GB anonymous; the encode
  maps its input and output files, 0.1 GB anonymous at 1M). Querying: an index is all mapped files; one 9.65M arm
  is 12.9 GB against ~13–14 GB of page cache, two native arms cannot be resident together, and the stored vectors are
  read through the mapping at query time, so a slot that misses pages is I/O-bound. **Counts at 9.65M are fine;
  timing needs the warm-slot timer (`time10m.py`), a passing self-test, and preferably shared vectors** (two arms
  15.9 GB, three 18.9 GB mapped). Fallback: 4.82M (`laion-p10-5m`, 6.4 GB an index).
- **Hard links** (glove pair g16 / g64, `cmp` of all 45 files) [checked]: **no large file is byte-identical**. Only
  the cluster order differs: fit.py numbers clusters group-major; the partition is the same (1,089 clusters, same
  members) and the encoder's row order inside each cluster is the same in both (1,089 of 1,089). `reorder.py` puts a
  fit's clusters in another arm's order, and then its Xs.npy is byte-identical to that arm's [checked], so the encoded
  `vectors.bin` should be too (to be confirmed by one glove encode, stage V). The library tolerates hard-linked index
  files (mapped read-only; rebuilds write a new directory; `to_file` never writes through a link); fit.py does not
  (it truncates Xs.npy in place).
- **Free disk needed before starting**: prep alone 13 GB (startable now); fits 22 GB; 9.65M counts one arm at a time
  25 GB; **9.65M with three shared arms timed interleaved: 31 GB** (peak 29.0 + 2 margin). The 4.82M variant needs
  ≤ 17 GB for three shared arms.

## 1. Population, queries, truth (`prep10m.py`)

Rows: `bench/prep_scale.py`'s rule with fraction 1.0 (per part i, rows `perm_i[:round(f n_i)]` of
`default_rng(SEED + i)`, SEED = 20261117, in part order; at f = 1.0 that is every row in order), normalised in f32 and
stored f16, exactly as the size suite stored `laion-p10-10m`; f = 0.5 gives `laion-p10-5m` (4,823,354 rows, nested).
`prep10m.py` reuses `prep_scale.download` / `npy_header` and `datasets.LAION_URL`, and writes the harness's layout
(`/home/user/liminal-data/prep/laion10m/`), which `lw.py counts|time|exact` read unchanged (they need `meta.json`
"kinds", `q_<kind>.npy`, `truth_q_<kind>.npz` with `ids` and `scores`; only `lw.py build` is limited to
glove|yahoo|laion, hence `b10.py`).

| file | what | size |
|---|---|---|
| corpus.npy | 9,646,707 × 512 f16 (fit.py's input; never load it in f32: 40 GB) | 9.88 GB |
| q_text.npy | 1,000 captions of text_emb_0, rows sort(pick[:1000]), pick = default_rng(SEED).permutation (OOD; each caption's image is in the corpus) | 2 MB |
| q_image.npy | 1,000 images of part 10 (outside the population; in distribution), default_rng(SEED + 1) | 2 MB |
| qtrain_text.npy | 20,000 captions, sort(pick[1000:21000]): fit.py's `--query-sample` (as lw.py's LAION builds) and item 4's γ calibration (it uses [:1000]) | 41 MB |
| qtrain_image.npy | 2,000 images of part 10, disjoint from q_image | 4 MB |
| truth_q_text/image.npz, truth_qtrain_text.npz (first 2,000), truth_qtrain_image.npz | exact top 100: ids int32, scores f32 | 4 MB |
| query_ids.npz, meta.json | source rows of every query; kinds, train, provenance | – |

**Nested 4.82M** (`--nested 0.5:laion5m`, run with the 9.65M prep): the same pass keeps a second top 100 over the
rows of `laion-p10-5m` (prep_scale's rule at f = 0.5) and writes `prep/laion5m/` with the same queries, its own truth
(ids in its own numbering) and `rows.npy` (its 4,823,354 rows of laion10m's corpus.npy, ascending), but no corpus:
`prep10m.py --slice laion5m` checks the disk (4.94 GB) and `--slice laion5m --write` copies the rows out, no
download. Test (`--test --nested x`: 1% inside 2% of part 0): rows equal the 1% rule's, slice = big[rows], nested
truth exact [checked].

The query selections are the size suite's with larger counts, so the leaves study's 100 text and 100 image queries
are a subset of these 1,000 + 1,000.

**Truth on what the index stores.** fit.py renormalises every f16 row once more (`Rows`: f32 norm, divide, back to
f16), which changes ~1.3% of LAION rows by one f16 step [checked on 100k rows of part 0]; Xs.npy and the index's
vectors.bin hold the renormalised values. The prep computes the truth against exactly those values (`T` in
prep10m.py = fit.py's `Rows`, bit-identical including batch-size independence [checked]), so exact modes can match it
row for row. Ties at the 100th place (LAION has duplicate images) are kept and cut by id. Test run (`--test`: part 0,
2%, 50 + 50 queries, no download) matched a brute-force top 100 exactly, ids, order and scores, on all four query sets,
including 30 tied lists [checked].

**Cost** [est]: 9 downloads of 1.02 GB (part 0's image and text embeddings are read from the shared
`/home/user/liminal-data/dl/`, read-only; the others go to `dl/laion10m/` one at a time and are removed once read;
>100 MB/s here), and the truth for 6,000 queries: 5.9·10¹³ flop plus top-100 upkeep, ~30–60 min on 3 cores; ~3 GB of
memory (6,000 × 16,384 similarities a block). **Disk: 10.9 GB peak (corpus + one part), 9.93 GB at rest.**

## 2. Library indexes from the f16 rows at 9.65M

Route: `tools/fit.py` (as `lw.py build`: `--basis dual --per-cluster by-n --seed 1000+S --query-sample qtrain_text`)
then `liminal --v2 --index DIR --rebuild --no-approx`, through `b10.py` (fit, xs, encode). The CLI's `create` path
(Rust partition + fit + encode in one directory) was considered: it keeps the vectors in `DIR/partition` (another
9.9 GB copy), always partitions anew, and has no way to fit a second group count from an existing partition, so it
saves nothing here.

### 2.1 fit.py

- **Loads**: `np.load(corpus, mmap_mode="r")`; rows are read on demand (`Rows`, f32 per chunk); **no f32 copy of the
  corpus**. Anonymous memory [est]: k-means sample 200,000 × 512 f32 (0.41 GB) and its 50,000 × 3,107 products
  (0.62 GB), assignment chunks (0.1 + 0.62 GB), N-long index arrays (several × 77 MB), residual chunks 50,000 × 512
  f64 (0.2 GB): **~2–3 GB peak**.
- **Page cache**: writing Xs.npy and the two passes of the group bases read the corpus in the new row order (random
  1 KB rows), so they run at memory speed only while the 9.9 GB corpus stays cached (with Xs being written beside it).
  On a busy machine they turn into random disk reads.
- **Time on 3 cores** [est]: LAION 1M took 568 s here (fit.log of `laion_pcby-n_s0`: clustering to 212 s, Σ_Q to
  319 s, bases to 564 s). Clustering scales with N·K (×30 at 9.65M), the rest with N (×9.65): **~1.5–3 h per arm**.
  The leaves study's 9.65M fits took 522–585 s on 11 cores of another machine. Every group arm redoes the identical
  k-means and assignment (same seed: same partition [checked on the glove pair]); fit.py has no way to reuse them.
- **Disk**: Xs.npy 9.88 GB (cluster order, f16), perm.npy 77 MB, V.npy G × 1.05 MB (78 MB at G = 74), the rest
  < 3 MB.

### 2.2 The encode

- Reads Xs.npy through a mapping (`index::RealSource`) and writes every per-row array of the new index through
  mapped files (`store::Out`, `OutRows`) in `encoded.tmp-*`, swapped into `encoded/` at the end. Anonymous memory at
  LAION 1M: 103 MB at the end (rebuild.log); at 9.65M [est] **< 1–2 GB** (calibration sample, K × K support table
  77 MB, per-block buffers). No anchors needed: K = 3,107 < KK_MAX = 4,096.
- **`--no-approx`**: without it the CLI, after saving, finds 1,000 dial pseudo-queries by exact scans of the whole
  index (389 s at LAION 1M, ~1 h at 9.65M) that only the CLI's own experiments use; the saved index is the same.
- **Time on 3 cores** [est]: 272 s at 1M → **~45–60 min**.
- **Disk per index** [est from `laion_pcby-n_s0`'s per-row and per-cluster sizes, K = 3,107; the level layout at a
  2²⁴-row budget may move the codes by ±10%]:

| file(s) | 9.65M | scales with |
|---|---|---|
| encoded/vectors.bin (stored f16 vectors, index row order, page-padded) | 9.88 GB | N·n |
| encoded/code0–5.bin | 2.51 GB | N |
| encoded/scal0–5.bin | 0.19 GB | N |
| encoded/ahat, row_ent, ent_row | 0.10 GB | N |
| encoded/clusters.bin, hi.bin + lo.bin (K × K) | 0.16 GB | K, K² |
| encoded/order_*, anchors, wrule_*, offsets, escapes, index.json | 0.05 GB | K |
| **encoded total** | **12.9 GB** (3.0 without vectors.bin) | |
| fit files kept (perm, V, mq8, ...) | 0.16 GB | N, G |
| fit leftover Xs.npy (only during an encode) | 9.88 GB | N·n |

### 2.3 Xs.npy is regenerated, not kept

CONVENTIONS asks to keep Xs.npy in an index one may re-encode. At 10M that is 9.9 GB per arm, and it is not needed:
every fit of one corpus stores the same f16 value per entity, the index stores those values, and fit row r is entity
perm[r], so `Xs[r] = vectors[ent_row[perm[r]]]` from **any** index of the corpus, or `T(corpus[perm[r]])` from the
corpus. `b10.py xs` writes it; checked byte for byte [checked, read-only, output in scratch]:

- LAION 1M (`item4-laion-pcby-n-s0`, which kept its Xs.npy): from its own index, and from the f32 corpus: identical.
- glove: g64's Xs from the g16 index = from the g64 index = from the corpus.
- `b10.py vectors` rewrites a removed vectors.bin the same way: g16's vectors.bin rebuilt from the g64 index was
  byte-identical (302,981,120 B).

An Xs.npy regenerated beside a saved index makes that index's open fail (store.rs `check_file`: another mtime is an
error, a missing file only a warning); `b10.py xs` refuses it.

## 3. Two indexes of one partition: identical files and hard links

### 3.1 The glove pair as built [checked, `cmp` file by file, read-only]

`item2-glove_g16_s0` vs `item2-glove_g64_s0` (same fit seed 1000, `--groups 16` / `64`): identical are only
gtree.npy, tree_cent.npy, tree_edges.npy, encoded/nukey.bin (empty), the two empty lock files and results/plan.txt.
**Everything large differs from its first bytes**: encoded/vectors.bin (byte 1), code0–3, scal0–3, ahat, anchors,
row_ent/ent_row, order_*, hi/lo, wrule_*, and perm.npy (byte 129, the first data byte). V/lam/profile/r2 differ in
size (per group). So as built, nothing worth linking.

### 3.2 Why, and the fix

- The partition is the same: 1,089 clusters with identical members (labels map one to one) [checked].
- fit.py sorts rows by (group, cluster) and numbers clusters in that order, so the arms hold the same clusters in
  another order; inside a cluster both are in entity order, and the encoder's order inside each cluster is the same
  in both arms (1,089 of 1,089 clusters) [checked].
- `reorder.py TARGET REF OUT` renumbers TARGET's clusters in REF's order (cstart, perm, grp, mq8, msc; qi renumbered;
  per-group files unchanged). g64 re-ordered to g16's order: its Xs.npy is **byte-identical to g16's** [checked]. Its
  groups then lie in 859 runs instead of 64; the library requires no contiguity (index.rs checks cstart ascending and
  grp < G; no group-start table anywhere in `crates/liminal/src`).
- Then `b10.py encode G --share-with REF` removes REF's vectors.bin (all its hard-link names), encodes, compares
  BLAKE2 sums, and links the new copy into every removed name; on a mismatch it stops and says how to rewrite the
  removed copies exactly (`b10.py vectors`).

### 3.3 Does the library tolerate hard links?

Yes for index files: a saved index's files are opened read-only and mapped (`store::open`: `Arr::map`,
`disk::Rows::open`); a rebuild writes a fresh `encoded.tmp-PID-NANOS` and swaps directories (a linked file in the old
one just loses a name); `Rows::to_file` (`full_file`) writes a temp file and renames, and has a test that it never
writes through a hard link (store.rs test near line 1411); an open checks no inode of index files, and for the fit's
Xs.npy / perm.npy an inode or ctime change alone is a warning. **Not fit.py**: it opens Xs.npy with
`open_memmap(mode="w+")`, truncating in place, so never hard-link Xs.npy between fit directories (not needed here).
A shared vectors.bin is one inode, so its pages are cached once for all arms that map it, which is what makes
interleaved timing of group arms at 9.65M plausible (section 4).

### 3.4 Still to verify before relying on it (stage V, ~15 min heavy at glove 1M)

1. An encode of the re-ordered g64 fit gives a vectors.bin byte-identical to g16's (expected: the codes differ, the
   vectors should not).
2. The layout does not move time: native g64 vs re-ordered g64 (`g64o16`), counts and an interleaved timing; accept
   if recall and counts agree within noise and the time ratio is within ±2% at 0.9 / 0.95 / 0.99. The cluster
   numbering can change tie-breaks ("the lower cluster first among equal keys"), so counts may differ slightly.
If either fails, run 9.65M with native arms one index at a time (counts only) and time at 4.82M.

## 4. Timing at 9.65M in 15 GB of RAM

### 4.1 How the harness reads an index

`worker.py` opens every arm with `pyliminal.Index(path, core=None, rebuild=False)`: no `full_file`, so the reader
reads stored vectors **through the saved index's own mapping of encoded/vectors.bin** (normal advice, not priced by
the planner), and every per-row array (codes, scalars, row maps, support table, order state) is mapped too; only
clusters.bin (~80 MB), the anchors (13 MB) and the escapes are copied into memory. One worker process holds all arms
of one interpreter. `lw.py time` first reads every encoded file of every arm into the page cache (`page_in`): 26 GB for
two native 10M arms, which only evicts itself.

Approximate k-NN reads stored vectors for the survivors (`full_reads`): at LAION 1M 1.1k (image) and 3–13k (text) a
query at recall 0.9–0.97; the leaves study at 9.65M (2,000-row clusters, recall 0.95): 1.9k image, 12k text. Each
is a 1 KB row in a 4 KB page. A resident page costs ~0.1 µs, a page fault from disk ~0.1 ms, so a few hundred faults
double a 2 ms query: **a slot whose pages are not resident is I/O-bound.** The codes of the clusters a query opens are
also mapped, ~1–3 GB of an arm's 3.0 GB over 1,000 queries [est].

### 4.2 Budget

MemTotal 15.7 GiB; idle, ~14 GB is available as page cache; the worker's own memory is < 1 GB plus the 256 MB
calibration buffer; other agents' processes come off the top.

| arms at 9.65M | mapped files | resident together? |
|---|---|---|
| one | 12.9 GB | barely, on an idle machine |
| two native | 25.8 GB | no |
| two / three sharing vectors.bin | 15.9 / 18.9 GB | no, but each slot's rows are mostly the same pages across arms |

A text slot at recall ≥ 0.95 touches ~12M rows of 2.4M pages: possibly most of vectors.bin [est, unknown until
measured].

### 4.3 What to do

- **Counts** (`lw.py counts`): deterministic, I/O only slows them. Always feasible at 9.65M, one arm at a time.
- **Timing** with `time10m.py` (lw.py's protocol, its output and summary, but no whole-index page-in): each slot is
  run untimed right before it is timed on the same arm, so it is timed on its own pages whatever the other arm
  evicted; the worker's major faults are counted per warm-up and per timed slot, and residency (`resident.py`,
  mincore) is recorded after each pass; a pass with more than `--fault-max` (100) faults in any timed slot is
  discarded. It doubles the query time of a pass.
- **Gate: `run10m.sh selftest by-n`** (the 74 arm against itself, 3 passes, one index). Valid at 9.65M if the timed
  slots have ~0 major faults and the A/A' ratios are within 0.98–1.02. If text slots at 0.95/0.99 fault: time text
  with `--nq 500` or `300` (the working set scales with the queries; resolution drops to ~7–10%), or time image at
  9.65M and text at 4.82M.
- **Fallback, 4.82M** (`laion-p10-5m`, the leaves study's middle size): `DATA=laion5m`; truth made with the 9.65M
  prep, corpus by `prep10m.py --slice laion5m --write` (the corpus of laion10m must still be on disk); N 4,823,354, 2,196 rows a cluster, K 2,196, G by-n 37; corpus 4.94 GB, index ~6.4 GB (4.94 + 1.5).
  Arms with the same rows a group as 10M's 74 / 38 / 20: **37 / 19 / 10**. Two native arms 12.9 GB mapped, three
  sharing vectors 9.4 GB: resident together. Disk: 17.8 GB peak for two native arms, 14.4 GB peak / 9.4 GB at rest
  for three shared.

## 5. Run plan

### 5.1 Arms for item 2 (one seed: same partition, only `--groups` differs)

| G | clusters a group (K = 3,107) | rows a group | what |
|---|---|---|---|
| 74 (`by-n`) | 42 | 130k | today's rule = the handover's 50,000-row form at n = 512 |
| 38 | 82 | 254k | half |
| 20 | 155 | 482k | a quarter |
| 10 (optional) | 311 | 965k | a cap near the 1M count (8 groups, "about right" at 1M) |

Report as for every item (handover "How to measure"): time to recall 0.9 / 0.95 / 0.99 as a ratio to 74, text and
image, with counts (groups set up, clusters opened / direct, candidates, rows per level, stored vectors). Arms 38 and
20 are built re-ordered to 74's cluster order (`38o74`, `20o74`) and share its vectors; 74 itself keeps fit.py's
layout, so it stays today's index for items 4 and 5.

### 5.2 Stages (`run10m.sh STAGE`; P corpus 9.88, X Xs 9.88, I index 12.9, C codes 3.0 GB)

| # | stage | CPU [est] | disk peak → at rest (GB, this check's files) |
|---|---|---|---|
| V | glove validation of 3.4 (own glove fits via `b10.py fit --data glove`, `reorder.py`, `b10.py encode --share-with`, `lw.py counts`, `time10m.py`) | 15 min | < 2 |
| 1 | `prep` | 0.5–1 h | 10.9 → 9.9 |
| 2 | `fpcheck` (CLI fingerprint = system pyliminal's, else the indexes will not open; pin both to one commit, see 6) | 2 min | – |
| 3 | `fit 20`, `fit 38` (each: Xs checked on 100k rows against the corpus, then dropped) | 2 × 1.5–3 h | P + X = 19.8 → 10.2 |
| 4 | `fit by-n --keep-xs` (last, so its Xs serves the first encode) | 1.5–3 h | 19.8 → 20.1 |
| 5 | `drop-corpus` (re-prep reproduces it exactly) | – | → 10.2 |
| 6 | `reorder 20 74`, `reorder 38 74` | light | – |
| 7 | `encode by-n`, then `sum by-n` | 1 h | X + I = 22.8 → 13.1 |
| 8 | `counts by-n` (first open: cost constants on a quiet machine; the encode stage reads the codes in first) | 0.5–1 h | – |
| 9 | `selftest by-n` (the gate of 4.3) | 0.5–1 h | – |
| 10 | `xs 38o74 by-n`, `encode 38o74 by-n` (shares) | 1.2 h | 13.1 + X = 23.0; encode (74's vectors removed) C + X + I = 26.1 → 16.1 |
| 11 | `counts 38o74` | 0.5–1 h | – |
| 12 | `xs 20o74 by-n`, `encode 20o74 by-n` | 1.2 h | 26.0; 29.0 → 19.1 |
| 13 | `counts 20o74`; `time by-n 38o74 20o74` | 2–3 h | – |
| 14 | optional `10`: fit needs the corpus (re-prep), then as 10–12 | 3–5 h | 32.0 → 22.1 |
| end | `drop 38o74`, `drop 20o74` (keep 74 for items 4 and 5) | – | → 13.1 |

Totals [est]: ~12–20 h of exclusive machine time (BUILD.lock), of which fits are half; they hold the lock 1.5–3 h
each, so schedule them when no other item is waiting. Before stage 1 need 13 GB free; before 3, 22 GB (with the
corpus on disk); before 10, 26 GB; **before 12, 31 GB**. If stage V fails: no re-ordering; per arm `xs G by-n`,
`drop by-n` after its counts, `encode G` (22.8 GB peak each, one index at a time), counts only at 9.65M, timing at
4.82M.

### 5.3 Stage V commands (glove 1M, own indexes, ~1.5 GB)

```bash
B=theory/program/less-work/impl/laion10m/b10.py; R=theory/program/less-work/impl/laion10m/reorder.py; I=/home/user/liminal-data/idx
python3 -I $B fit --data glove --groups 16 --name l10v-glove_g16_s0 --keep-xs
python3 -I $B fit --data glove --groups 64 --name l10v-glove_g64_s0 --keep-xs
python3 -I $R $I/l10v-glove_g64_s0 $I/l10v-glove_g16_s0 $I/l10v-glove_g64o16_s0
python3 -I $B xs l10v-glove_g64o16_s0 --from /home/user/liminal-data/prep/glove/corpus.npy
python3 -I $B encode l10v-glove_g16_s0 && python3 -I $B encode l10v-glove_g64_s0
python3 -I $B encode l10v-glove_g64o16_s0 --share-with l10v-glove_g16_s0     # stops if the vectors differ
python3 theory/program/less-work/impl/bench/lw.py counts l10v-glove_g64_s0 l10v-glove_g64o16_s0
python3 -I theory/program/less-work/impl/laion10m/time10m.py time l10v-glove_g64_s0 l10v-glove_g64o16_s0 --out l10v_layout
```

### 5.4 Rules kept

- Every heavy step runs through `/home/user/liminal-data/heavy` (prep10m.py via run10m.sh; `b10.py` wraps fit.py, the
  CLI, its numpy passes and b2sum). **Never wrap `lw.py counts|time|exact` or `time10m.py` in `heavy`**: they take
  TIME.lock and BUILD.lock themselves, and a nested flock on BUILD.lock deadlocks.
- Only this check's own directories are written: `prep/laion10m`, `prep/laion5m`, `idx/laion10m_*`, `idx/laion5m_*`,
  `dl/laion10m`, `work/laion10m`. Other agents' indexes are only read (as in sections 2.3 and 3).

## 6. Later use by items 4 and 5

Their reader changes need their own build to open an index (the key includes the library fingerprint). Copy the 74
arm's fit files (everything but `encoded/`, `Xs.npy`, `build.json`, `vectors.b2`, logs) into `idx/<item>-laion10m_g74_s0`,
`b10.py xs <that> --from laion10m_g74_s0`, then `b10.py encode <that> --cli <their CLI> --share-with
laion10m_g74_s0`: +3.0 GB if the vectors come out identical (they will unless the change touches the stored order),
peak 25.8 GB. Pin the main build used here (copy `target/release/liminal` to `work/laion10m/liminal-<fingerprint>`
and keep a wheel of the same commit) so that a merge into the checkout does not make the 9.65M indexes stale; a stale
index is re-encoded with `drop`, `xs` from the corpus or a sibling index, `encode` (~1 h).

## 7. Files

- `prep10m.py`: the population, queries, training samples and truth in the harness's layout (`--test` for a light
  end-to-end check).
- `b10.py`: fit / xs / encode (with `--share-with`) / sum / vectors / fpcheck / status; writes lw.py's build.json.
- `reorder.py`: a fit's clusters in another fit's order (for one shared vectors.bin).
- `time10m.py`: interleaved timing with a warm-up of each slot and per-slot major-fault counts; lw.py's output.
- `resident.py`: page-cache residency of an index's files (mincore; light).
- `run10m.sh`: the stages above with their disk checks.

## 8. Risks and open points

- The time estimates of fit and encode are scaled from LAION 1M on this machine; measure the first fit and revise
  section 5.2. If the fit's random-order corpus reads go to disk, stop other work or accept a slower fit.
- Measured cost constants (`compute-constants.txt`) are timed per index at its first open and steer path choice;
  at 10M take them with the codes read in and nothing else running (run10m.sh `encode` reads the codes; `counts`
  holds both locks). Compare the arms' constants before reading time ratios.
- The truth is against the renormalised rows (as stored); the size suite's was against the prep's f16 rows, so recall
  at 9.65M is not directly comparable with the leaves study's to the third decimal.
- `--no-approx` is accepted with `--rebuild` (a BOOL_FLAG; no mode needs it) but has not been run here; the first
  encode's rebuild.log should say "0 pseudo-queries".
