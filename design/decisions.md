# Decisions

Requirements and choices the design is held to, as decided by the project's owner. Copied unchanged from section 10 of
[`../research/origins/FINDINGS.md`](../research/origins/FINDINGS.md) (19 November 2026), where the reasoning and the
measurements behind them are. Later work refines some of them: [`system.md`](system.md) describes the build as it
stands, including an optional sample of expected queries at build, which only changes cost, never correctness.

- **The seed is public.** It is a random seed stored in the clear in the bundle manifest, not a
  secret. The randomised guarantee requires queries and the corpus to be independent of it.
- **Crafting against the seed harms only the crafter.** Each item's decision depends only on its
  own code, so an item crafted against the seed affects only itself, by at most the deterministic
  bound; its writer could equally omit it or write a different vector. A query crafted against the
  seed can only make that query's own result wrong. No assumption about writers is needed.
- **A filter keeps its meaning.** Results are plain sets; no three-valued or "maybe" results.
- **The method must generalise across datasets and dimensions** (roughly 100 to 5,000), with no
  dataset-specific modelling.
- **The build is fitted to the data alone.** Users cannot be required to supply example queries, and
  a query's domain (item-like or text) is unknown at query time. Profiles, bit allocations and
  certificate weights are fitted using corpus items as pseudo-queries; no text anchors. (Learning a
  profile from the live query log at compaction remains possible later, since tuning affects cost
  and never correctness.)
- **Text queries are the expected common case.** Keep the randomised deep levels in the stream:
  they cost item queries ~1–3% and save text queries 8–18% (combined build, 1M).
