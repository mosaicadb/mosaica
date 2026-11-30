# The suites: datasets x query types x filters x systems x parameters, as plain dicts.
#
# Query types: "approx" (approximate k-NN), "exact" (exact k-NN) and "threshold" (every item with q.x >= t, t set so
# that a given share of the corpus, or of the visible set, answers). Filtering is an axis across all three: each suite
# lists its filters ("none" and visible sets), and `filtered` gives the parameters run under a visible set.
# Unfiltered approximate k-NN runs on the public suites (VIBE, ANN-Benchmarks) unchanged, through `public`; this
# runner runs approximate k-NN under the visible sets only (VIBE and ANN-Benchmarks have no filters).
# Systems are named by systems/__init__.py's registry; per type, `systems` names the standard, the frontier and ours.
# `params` holds each system's build and query parameters; `only` limits a system (or a parameter set) to datasets.

FILTERS = {
    # random: a uniform random subset of the ids; region: rows whose nearest k-means centre (of `centres`, fitted on a
    # sample) lies in a random subset of the centres, whole centres added until the next would overshoot, then filled
    # to the share from that centre's rows (a correlated set: the visible items sit together in the space)
    "random-1": dict(kind="random", share=0.01),
    "random-10": dict(kind="random", share=0.10),
    "random-25": dict(kind="random", share=0.25),
    "random-50": dict(kind="random", share=0.50),
    "region-1": dict(kind="region", share=0.01, centres=300),
    "region-25": dict(kind="region", share=0.25, centres=300),
}
# the filter ladder: both kinds at shares from 90% down to 0.1% (the filter-ladder suite)
LADDER_SHARES = [90, 80, 70, 60, 50, 40, 30, 25, 20, 10, 5, 1, 0.5, 0.1]
for _p in LADDER_SHARES:
    FILTERS.setdefault(f"random-{_p:g}", dict(kind="random", share=_p / 100))
    FILTERS.setdefault(f"region-{_p:g}", dict(kind="region", share=_p / 100, centres=300))

SYSTEM_PARAMS = {
    # the index through python/, built as bench/adapters/annb/liminal/module.py builds it (fit.py --basis dual, with
    # --query-sample from the learn sample on out-of-distribution sets), with the library's default levels (16, 32 B;
    # dlv=[] for the fit's six)
    "liminal": dict(basis="dual", approx=[dict(psi=x) for x in (3.5, 4.5, 6.0)]),
    # faiss IndexFlatIP: search / range_search; under a visible set through IDSelectorBitmap and over a compacted copy
    "faiss-flat": dict(settings=["idselector", "compacted"]),
    # faiss IndexFlatIPPanorama, 8 levels, after an orthogonal PCA rotation (as the earlier threshold-db/ann.py)
    "faiss-panorama": dict(levels=8, settings=["idselector"]),
    # PDX-BOND (cwida/PDX at the last revision with BOND): exact pruned k-NN over the PDX layout, no index
    "pdx-bond": dict(settings=["selection"]),
    # faiss HNSW (M 16, efConstruction 200, as ../research/early-benchmarks/threshold-db) with IDSelectorBitmap
    "faiss-hnsw": dict(M=16, efConstruction=200, approx=[dict(ef=e) for e in (64, 256, 1024)]),
    # ACORN-gamma (stanford-futuredata/ACORN with install/acorn.patch), the README's M 32, gamma 12, M_beta 32
    "acorn": dict(M=32, gamma=12, M_beta=32, approx=[dict(ef=e) for e in (64, 256, 1024)]),
    # PostgreSQL + pgvector, sequential scans (no vector index), timed at the client
    "pgvector": dict(),
    # under a memory cap: faiss flat opened memory-mapped (the scan baseline), faiss IVF with on-disk lists, DiskANN
    # a mapped scan reads the whole file per query once it no longer fits the cache (seconds a query): 5 queries, once
    "faiss-flat-mmap": dict(storage="f32", cap_step=20, cap_reps=1),
    "faiss-ivf-disk": dict(storage="f16", approx=[dict(nprobe=p) for p in (16, 64, 256)]),
    "diskann": dict(R=64, L=100, pq_fraction=0.05, approx=[dict(L=l) for l in (20, 50, 100, 200)]),
    # disk indexes with filters, for the out-of-memory evaluation (bench/scale-eval/PLAN.md); each takes a tier's
    # total memory budget as budget_gb (less reserve_gb) and sizes what it holds to it.
    # NemoANN (install/nemoann.sh): the authors' build (R 96, L 128, 32-byte PQ, R_max 32, mem_L 10, W 32); a filtered
    # search needs a search list near k / selectivity, hence the long grid
    "nemoann": dict(R=96, L=128, pq_bytes=32, R_max=32, mem_L=10,
                    approx=[dict(L=l) for l in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000)]),
    # Qdrant (install/qdrant.sh): vectors (f16) and graph on disk, int8 quantised vectors in memory, rescored
    "qdrant": dict(m=16, ef_construct=100, quantization="auto",
                   approx=[dict(ef=e, oversampling=2.0) for e in (16, 32, 64, 128, 256, 512, 1024)]),
}

# The memory-cap axis (capmem.py): caps are fractions of the dataset's size, N x d x 4 bytes (its f32 vectors as
# distributed), plus "uncapped" (the same capped code path with no limit). Every system on a dataset gets the same cap.
# Systems that keep their data on files (disk = True) build once and open their index under each cap; an in-memory
# system is built inside each capped process and the cap set after, so a cap below what it holds is refused (or ends
# in an OOM kill) and reported as not fitting.
CAP_SYSTEMS = dict(
    exact=dict(ours=["liminal"], standard=["faiss-flat-mmap"], database=["pgvector"]),
    threshold=dict(ours=["liminal"], standard=["faiss-flat-mmap"], database=["pgvector"]),
    approx=dict(ours=["liminal"], standard=["faiss-ivf-disk"], frontier=["diskann"], **{"in memory": ["faiss-hnsw"]}),
)
IN_MEMORY = ["faiss-flat", "faiss-panorama", "pdx-bond", "faiss-hnsw", "acorn"]

# The quick grids for the public suites: each algorithm's run_groups, in that suite's own config.yml format, replace
# the checkout's while the driver runs (public.py), and the checkout's file is restored after.
VIBE_QUICK = {
    "algos": ["liminal-approx", "hnswlib", "ivfpqfs(faiss)", "glass"],
    "overlay": {
        "liminal-approx": {"approx": {"args": {"basis": ["dual"]},
                                     "query_args": {"psi": [3.5, 4.5, 6]}}},
        "hnswlib": {"base": {"args": {"M": [16, 36], "efConstruction": [500]},
                             "query_args": {"ef": [10, 30, 100, 300, 1000]}}},
        "ivfpqfs(faiss)": {"base-1024": {"args": {"n_list": [1024], "dim_reduction": [0]},
                                         "query_args": {"n_probe": [4, 16, 64], "k_factor": [4, 16]}}},
        "glass": {"glass": {"args": {"L": [400], "R": [32], "quant": ["SQ8U"], "search_quant": ["SQ8U"],
                                     "refine_quant": ["FP16"]},
                            "query_args": {"ef": [20, 50, 100, 300, 1000]}}},
    },
}
ANNB_QUICK = {
    "algos": ["liminal-approx", "hnswlib", "faiss-ivfpqfs", "glass"],
    "overlay": {
        "liminal-approx": {"approx": {"args": [{"basis": "dual"}],
                                     "query_args": [[3.5, 4.5, 6]]}},
        "hnswlib": {"M-16": {"arg_groups": [{"M": 16, "efConstruction": 500}], "args": {},
                             "query_args": [[10, 40, 120, 400, 800]]}},
        "faiss-ivfpqfs": {"base": {"args": [[2048]], "query_args": [[5, 10, 50], [10, 100]]}},
        "glass": {"HNSW": {"args": {"L": 200, "R": [32], "level": [2]},
                           "query_args": [[10, 30, 80, 200, 600]]}},
    },
}

QUICK = dict(
    name="quick",
    datasets=["glove-100-angular", "yahoo-minilm-384-normalized", "laion-clip-512-normalized",
              "inaturalist-resnet-2048-cosine", "bioclip2-768"],
    nq=100,
    reps=5,
    types=dict(exact=dict(k=[10, 100]), threshold=dict(shares=[1e-4, 1e-2, 1e-1]), approx=dict(k=[10])),
    filters=["none", "random-1", "random-25"],
    # under a visible set: exact k-NN k = 10, threshold at 1% of the visible set, approximate k-NN k = 10
    filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
    # approximate k-NN unfiltered too, so each dataset's recall/QPS figure has its unfiltered panel (the public
    # suites remain the standard comparison over more systems and settings)
    approx_unfiltered=True,
    systems=dict(
        exact=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["pdx-bond", "faiss-panorama"]),
        threshold=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["faiss-panorama"]),
        approx=dict(ours=["liminal"], standard=["faiss-hnsw"], frontier=["acorn"]),
    ),
    params=SYSTEM_PARAMS,
    only={},
    overrides={},
    caps=dict(datasets=["yahoo-minilm-384-normalized", "laion-clip-512-normalized"], fractions=[0.5, 0.25, 0.1],
              systems={t: {r: [x for x in v if x != "pgvector"] for r, v in d.items()} for t, d in CAP_SYSTEMS.items()},
              types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-4, 1e-2, 1e-1]), approx=dict(k=[10])),
              filters=["none", "random-1"],
              filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
              step=5, reps=5, in_memory=IN_MEMORY),
    public=dict(vibe=VIBE_QUICK, annb=ANNB_QUICK,
                datasets={"vibe": ["yahoo-minilm-384-normalized", "laion-clip-512-normalized",
                                   "inaturalist-resnet-2048-cosine"],
                          "annb": ["glove-100-angular"]}),
)

FULL_VIBE = ["yahoo-minilm-384-normalized", "glove-200-cosine", "imagenet-clip-512-normalized",
             "arxiv-nomic-768-normalized", "landmark-dino-768-cosine", "inaturalist-resnet-2048-cosine",
             "laion-clip-512-normalized", "imagenet-align-640-normalized", "yandex-200-cosine"]

FULL = dict(
    name="full",
    datasets=FULL_VIBE + ["glove-100-angular", "nytimes-256-angular"],
    nq=100,
    reps=5,
    types=dict(exact=dict(k=[1, 10, 100, 1000]), threshold=dict(shares=[1e-4, 1e-3, 1e-2, 1e-1]),
               approx=dict(k=[10, 100])),
    filters=["none", "random-1", "random-10", "random-25", "random-50", "region-1", "region-25"],
    filtered=dict(exact=dict(k=[10, 100]), threshold=dict(shares=[1e-3, 1e-2]), approx=dict(k=[10])),
    systems=dict(
        exact=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["pdx-bond", "faiss-panorama"],
                   database=["pgvector"]),
        threshold=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["faiss-panorama"],
                       database=["pgvector"]),
        approx=dict(ours=["liminal"], standard=["faiss-hnsw"], frontier=["acorn"]),
    ),
    params=dict(SYSTEM_PARAMS,
                liminal=dict(SYSTEM_PARAMS["liminal"],
                            approx=[dict(psi=x) for x in (3.0, 4.0, 4.5, 5.0, 6.0, 7.0)]),
                **{"faiss-hnsw": dict(SYSTEM_PARAMS["faiss-hnsw"], approx=[dict(ef=e) for e in (32, 128, 512, 2048)]),
                   "acorn": dict(SYSTEM_PARAMS["acorn"], approx=[dict(ef=e) for e in (32, 128, 512, 2048)])}),
    # the database runs on two datasets only
    only={"pgvector": ["yahoo-minilm-384-normalized", "laion-clip-512-normalized"]},
    # the large answer shares on two datasets
    overrides={d: dict(threshold=dict(shares=[1e-4, 1e-3, 1e-2, 1e-1, 0.3, 0.5, 0.75]))
               for d in ("yahoo-minilm-384-normalized", "laion-clip-512-normalized")},
    caps=dict(datasets=FULL_VIBE + ["glove-100-angular", "nytimes-256-angular"], fractions=[0.5, 0.25, 0.1],
              systems=CAP_SYSTEMS,
              types=dict(exact=dict(k=[10, 100]), threshold=dict(shares=[1e-4, 1e-3, 1e-2, 1e-1]), approx=dict(k=[10])),
              filters=["none", "random-1", "random-25", "region-1"],
              filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
              step=5, reps=5, in_memory=IN_MEMORY),
    # the public suites' own grids, unchanged (no overlay)
    public=dict(vibe=dict(algos=None, overlay={}), annb=dict(algos=None, overlay={}),
                datasets={"vibe": FULL_VIBE, "annb": ["glove-100-angular", "nytimes-256-angular"]}),
)

# The LAION scale suite: speed only. CLIP ViT-B/32 image embeddings of LAION-400M (512 dimensions; part 0 is VIBE's
# laion-clip-512 corpus) at 10M, 40M and 100M, nested and stratified by part (datasets.py, prep_scale.py), with text
# embeddings as out-of-distribution queries. No answer dumps and no check stage: thresholds are estimated from a sample
# of the corpus (the answer sizes returned are recorded), and the exact top 100 is computed in a streaming pass for
# `truth_nq` of the queries, for the recall of approximate k-NN and an agreement count for exact k-NN. Only f16 vectors
# are stored, so faiss runs on f16 (QT_fp16) at scale. The scans see few queries and one repetition.
SCALE_SYSTEMS = dict(
    exact=dict(ours=["liminal"], standard=["faiss-flat-mmap"]),
    threshold=dict(ours=["liminal"], standard=["faiss-flat-mmap"]),
    approx=dict(ours=["liminal"], standard=["faiss-ivf-disk"], frontier=["diskann"], **{"in memory": ["faiss-hnsw"]}),
)


def scale_suite(name, datasets):
    return dict(
        name=name, scale=True, datasets=datasets, nq=100, truth_nq=30, reps=3,
        types=dict(exact=dict(k=[10, 100]), threshold=dict(shares=[1e-5, 1e-4, 1e-3]), approx=dict(k=[10])),
        filters=["none", "random-1"],
        filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-3]), approx=dict(k=[10])),
        # approximate k-NN runs unfiltered here too: the public suites do not run these sizes
        approx_unfiltered=True,
        systems=SCALE_SYSTEMS,
        params=dict(SYSTEM_PARAMS,
                    liminal=dict(SYSTEM_PARAMS["liminal"], disk_mode=True),
                    **{"faiss-flat-mmap": dict(storage="f16", step=10, reps=1, cap_step=20, cap_reps=1),
                       "faiss-ivf-disk": dict(storage="f16", approx=[dict(nprobe=p) for p in (16, 64, 256)]),
                       "faiss-hnsw": dict(SYSTEM_PARAMS["faiss-hnsw"], storage="f16")}),
        only={}, overrides={}, public=dict(datasets={"vibe": [], "annb": []}),
        # the optional cap axis (synthetic; README), on the smallest test size only
        caps=dict(datasets=[d for d in datasets if d == "laion-s200k"], fractions=[0.5, 0.25, 0.1],
                  systems={t: {r: [x for x in v if x != "pgvector"] for r, v in d.items()} for t, d in CAP_SYSTEMS.items()},
                  types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-4]), approx=dict(k=[10])),
                  filters=["none", "random-1"],
                  filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-3]), approx=dict(k=[10])),
                  step=5, reps=3, in_memory=IN_MEMORY),
    )


SCALE = scale_suite("scale", ["laion-10m", "laion-40m", "laion-100m"])
# the same code on a small nested sample (2 parts: 200k in 500k in 1M), to test the scale path end to end
SCALE_TEST = scale_suite("scale-test", ["laion-s200k", "laion-s500k", "laion-s1m"])

# The approximate mode (../research/visit-order/PLAN.md): the quick suite's public datasets, approximate k-NN only,
# unfiltered and under random and correlated (region) visible sets; liminal alone, since the comparison is between its
# arms: the library's approximate k-NN (`adaptive`, over psi) and the legacy `spread` order over nprobe.
ORDER = dict(QUICK, name="order", datasets=["glove-100-angular", "yahoo-minilm-384-normalized", "laion-clip-512-normalized"],
             filters=["none", "random-1", "random-25", "region-1", "region-25"],
             types=dict(QUICK["types"], approx=dict(k=[10])), approx_unfiltered=True,
             systems=dict(QUICK["systems"], approx=dict(ours=["liminal"])),
             params=dict(SYSTEM_PARAMS, liminal=dict(SYSTEM_PARAMS["liminal"], orders=["spread", "adaptive"],
                                                    approx=[dict(nprobe=p) for p in (4, 8, 16, 32, 64, 128, 256, 512)],
                                                    adaptive=[dict(psi=x) for x in (3, 3.5, 4, 4.25, 4.5, 4.75, 5, 5.5, 6, 7)])),
             public=dict(QUICK["public"], datasets={"vibe": [], "annb": []}))

# The same cells with the library's default order only, for comparing revisions of the library (which may not have
# the orders as settings).
ORDER_DEFAULT = dict(ORDER, name="order-default",
                     params=dict(ORDER["params"], liminal={k: v for k, v in ORDER["params"]["liminal"].items() if k != "orders"}))

# The comparison: every query type under every filter, with approximate k-NN unfiltered on this runner too (the public
# suites' quick algorithms as adapters here, so every system is timed the same way), and each approximate grid reaching
# from about recall 0.8 to as high as the system goes. liminal's index is built from the fits made beforehand under
# DATA/fit/<dataset> (not refitted).
COMPARE_EF = [10, 16, 24, 32, 48, 64, 96, 128, 256, 512, 1024, 2048, 4096, 8192, 16384]
COMPARE = dict(
    QUICK, name="compare",
    datasets=["inaturalist-resnet-2048-cosine", "laion-clip-512-normalized", "yahoo-minilm-384-normalized",
              "glove-100-angular", "arxiv-nomic-768-normalized", "bioclip2-768", "landmark-dino-768-cosine",
              "sift-128-euclidean"],
    filters=["none", "random-1", "random-25", "region-1", "region-25"],
    types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-4, 1e-2, 1e-1]), approx=dict(k=[10])),
    approx_unfiltered=True,
    systems=dict(
        exact=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["pdx-bond", "faiss-panorama"]),
        threshold=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["faiss-panorama"]),
        approx=dict(ours=["liminal"], standard=["faiss-hnsw"], frontier=["acorn", "faiss-ivf-panorama"],
                    unfiltered=["hnswlib", "faiss-ivfpqfs", "glass", "pynndescent"]),
    ),
    params=dict(
        SYSTEM_PARAMS,
        liminal=dict(SYSTEM_PARAMS["liminal"], fit_from="fit",
                    approx=[dict(psi=x) for x in (1.5, 1.75, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8, 9)]),
        **{"faiss-hnsw": dict(SYSTEM_PARAMS["faiss-hnsw"], approx=[dict(ef=e) for e in COMPARE_EF]),
           "acorn": dict(SYSTEM_PARAMS["acorn"], approx=[dict(ef=e) for e in COMPARE_EF]),
           "faiss-ivf-panorama": dict(levels=8, approx=[dict(nprobe=p) for p in
                                                        (1, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 512, 1024,
                                                         2048, 4096)]),
           # the public suites' quick grids (VIBE_QUICK, ANNB_QUICK), widened at both ends
           "hnswlib": dict(builds=[dict(M=m, efConstruction=500, query=[dict(ef=e) for e in
                                                                        (10, 20, 30, 50, 100, 200, 300, 1000)])
                                   for m in (16, 36)]),
           "faiss-ivfpqfs": dict(nlist=1024, approx=[dict(nprobe=p, k_factor=kf) for kf in (4, 16, 64, 256)
                                                     for p in (1, 2, 4, 8, 16, 32, 64, 128)]),
           "glass": dict(builds=[dict(R=32, L=400, quant="SQ8U", search_quant="SQ8U", refine_quant="FP16",
                                      query=[dict(ef=e) for e in
                                                                   (10, 20, 30, 50, 80, 120, 200, 400, 600, 1000)])]),
           # ANN-Benchmarks' angular groups NN-40 and NN-80-accurate
           "pynndescent": dict(builds=[
               dict(n_neighbors=40, leaf_size=25, pruning_degree_multiplier=1.5, diversify_prob=1.0,
                    query=[dict(epsilon=e) for e in (0.0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.12, 0.14, 0.16)]),
               dict(n_neighbors=80, leaf_size=30, pruning_degree_multiplier=2.0, diversify_prob=0.25,
                    query=[dict(epsilon=e) for e in (0.08, 0.12, 0.16, 0.2, 0.24, 0.28, 0.32, 0.36)])])}),
    public=dict(QUICK["public"], datasets={"vibe": [], "annb": []}),
)

# How query time grows with the corpus: one LAION population (the first 10 parts) at 0.5M, 1M, 2M, 5M and 10M rows,
# nested and stratified by part, unfiltered, speed only. Queries: 100 text embeddings (out of distribution, as VIBE's
# laion) then 100 held-out image embeddings of part 10 (in distribution); the learn sample of liminal's dual fit is half
# text, half images of part 10 (rows not used as queries). liminal in memory (fitted here with fit.py, not from DATA/fit),
# exact k-NN, threshold and approximate k-NN; faiss HNSW over f16, faiss IVF-PQ fast scan with an f16 refine and nlist
# by N, and pynndescent's two graphs, approximate k-NN only. Grids as the compare suite's (IVF-PQ's nprobe to 4,096).
# Each system's process runs under a memory cap (`mem_max`, with `swap_max` of swap; run.py), a system with several
# builds runs each in a process of its own (`split_builds`), and a process past `timeout_h` hours is stopped.
SIZE_IVFPQ_GRID = [dict(nprobe=p, k_factor=kf) for kf in (4, 16, 64, 256)
                   for p in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)]


def size_suite(name, datasets, image_part, learn):
    cp = COMPARE["params"]
    return dict(
        name=name, scale=True, datasets=datasets, nq=200, reps=5,
        queries=dict(text=100, image=100, image_part=image_part), learn=learn,
        types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-4, 1e-2]), approx=dict(k=[10])),
        filters=["none"],
        filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
        approx_unfiltered=True,
        systems=dict(exact=dict(ours=["liminal"]), threshold=dict(ours=["liminal"]),
                     approx=dict(ours=["liminal"], standard=["faiss-hnsw"],
                                 unfiltered=["faiss-ivfpqfs", "pynndescent"])),
        params=dict(SYSTEM_PARAMS,
                    liminal=dict({k: v for k, v in cp["liminal"].items() if k != "fit_from"}, reopen=True),
                    **{"faiss-hnsw": dict(cp["faiss-hnsw"], storage="f16"),
                       "faiss-ivfpqfs": dict(nlist="by-n", refine="f16", approx=SIZE_IVFPQ_GRID),
                       "pynndescent": cp["pynndescent"]}),
        only={}, overrides={}, public=dict(datasets={"vibe": [], "annb": []}), caps=dict(datasets=[]),
        mem_max="40G", swap_max="2G", split_builds=True, timeout_h=6,
    )


SCALE_SIZE = size_suite("scale-size", ["laion-p10-500k", "laion-p10-1m", "laion-p10-2m", "laion-p10-5m",
                                       "laion-p10-10m"], 10, dict(text=50_000, image=50_000))
# LIMINAL alone, fitted with 2,000 per cluster at every size (groups by N as in the default): does query time grow
# with N because the default's clusters grow? At 9.65M this fit has 4,823 clusters and builds with the 1,024 default
# anchors, where the default fit has one anchor per cluster, so the comparison there also differs in anchors; in the
# cluster-size study anchors made no difference beyond about 3%.
SCALE_SIZE_PC2000 = dict(SCALE_SIZE, name="scale-size-pc2000",
                         systems=dict(exact=dict(ours=["liminal"]), threshold=dict(ours=["liminal"]),
                                      approx=dict(ours=["liminal"])),
                         params=dict(SCALE_SIZE["params"], liminal=dict(SCALE_SIZE["params"]["liminal"], per_cluster=2000)))
# Threshold queries with a fixed answer size at every corpus size (1,000 to 500,000 rows; a size the corpus does not
# exceed is not applicable), LIMINAL alone with its default fit: with a fixed share the threshold is the same quantile
# at every N, with a fixed count it rises with N.
SCALE_SIZE_COUNT = dict(SCALE_SIZE, name="scale-size-count",
                        types=dict(SCALE_SIZE["types"], threshold=dict(shares=[],
                                                                       counts=[1000, 25000, 50000, 100000, 500000])),
                        systems=dict(exact={}, threshold=dict(ours=["liminal"]), approx={}))
# the same code on part 0 (20k in 50k), image queries from part 1, to test the path end to end
SCALE_SIZE_TEST = size_suite("scale-size-test", ["laion-p1-20k", "laion-p1-50k"], 1, dict(text=5_000, image=5_000))

# How query time changes with the share of rows visible: BioCLIP-2 alone, every query type under random and region
# visible sets from 90% down to 0.1% (25% too, which the compare suite has), with the compare suite's systems and grids
# (approximate k-NN's unfiltered-only systems left out) and liminal at the library's defaults: fitted here from the
# corpus alone (no query sample, not the compare suite's fits). 3 repetitions, as a comparison run.
FILTER_LADDER = dict(
    COMPARE, name="filter-ladder", datasets=["bioclip2-768"], reps=3,
    filters=["none"] + [f"{k}-{p:g}" for k in ("random", "region") for p in LADDER_SHARES],
    types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
    systems=dict(COMPARE["systems"], approx={r: v for r, v in COMPARE["systems"]["approx"].items() if r != "unfiltered"}),
    params=dict(COMPARE["params"], liminal=dict({k: v for k, v in COMPARE["params"]["liminal"].items() if k != "fit_from"},
                                                query_sample=False)),
)

# The same ladder on LAION at 9.65M rows (laion-9.65m: scale-size's corpus, 50 image and 50 text queries), f16 vectors
# only. The region sets keep 300 centres (each about 0.33% of the rows, as at 1M) with k-means fitted on a sample of
# 1,000,000 rows (10% of the corpus, as BioCLIP's 100,000 of 1M). Systems as the BioCLIP ladder's, less PDX-BOND and
# faiss flat through an id selector: faiss flat runs over a compacted copy of the visible rows (built when the visible
# set is set, recorded with the setup; the whole index only for the unfiltered cells). liminal serves from its saved
# index reopened (`reopen`), as scale-size does at this size. Each system's process runs under a 42 GiB memory cap.
FILTER_LADDER_10M = dict(
    FILTER_LADDER, name="filter-ladder-10m", datasets=["laion-9.65m"],
    filter_spec=dict(region=dict(sample=1_000_000)),
    systems=dict(
        exact=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["faiss-panorama"]),
        threshold=dict(ours=["liminal"], standard=["faiss-flat"], frontier=["faiss-panorama"]),
        approx=dict(ours=["liminal"], standard=["faiss-hnsw"], frontier=["acorn", "faiss-ivf-panorama"]),
    ),
    params=dict(FILTER_LADDER["params"], liminal=dict(FILTER_LADDER["params"]["liminal"], reopen=True),
                **{"faiss-flat": dict(SYSTEM_PARAMS["faiss-flat"], settings=["compacted"])}),
    mem_max="42G", swap_max="2G", timeout_h=10,
)

# What the support table is worth (research/anchors-from-centres, phase 3): LIMINAL alone on scale-size's 9.65M rows
# (100 text, 100 image queries, unfiltered), three arms on one fit made beforehand (`fit_from`: DATA/fit-anchors/
# <dataset>, made by research/anchors-from-centres/phase3.sh, one per seed), so the arms differ only in the table:
# "liminal" with the fit's own anchors (its 3,106 centres, a K x K table), "liminal-anchors" with about 1,024 snapped
# centre anchors (the library's default past 1,024 clusters), and "liminal-notable" with no table at all.
ANCHORS_10M = dict(
    SCALE_SIZE, name="anchors-10m", datasets=["laion-p10-10m"],
    systems=dict(exact=dict(ours=["liminal", "liminal-anchors", "liminal-notable"]),
                 threshold=dict(ours=["liminal", "liminal-anchors", "liminal-notable"]),
                 approx=dict(ours=["liminal", "liminal-anchors", "liminal-notable"])),
    params=dict(SCALE_SIZE["params"],
                liminal=dict(SCALE_SIZE["params"]["liminal"], fit_from="fit-anchors"),
                **{"liminal-anchors": dict(SCALE_SIZE["params"]["liminal"], fit_from="fit-anchors", anchors=1024),
                   "liminal-notable": dict(SCALE_SIZE["params"]["liminal"], fit_from="fit-anchors", no_table=True)}),
)

# Smoke checks of the disk systems on small prepared sets (not benchmarks): approximate k-NN at k 10, unfiltered and
# under random 1% and 25% visible sets, uncapped (the run stage) and on the cap axis at two caps (all and a quarter
# of N x d x 4 bytes: one each system should fit under, one some should not), each with its default in-memory part
# (DiskANN's PQ by pq_fraction, NemoANN's 32 bytes, Qdrant's int8).
DISK_TEST_DATASETS = ["glove-100-angular", "yahoo-minilm-384-normalized"]
DISK_TEST_APPROX = dict(standard=["faiss-ivf-disk"], frontier=["diskann", "nemoann"], database=["qdrant"])
DISK_TEST = dict(
    name="disk-test", datasets=DISK_TEST_DATASETS, nq=100, reps=3,
    types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
    filters=["none", "random-1", "random-25"],
    filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
    approx_unfiltered=True,
    systems=dict(exact={}, threshold={}, approx=DISK_TEST_APPROX),
    params=SYSTEM_PARAMS, only={}, overrides={}, public=dict(datasets={"vibe": [], "annb": []}),
    caps=dict(datasets=DISK_TEST_DATASETS, fractions=[1.0, 0.25], systems=dict(exact={}, threshold={}, approx=DISK_TEST_APPROX),
              types=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
              filters=["none", "random-1", "random-25"],
              filtered=dict(exact=dict(k=[10]), threshold=dict(shares=[1e-2]), approx=dict(k=[10])),
              step=10, reps=3, in_memory=[]),
)

# The scale evaluation (scale-eval/PLAN.md): LIMINAL against its competitors at 20M and 50M on LAION (512 dimensions,
# text and image queries), Deep1B (96, queries like the data) and MS MARCO v2.1 (1,024, Cohere passages and queries),
# and on Deep1B further at 100M and 200M. Every query type unfiltered and under random 25%, random 1%, region 25% and
# region 1% (prepared everywhere, since its truth costs little beyond one more label pass; run where cheap). The truth
# is for exact k-NN at k = 10 and 100, approximate k-NN at k = 10 (recall), and threshold queries answering 0.01% and
# 1% of the visible set, from prep_scale.py's streaming passes. 200 queries per dataset: LAION 100 text embeddings of
# part 0 and 100 image embeddings of part `image_part` (outside the population), with a learn sample of 50,000 of each
# for the fit's optional query sample; Deep1B and MS MARCO 200 of their query files, no learn sample. The region sets'
# k-means is fitted on 1,000,000 stored rows. Prep one dataset at a time (`--datasets`, the nested sizes together: one
# stream writes them all), so that only that dataset's corpora are on disk. The disk systems are faiss IVF on disk, DiskANN,
# NemoANN (on DiskANN's graph: index_from, PLAN.md) and Qdrant, as PLAN.md's "Systems" places them; a system whose
# index does not fit on the disk reports so at its build.
SCALE_EVAL_SYSTEMS = dict(
    exact=dict(ours=["liminal"], standard=["faiss-flat-mmap"]),
    threshold=dict(ours=["liminal"], standard=["faiss-flat-mmap"]),
    approx=dict(ours=["liminal"], standard=["faiss-ivf-disk"], frontier=["diskann", "nemoann"], database=["qdrant"],
                **{"in memory": ["faiss-hnsw", "acorn"]}),
)


def scale_eval_suite(name, datasets, image_part, nq=200):
    return dict(
        name=name, scale=True, datasets=datasets, nq=nq, reps=5,
        queries=dict(text=nq // 2, image=nq - nq // 2, image_part=image_part), learn=dict(text=50_000, image=50_000),
        types=dict(exact=dict(k=[10, 100]), threshold=dict(shares=[1e-4, 1e-2]), approx=dict(k=[10])),
        filters=["none", "random-25", "random-1", "region-25", "region-1"],
        filtered=dict(exact=dict(k=[10, 100]), threshold=dict(shares=[1e-4, 1e-2]), approx=dict(k=[10])),
        filter_spec=dict(region=dict(sample=1_000_000)),
        approx_unfiltered=True,
        systems=SCALE_EVAL_SYSTEMS,
        params=dict(SYSTEM_PARAMS, **{"faiss-flat-mmap": dict(storage="f16", step=10, reps=1, cap_step=20, cap_reps=1),
                                      "faiss-ivf-disk": dict(storage="f16", approx=[dict(nprobe=p) for p in (16, 64, 256)]),
                                      "faiss-hnsw": dict(SYSTEM_PARAMS["faiss-hnsw"], storage="f16"),
                                      # one graph for DiskANN and NemoANN, built at NemoANN's published settings
                                      # (R 96, L 128; Joe, 2026-11-29): half the disk and one build; run DiskANN first
                                      "diskann": dict(SYSTEM_PARAMS["diskann"], R=96, L=128),
                                      "nemoann": dict(SYSTEM_PARAMS["nemoann"], index_from="diskann")}),
        only={}, overrides={}, public=dict(datasets={"vibe": [], "annb": []}), caps=dict(datasets=[]),
    )


SCALE_EVAL = scale_eval_suite("scale-eval", ["laion-20m", "laion-50m", "deep-20m", "deep-50m", "deep-100m", "deep-200m",
                                             "msmarco-20m", "msmarco-50m"], image_part=100)
# phase A: small slices of the same sources (Deep1B's and MS MARCO's are nested inside the large sizes; LAION's are
# the size suite's first 10 parts, image queries from part 10, as scale-size has them), and Deep1B at 10M, where
# big-ann-benchmarks publishes ground truth
SCALE_EVAL_A = scale_eval_suite("scale-eval-a", ["laion-p10-1m", "laion-p10-5m", "deep-1m", "deep-5m", "deep-10m",
                                                 "msmarco-1m", "msmarco-5m"], image_part=10)
# Deep1B at 1B, LIMINAL alone with faiss IVF-PQ beside it (PLAN.md); 1,000 queries, every visible set
SCALE_EVAL_1B = dict(scale_eval_suite("scale-eval-1b", ["deep-1b"], image_part=100, nq=1000),
                     systems=dict(exact=dict(ours=["liminal"]), threshold=dict(ours=["liminal"]),
                                  approx=dict(ours=["liminal"], standard=["faiss-ivfpqfs"])))

SUITES = {"quick": QUICK, "full": FULL, "scale": SCALE, "scale-test": SCALE_TEST, "order": ORDER,
          "order-default": ORDER_DEFAULT, "compare": COMPARE,
          "scale-size": SCALE_SIZE, "scale-size-pc2000": SCALE_SIZE_PC2000,
          "scale-size-count": SCALE_SIZE_COUNT, "scale-size-test": SCALE_SIZE_TEST, "filter-ladder": FILTER_LADDER,
          "filter-ladder-10m": FILTER_LADDER_10M, "disk-test": DISK_TEST, "scale-eval": SCALE_EVAL,
          "scale-eval-a": SCALE_EVAL_A, "scale-eval-1b": SCALE_EVAL_1B,
          "anchors-10m": ANCHORS_10M}


def types_for(suite, dataset):
    """The query types' parameters on one dataset, with the suite's overrides."""
    t = {k: dict(v) for k, v in suite["types"].items()}
    for k, v in suite["overrides"].get(dataset, {}).items():
        t[k].update(v)
    return t


def cells(suite, dataset, qtype, cap=False):
    """(filter, parameter list) for one type on one dataset: unfiltered with the type's parameters (for approx only
    where the suite sets `approx_unfiltered`), and each visible set with the `filtered` parameters.
    With cap, the cap axis's own types, filters and parameters."""
    if cap:
        c = suite["caps"]
        return [(f, c["types"][qtype] if f == "none" else c["filtered"][qtype]) for f in c["filters"]]
    t = types_for(suite, dataset)[qtype]
    out = []
    for f in suite["filters"]:
        if f == "none":
            if qtype != "approx" or suite.get("approx_unfiltered"):
                out.append(("none", t))
        else:
            out.append((f, suite["filtered"][qtype]))
    return out


def systems_for(suite, dataset, qtype, cap=False):
    """[(role, system)] for one type on one dataset (with cap: the cap axis's systems)."""
    out = []
    if cap and dataset not in suite.get("caps", {}).get("datasets", []):
        return out
    for role, names in (suite["caps"]["systems"] if cap else suite["systems"])[qtype].items():
        for s in names:
            if s in suite["only"] and dataset not in suite["only"][s]:
                continue
            out.append((role, s))
    return out


def truth_needs(suite, dataset):
    """What prep must compute: the unfiltered k-NN depth and answer shares, and per filter its own."""
    t = types_for(suite, dataset)
    ks = set(t["exact"]["k"]) | set(t["approx"]["k"])
    shares = set(t["threshold"]["shares"])
    fk = set(suite["filtered"]["exact"]["k"]) | set(suite["filtered"]["approx"]["k"])
    fs = set(suite["filtered"]["threshold"]["shares"])
    fl = [f for f in suite["filters"] if f != "none"]
    c = suite.get("caps")
    if c and dataset in c["datasets"]:
        ks |= set(c["types"]["exact"]["k"]) | set(c["types"]["approx"]["k"])
        shares |= set(c["types"]["threshold"]["shares"])
        fk |= set(c["filtered"]["exact"]["k"]) | set(c["filtered"]["approx"]["k"])
        fs |= set(c["filtered"]["threshold"]["shares"])
        fl += [f for f in c["filters"] if f != "none" and f not in fl]
    # the suite's `filter_spec` adds to each kind of visible set's spec (the region sets' k-means sample, say)
    spec = suite.get("filter_spec", {})
    filters = {f: dict(FILTERS[f], **spec.get(FILTERS[f]["kind"], {}), k=sorted(fk), shares=sorted(fs)) for f in fl}
    return dict(k=sorted(ks), shares=sorted(shares), filters=filters)
