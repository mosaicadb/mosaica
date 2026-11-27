# Figures

Diagrams of how LIMINAL works, for the README, the documentation and papers. Each is a standalone SVG on a white
background. The caption below each is the text to place under it.

## `overview.svg`

Each item is stored as a stream of bytes that is read from the left only as far as needed: a key, two levels of codes
(16 and 32 B) whose bounds always hold, four levels whose bounds hold with probability 1 − ε over the index's random rotations, then the
full vector. A threshold query first takes in or skips whole clusters, then reads a few more bytes of each undecided item
at a time, and scores only the few items left with their full vectors. Matches from every stage go into the result.

## `interval.svg`

What reading more bytes does for one item: its score's bound narrows until it lies wholly above or below the threshold
t. Most items are decided within the first bytes (B), items near t take longer (C), and only an item very close to t
needs its full vector (D). Schematic: the widths are illustrative, not measured.

## `funnel.svg`

How many of 999,000 rows each step of a threshold query still has to look at, for a 1% answer. Image queries leave
the cluster stage with 21.4% of rows and need 0.23% of full vectors, so a query reads 14.1 bytes per row on average,
0.9% of a full scan, and takes 4.0 ms against 88 ms for a plain scan. Text prompts searched against images score every
row lower and more alike, so 96% of rows pass the cluster stage and more of them go deep; a query still reads 5.2% of a
scan's bytes and takes 23 ms.

Source: BioCLIP-2, 999,000 rows at 768 dimensions, the default build of commit fdbae778a (`liminal create`: two
deterministic levels at 16 and 32 B, 999 clusters, 3 groups), 20 image and 20 text queries, `e2e --nq 20 --runs 3
--sizes 0.01,0.5 --threads 1 --pin 7 --no-approx`, and the same with `--plan scan` for the plain scan, on a Ryzen 9
5900X on 27 November 2026. The `e2e2 a,...` lines give bytes per row, the share touched, full reads per row, then the
share entering each of the six levels and the share passed to the full vector. The logs are in
`~/code/vexact-data/funnel-c1m/` (`create.log`, `e2e.log`, `e2e-scan.log`).

## `clusters.svg`

How the cluster stage skips work. The support table bounds every row of a cluster from the anchor nearest the query,
so a cluster wholly below t is skipped and one wholly above is taken in, both unread. Inside each cluster that
straddles t the rows are sorted by a key that bounds their scores, so the rows it decides lie at the two ends and the
undecided ones form one range, found by binary search. Schematic: the bars are illustrative; the shares in the footer
are the funnel's measurements.

## `bounds.svg`

The two kinds of bound. At 16 and 32 B a row's score lies within the estimate plus or minus the query's weight norm
times a stored error norm, rounded up, for every row and every query. From 56 to 256 B a random rotation per block,
drawn at build, gives the estimate's error a known law whatever the data, so a half-width of c standard deviations
fails on the side a decision relies on with probability at most δ = ε / (N · L); the union bound over every row and
level gives 1 − ε for the whole answer. Schematic widths; c and δ are the default 1M build's.

## `viewers.svg`

Why one answer serves every viewer. Each decision about a row uses only that row's stored data, the query and the
threshold, so answering over all rows and keeping the viewer's rows gives the same result as answering over the
viewer's rows alone.

## `knn.svg`

The two k-nearest-neighbour queries. The exact query seeds a k-th best score τ₁, runs the threshold query at τ₁, and
selects by the rows' intervals: a row is dropped when at least k others lie wholly above it and certified when at most
k − 1 others can reach it. The approximate query reads clusters best first by an optimistic estimate of their scores
and stops when none of the next 8 can, by its estimate, reach the running k-th best; ψ moves only that stop.
Schematic values.

## Query flows: `flow-threshold.svg`, `flow-knn.svg`, `flow-approx-knn.svg`, `flow-approx-threshold.svg`

One slide per query, at 16:9, with the same stages in the same places, so the four can be shown in turn. The exact
threshold query is the base: exact k-NN runs it at a seeded k-th best score τ₁ and selects as it refines, the
approximate threshold query runs its reads on the clusters an optimistic key admits, and approximate k-NN reads clusters
best first and stops on a heuristic. Each planner hands a small or sparse visible set to a scan or to the exact query.
The shares on the threshold slide are the funnel's measurements; nothing else on these slides is measured.

## `approx-knn-map.svg`

Approximate k-NN drawn as a map, closeness to q standing for score, with every row visible (left) and with a visible
set of three regions (right). Each cluster's line toward q is (δ + ψρ)σ, σ its spread along the direction of q, so a
long cluster pointing at q can come close even when its centre is far. The query reads clusters in order of
(δ + 3ρ)σ, keeps the k best visible rows found as a circle around q, and stops when no cluster among the next 8 reaches
inside that circle. With a visible set, a cluster with no visible row never enters the order, the circle widens to the
nearest visible rows, and δ and ρ are estimated from the visible rows read. The picture is computed: 24 random
clusters in two dimensions with the query's order and stop run on them, k = 5, ψ = 4.5 and a window of 8; both panels
find the true 5 nearest. It sorts the clusters fully instead of using the stream's stand-in for σ. Rows of the clusters read
are coloured by the stage that decided them, as in `exact-threshold-map.svg`: the key and the 16 and 32 B levels drop
the rows that cannot beat the k-th best the cluster is read against, and the rest are scored from their vectors, every
row of the first cluster among them, as no k-th best is held yet. The bounds' widths are modelled as in that map.

## `approx-threshold-map.svg`

The approximate threshold query drawn the same way, the threshold a circle around q. The support table, modelled as a
bound looser than the clusters' own extremes, takes in the clusters wholly inside the circle and skips those wholly
outside, unread. Of the rest, a cluster is read, as the exact query reads it, only if its line ψσ reaches the circle.
Every row returned matches; a match in a cluster left unread would be missed, and here none is. Rows of the clusters read are coloured by
the stage that decided them, with the exact map's modelled widths, so the two maps can be compared row by row.

## `exact-threshold-map.svg`

The exact threshold query on the same clusters as `approx-threshold-map.svg`. The support table decides the same
clusters, and every other cluster is opened: there is no cluster test to miss a match. Each cluster's line toward q
ends at the support table's bound on how close its rows can come, which is guaranteed, where the approximate map's
ψσ line is an estimate. Inside an opened cluster each row
is coloured by the stage that decided it, the first whose bound clears the circle. Rows far from the circle stop at the
key and only rows almost on it reach their full vectors. The clusters and the support table's decisions are computed;
the stages' bound widths are modelled, set so that the shares going deeper match the funnel's (about 30% of the rows
entering the levels pass the 16 and 32 B levels, and about 4% reach the full vector).

## Sources

`src/` holds the scripts that draw every figure but `overview.svg`, `interval.svg` and `funnel.svg`, which are written
by hand: `python3 src/maps.py OUTDIR` draws the three maps, `python3 src/flows.py OUTDIR` the four flows, and
`python3 src/NAME.py NAME.svg` each of the others. `png/` holds every figure rendered at 1.5 times its size by `src/shot.mjs`, which needs Playwright:
`node shot.mjs FIGDIR OUTDIR NAME...`. Render them again after changing an SVG.
