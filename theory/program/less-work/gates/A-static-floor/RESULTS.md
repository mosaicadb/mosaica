# Gate A results: static cluster reading against data

24 November 2026. **Preliminary: glove and yahoo only; LAION (images in distribution, text OOD) pending.**

Every count here is of an **idealised static reader**, not the library's: clusters read whole, in an order fixed
before any row is read, with each cluster's exact mean score μ_c = q·m_c and exact spread σ_c(q) computed from all of
its rows, exact search inside a read cluster, k = 10, mean recall@10 over 1,000 test queries against prep's exact
truth. Partitions are prep's (the build's own k-means). Scripts and the order of work: `NOTEBOOK.md`. Full tables:
`out/tables.md`. All figures [measured] (dataset, size and script named in each table) unless tagged otherwise.

(Sections to be completed when LAION is in.)
