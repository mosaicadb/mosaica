# Datasets to try

These datasets let you see Mosaica working on real data with one command. `mosaica demo` downloads a dataset, builds a database from it and opens its map in your browser. Above the map you can switch between datasets and choose whom to view the map as, and every point, count and cluster changes to what that viewer may see.

To look before installing anything, open the hosted demo at [demo.mosaicadb.com](https://demo.mosaicadb.com/). It shows the same page over 88.4 million places from Overture Maps, 20.7 million PubMed papers, 50,000 arXiv papers and the 202.6 million cells of the CELLxGENE Census.

![Overture Maps places across Europe on the hosted demo, with each country named](../assets/screenshots/mosaica_europe.webp)

To run it on your own machine, install the [Python package](https://pypi.org/project/mosaica/) with its `demo` extra and name a dataset:

```bash
pip install 'mosaica[demo]'
mosaica demo places
```

With [uv](https://docs.astral.sh/uv/), `uvx --from 'mosaica[demo]' mosaica demo places` does the same in a temporary environment, without installing the package.

The command prints the map's address and keeps serving it until you press Ctrl-C. The next run reuses what the first one built, so the map opens straight away. Name several datasets to put them on one page, as in `mosaica demo places arxiv-sample`, and use `mosaica demo --list` to see them all with their sizes. A large dataset can be built from part of itself: `gbif:64` reads 64 parts of GBIF instead of all of them. `--title` sets the page's title, and `--dir` keeps the datasets somewhere other than `~/.cache/mosaica/datasets/`.

In a clone of the repository, run `uv run mosaica demo places` instead. Its first run builds the `mosaica` binary and the map's JavaScript, so it needs cargo and npm.

The same datasets load in Python, where you can read and map them like any other database:

``` {.python notest}
import mosaica

db = mosaica.datasets.load("places")
db.view("world").count()
db.map(colour_by="feature_class")
```

After you upgrade Mosaica, the next run rebuilds the dataset, which replaces anything you wrote to it.

| Name | Items | Download | On disk |
|---|---|---|---|
| [`places`](#places) | 150,000 | 3 MB, or nothing in a clone | 23 MB |
| [`arxiv-sample`](#arxiv-sample) | 50,000 | 4 MB, or nothing in a clone | 20 MB |
| [`cellxgene`](#cellxgene) | 3.2 million | 58 MB | 540 MB |
| [`cellxgene`](#cellxgene) as `cellxgene:128` | 202.6 million | 3.7 GB | 32 GB |
| [`geonames`](#geonames) | 13.5 million | 425 MB | 2.8 GB |
| [`gbif`](#gbif) as `gbif:64` | 24 million | 530 MB | 3.6 GB |
| [`gbif`](#gbif), whole | about 3.8 billion | about 86 GB | about 400 GB |

Each dataset uses one of its real fields to decide who may see each item, standing in for the access rules your own data would have. The "Viewing as" picker offers Everything, which sees every item, and a few viewers who may each see part of the dataset. Each section below says who they are. In Python, `db.viewer(["IE"]).map()` shows `places` as someone who may see only Ireland.

Not built yet: the larger datasets Mosaica is benchmarked on, which are the full arXiv, MedCPT, Overture, PaperSeek and TreeOfLife. Their recipes are in [`corpora/`](https://github.com/mosaicadb/mosaica/tree/main/corpora), and most of them need a GPU to prepare.

## `places`

150,000 places from GeoNames: every town and city of 15,000 people or more, and a sample of everything else, from mountains to undersea features. The data comes with the repository, and GeoNames publishes it under CC BY 4.0.

**Views**

| View | Projection | What it shows |
|---|---|---|
| `world` | Web Mercator | Each place on a world map |

**Fields**

| Field | Type | Use |
|---|---|---|
| `geonameid` | 64-bit integer | GeoNames' id for the place |
| `name` | text | Searched |
| `feature_class` | category | Coloured by and filtered on |
| `feature_code` | category | Coloured by and filtered on |
| `country` | category | Coloured by and filtered on |
| `division` | category | Filtered on |
| `population` | 64-bit integer | Coloured and sized by |

**Layers**

| Layer | Kind | Levels |
|---|---|---|
| `admin/hierarchy` | tiered, each region named | Country, first-level division |

**Access.** A viewer sees a place when they hold its country code, such as `IE`. The picker's viewers are Everything, the European Union, the United States, the United Kingdom and Japan.

## `arxiv-sample`

50,000 arXiv papers laid out by topic in two maps, with arXiv's own classification and the topic clusters that [Toponymy](https://github.com/TutteInstitute/toponymy) found and named. The papers have titles but no abstracts. The data comes with the repository, and arXiv publishes the paper metadata under CC0.

![The 50,000 papers of arxiv-sample coloured by archive, with Toponymy's topic names over the map](../assets/screenshots/mosaica_arxiv.webp)

**Views**

| View | Projection | What it shows |
|---|---|---|
| `topics` | none | Papers by topic, in many small islands |
| `topics-wide` | none | Papers by topic, in broader regions |

**Fields**

| Field | Type | Use |
|---|---|---|
| `id` | 64-bit integer | The paper's id in the sample |
| `archive` | category | Coloured by and filtered on |
| `primary_category` | category | Coloured by and filtered on |
| `submitted_at` | timestamp | Coloured by |
| `title` | text | Searched |
| `arxiv_id` | keyword | Looked up |

**Layers**

| Layer | Kind | Levels |
|---|---|---|
| `taxonomy/arxiv` | tiered, each category named | Archive, subject class |
| `clusters/toponymy` | tiered | 16, 46, 161 and 574 topics |
| `topics/toponymy` | names for `clusters/toponymy` | One name for each topic |

**Access.** A viewer sees a paper when they hold any of its arXiv categories, such as `cs.LG`. The picker's viewers are Everything, computer science, mathematics, physics and statistics.

## `geonames`

Every place in GeoNames, about 13.5 million, downloaded from [download.geonames.org](https://download.geonames.org/export/dump/) under CC BY 4.0. GeoNames updates its files every day, so your count will differ a little from the table's. To try a smaller part first, `geonames:1000000` builds from a million of them.

It takes about a quarter of an hour on a 16-core machine with 16 GB of memory, and needs a few gigabytes of extra disk space while it prepares.

**Views**

| View | Projection | What it shows |
|---|---|---|
| `world` | Web Mercator | Each place on a world map |

**Fields**

| Field | Type | Use |
|---|---|---|
| `geonameid` | 64-bit integer | GeoNames' id for the place |
| `feature_class` | category | Coloured by and filtered on |
| `feature_code` | category | Coloured by and filtered on |
| `country` | category | Coloured by and filtered on |
| `admin1` | category | Filtered on |
| `admin2` | category | Filtered on |
| `admin3` | category | Filtered on |
| `admin4` | category | Filtered on |
| `timezone` | category | Filtered on |
| `population` | 64-bit integer | Coloured and sized by |
| `elevation` | 16-bit integer | Coloured and sized by |
| `dem` | 16-bit integer | Coloured and sized by |
| `modification_date` | timestamp | Coloured by |
| `name` | text | Searched |

**Layers**

| Layer | Kind | Levels |
|---|---|---|
| `features/taxonomy` | tiered | Feature class, feature code |
| `admin/hierarchy` | tiered, each region named | Country, then four levels of administrative division |

**Access.** A viewer sees a place when they hold its country code. The picker's viewers are Everything, the European Union, the United States, the United Kingdom and Japan.

## `gbif`

Every GBIF occurrence with a coordinate: a record of a plant, animal or fungus seen at a place and time, from museum specimens to citizen sightings. Mosaica reads GBIF's monthly snapshot from its public copy on Amazon S3. Each record carries its publisher's licence, which is CC0, CC BY or CC BY-NC, and GBIF asks you to cite the snapshot's DOI, which is saved in `raw/citation.txt`.

The whole snapshot is very large, so start with a sample. `mosaica demo gbif:64` reads 64 of the snapshot's roughly 10,000 parts, which is about 24 million occurrences, and takes under ten minutes. Each part you add brings about 370,000 more.

**Views**

| View | Projection | What it shows |
|---|---|---|
| `geo` | Web Mercator | Each occurrence where it was recorded |

**Fields**

| Field | Type | Use |
|---|---|---|
| `kingdom` | category | Coloured by |
| `specieskey` | keyword | Filtered on |
| `year` | 16-bit integer | Filtered on |
| `scientificname` | keyword | Shown on the item card |
| `gbifid` | 64-bit integer | GBIF's id for the occurrence |

**Layers**

| Layer | Kind | Levels |
|---|---|---|
| `taxonomy/tree` | tiered | Family, genus, species |

**Access.** A viewer sees an occurrence when they hold its country code, its year as in `y:1900`, or its species key as in `s:2498036`. The picker's viewers are Everything, the European Union, the United States, the United Kingdom and Japan.

## `cellxgene`

The single cells of the CZ CELLxGENE Discover Census, version 2025-11-08: 202.6 million human and mouse cells, each placed on a map of its species by a UMAP of the scVI embedding that the Census publishes for it, with the Cell Ontology drawn over both maps. The Chan Zuckerberg Initiative publishes the Census under CC BY 4.0. Cite it as CZ CELLxGENE Discover, *Nucleic Acids Research* 53(D1), D886-D900 (2025), PubMed 39607691.

Laying the cells out takes a GPU, so Mosaica reads them from files its own [`corpora/cellxgene`](https://github.com/mosaicadb/mosaica/tree/main/corpora/cellxgene) recipe made from the Census and published on Hugging Face as [`mosaicadb/cellxgene-census-map`](https://huggingface.co/datasets/mosaicadb/cellxgene-census-map), under CC BY 4.0 as well. The cells are in 128 parts of about 1.6 million, and each part is a uniform sample of each species, so any number of parts looks like the whole map. `mosaica demo cellxgene` reads the first 2 parts, about 3.2 million cells. `cellxgene:16` reads 16 parts, and `cellxgene:128` reads every cell. Fetching, preparing and building all 128 parts took 29.6 minutes and at most 20.5 GB of memory on a 12-core machine with 47 GB of memory and a local NVMe disk.

A cell that appears in more than one Census dataset is listed once for each. Filter on `is_primary_data` to count each cell once.

**Views**

| View | Projection | What it shows |
|---|---|---|
| `human` | none | Each human cell, near cells of similar type |
| `mouse` | none | Each mouse cell, near cells of similar type |

**Fields**

| Field | Type | Use |
|---|---|---|
| `id` | 64-bit integer | The cell's id in the dataset |
| `soma_joinid` | 64-bit integer | Shown on the item card: the cell's row in its species' Census experiment |
| `cell_type` | category | Coloured by and filtered on |
| `tissue` | category | Coloured by and filtered on |
| `tissue_general` | category | Coloured by and filtered on |
| `disease` | category | Coloured by and filtered on |
| `assay` | category | Coloured by and filtered on |
| `sex` | category | Coloured by and filtered on |
| `development_stage` | category | Coloured by and filtered on |
| `self_reported_ethnicity` | category | Coloured by and filtered on |
| `suspension_type` | category | Coloured by and filtered on |
| `organism` | category | Filtered on |
| `collection` | category | Coloured by and filtered on |
| `dataset` | category | Filtered on |
| `is_primary_data` | true or false | Coloured by and filtered on |
| `dataset_id` | keyword | Filtered on |
| `donor_id` | keyword | Filtered on |
| `n_genes` | 32-bit integer | Coloured by and filtered on |
| `raw_sum` | 32-bit float | Filtered on |

**Layers**

| Layer | Kind | Levels |
|---|---|---|
| `cell-ontology` | tiered, each type named | Class, lineage, parent type, cell type |

**Access.** Every Census collection is public, so this dataset picks 35 of its 304 collections by a seeded rule to stand in for restricted ones. Their cells, 12.8% of the whole, carry the term `collection:` followed by the collection's id, and every other cell is public. A category value, such as a disease, is listed only to a viewer who can see one of its cells. The picker's viewers are Public collections, who hold no terms, Every collection, the Human Lung Cell Atlas and a study of inflammatory gut diseases. The first is the default, and none of them reads as the operator.
