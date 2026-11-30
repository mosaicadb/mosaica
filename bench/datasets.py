# The datasets the suites can name, and where each comes from.
#   source "annb": an ANN-Benchmarks HDF5 file (train, test, neighbors, distances), from ann-benchmarks.com
#   source "vibe": a VIBE HDF5 file (the same keys, and on out-of-distribution sets learn and learn_neighbors, a sample
#                  of the query distribution), from VIBE's Hugging Face dataset, as VIBE's run.py downloads it
#   source "prepared": the f16 corpus and the queries of another dataset's prep (`from_dataset`, under DATA/prep, or
#                  prep's --from-prep), hard-linked, not copied; `queries` takes the first n queries of each kind there
#   source "bioclip": BioCLIP-2 image embeddings fetched by bioclip/fetch.py (RAW dir of e00..e19.npy) and the
#                  BioCLIP-2 text-prompt embeddings (TEXT dir with text_q.npy, text_insample.npy and optionally
#                  text_train.npy), built as bioclip/prep.py builds them; not hosted anywhere public
# Every dataset is cosine: vectors are normalised in f64 at prep. `ood`: queries come from another distribution than
# the corpus (text against images), and the learn sample (when the source has one) goes to the index's dual fit.
VIBE_URL = "https://huggingface.co/datasets/vector-index-bench/vibe/resolve/main/{name}.hdf5"
ANNB_URL = "http://ann-benchmarks.com/{name}.hdf5"


def vibe(n, d, ood=False, kind="text"):
    return dict(source="vibe", url=None, N=n, d=d, ood=ood, kind=kind)


def annb(n, d, kind="words"):
    return dict(source="annb", url=None, N=n, d=d, ood=False, kind=kind)


DATASETS = {
    # ANN-Benchmarks
    "glove-100-angular": annb(1_183_514, 100),
    "nytimes-256-angular": annb(290_000, 256, "text"),
    # Euclidean in ANN-Benchmarks; here normalised like every set, so its truth is the cosine one
    "sift-128-euclidean": annb(1_000_000, 128, "images"),
    # VIBE's cosine and normalized sets up to 1.5M vectors (bench/adapters/vibe/README.md)
    "yahoo-minilm-384-normalized": vibe(677_305, 384),
    "glove-200-cosine": vibe(1_193_514, 200, kind="words"),
    "imagenet-clip-512-normalized": vibe(1_281_167, 512, kind="images"),
    "arxiv-nomic-768-normalized": vibe(1_344_643, 768),
    "landmark-dino-768-cosine": vibe(760_757, 768, kind="images"),
    "inaturalist-resnet-2048-cosine": vibe(499_000, 2048, kind="images"),
    "laion-clip-512-normalized": vibe(1_000_448, 512, ood=True, kind="text->images"),
    "imagenet-align-640-normalized": vibe(1_281_167, 640, ood=True, kind="text->images"),
    "yandex-200-cosine": vibe(1_000_000, 200, ood=True, kind="text->images"),
    # BioCLIP-2: 999,950 image embeddings; 50 held-out images and 100 text prompts as queries
    "bioclip2-768": dict(source="bioclip", url=None, N=999_950, d=768, ood=True, kind="images+text->images"),
}

# The LAION scale sets (prep_scale.py): CLIP ViT-B/32 embeddings of LAION-400M as LAION released them (410 parts of
# 1,000,448 image and text embeddings each, f16, 512 dimensions; part 8 holds 642,675 and the last part about half),
# from deploy.laion.ai. Part 0's images are exactly VIBE's laion-clip-512 corpus (VIBE's datasets.py reads
# img_emb_0.npy and draws its queries from text_emb_0.npy), checked here to 9e-8 after normalisation. A population is
# the first `parts` parts; each size takes the same uniform random fraction of every part's rows (seeded by part), and
# a smaller size's rows are a prefix of the same per-part permutation, so 10M is inside 20M inside 50M, stratified by
# part (as research/native-prototype/REPORT_SCALING.md built R1M inside R3M). Queries are text embeddings of part 0
# (out of distribution, as VIBE's), and in the suites that ask for them image embeddings of a part outside the
# population.
LAION_URL = "https://deploy.laion.ai/8f83b608504d46bb81708ec86e912220/embeddings/{kind}_emb/{kind}_emb_{part}.npy"


def laion_scale(parts, fraction, n):
    return dict(source="laion-scale", url=None, N=n, d=512, ood=True, kind="text->images", parts=parts,
                fraction=fraction)


DATASETS.update({
    # the first 100 parts hold 99,687,027 rows (part 8 has 642,675), so 20% is 19.9M and 50% 49.8M
    "laion-10m": laion_scale(100, 0.1, 9_968_723),
    "laion-20m": laion_scale(100, 0.2, 19_937_445),
    "laion-40m": laion_scale(100, 0.4, 39_874_791),
    "laion-50m": laion_scale(100, 0.5, 49_843_514),
    "laion-100m": laion_scale(100, 1.0, 99_687_027),
    # the same code on two parts: 200k in 500k in 1M
    "laion-s200k": laion_scale(2, 0.1, 200_090),
    "laion-s500k": laion_scale(2, 0.25, 500_224),
    "laion-s1m": laion_scale(2, 0.5, 1_000_448),
    # the size suite (scale-size): the first 10 parts (9,646,707 rows), nested 0.48M in 0.96M in 1.93M in 4.82M in 9.65M, with text and image
    # queries (the image queries from part 10, outside the population)
    "laion-p10-500k": laion_scale(10, 0.05, 482_332),
    "laion-p10-1m": laion_scale(10, 0.1, 964_673),
    "laion-p10-2m": laion_scale(10, 0.2, 1_929_345),
    "laion-p10-5m": laion_scale(10, 0.5, 4_823_354),
    "laion-p10-10m": laion_scale(10, 1.0, 9_646_707),
    # its end-to-end test: part 0 only, 20k in 50k, image queries from part 1
    "laion-p1-20k": laion_scale(1, 0.02, 20_009),
    "laion-p1-50k": laion_scale(1, 0.05, 50_022),
})


# Deep1B (scale_sources.Deep): big-ann-benchmarks' DEEP1B, 10^9 GoogLeNet image descriptors compressed to 96
# dimensions by PCA, f32, unit length as distributed (checked at prep: stream.json's norm_dev). A size is a prefix of
# base.1B.fbin, as big-ann-benchmarks crops its 10M and 100M sets, read with range requests, so the sizes are nested
# and only the largest one's rows are downloaded. Queries: the 10,000 of query.public.10K.fbin (the same distribution
# as the corpus; no learn sample). big-ann-benchmarks publishes ground truth (L2, top 100) at 10M, 100M and 1B
# (DEEP_GT), which check_scale_prep.py compares with: on unit vectors L2 ranks as cosine does.
DEEP_URL = "https://storage.yandexcloud.net/yandex-research/ann-datasets/DEEP/{file}"
DEEP_GT = {10_000_000: "https://dl.fbaipublicfiles.com/billion-scale-ann-benchmarks/GT_10M/deep-10M",
           100_000_000: "https://dl.fbaipublicfiles.com/billion-scale-ann-benchmarks/GT_100M/deep-100M",
           1_000_000_000: "https://storage.yandexcloud.net/yandex-research/ann-datasets/deep_new_groundtruth.public.10K.bin"}


def deep(n):
    return dict(source="deep1b", url=None, N=n, d=96, ood=False, kind="images")


DATASETS.update({f"deep-{k}": deep(n) for k, n in (("1m", 10 ** 6), ("5m", 5 * 10 ** 6), ("10m", 10 ** 7),
                                                    ("20m", 2 * 10 ** 7), ("50m", 5 * 10 ** 7), ("100m", 10 ** 8),
                                                    ("200m", 2 * 10 ** 8), ("1b", 10 ** 9))})

# MS MARCO v2.1 (scale_sources.MsMarco): the TREC RAG 2024 corpus, 113,520,750 passages embedded with Cohere
# embed-english-v3 (1,024 dimensions), from Cohere's Hugging Face dataset (the embeddings Apache 2.0; the texts under
# MS MARCO's terms, not used here). Its passages_npy/ holds them as 60 f16 .npy files (232 GB); the dataset viewer's
# 53.2M rows are a partial conversion of the parquet copy. A size keeps the same random fraction of every file's
# blocks of `unit` (1,000) consecutive rows, seeded by file, smaller sizes a prefix of the same permutation, so the
# sizes are nested and stratified by file, and only the largest size's blocks are downloaded (range requests).
# Consecutive rows are passages of one document, so a size holds whole runs of documents rather than a random share
# of every document's passages. Queries: the 1,677 TREC Deep Learning 2021-2023 queries of queries_jsonl/ (the
# `test` split), of which nq; no learn sample (too few to split one off). The file's top-1,000 over the whole corpus
# per query (`top1k_offsets`, rows of the 60 files stacked) is a check of the rows a size holds (check_scale_prep.py).
MSMARCO_URL = "https://huggingface.co/datasets/Cohere/msmarco-v2.1-embed-english-v3/resolve/main/{path}"
MSMARCO_ROWS = 113_520_750


def msmarco(n, target):
    return dict(source="msmarco", url=None, N=n, d=1024, ood=True, kind="text", fraction=target / MSMARCO_ROWS,
                unit=1000)


DATASETS.update({
    "msmarco-1m": msmarco(1_000_000, 10 ** 6),
    "msmarco-5m": msmarco(5_002_887, 5 * 10 ** 6),
    "msmarco-20m": msmarco(20_003_251, 2 * 10 ** 7),
    "msmarco-50m": msmarco(49_999_852, 5 * 10 ** 7),
})


# The filter ladder at 9.65M (filter-ladder-10m): laion-p10-10m's corpus (scale-size's prep, f16 only), with 50 image
# queries (of part 10, outside the corpus) and 50 text queries (of part 0) from its 2,000. `duplicates`: approximate
# recall counts a returned bit-identical duplicate of a missed truth item as found, as at scale (LAION has many).
DATASETS["laion-9.65m"] = dict(source="prepared", url=None, N=9_646_707, d=512, ood=True, kind="images+text->images",
                               from_dataset="laion-p10-10m", queries=dict(image=50, text=50), duplicates=True)


def url(name):
    ds = DATASETS[name]
    if ds["source"] == "vibe":
        return VIBE_URL.format(name=name)
    if ds["source"] == "annb":
        return ANNB_URL.format(name=name)
    return None
