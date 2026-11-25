# 08. Small cells: can routing and a cell's description stop scaling with the number of cells?

24 to 25 November 2026. A theorist's proposal for the less-work track; not refereed, and no statement here has
been read by anyone but its author. The tests it asks for are in `08-small-cells-TESTS.md`; the toys are in
`../toys/p08/`. Real data is the gate's (`../gates/small-cells/`); nothing here was computed on a corpus.

**The answer first.**

1. *It can be done, and the way to do it is known.* A cell's key can be a table entry and its description nothing
   but its position: split each stored cluster (a **parent**) by a residual codebook shared by the parents of a
   group, store the rows of a parent in the order of their codeword, and give cell (c, j) the key μ_c + q·w_j. Then
   F cells a parent cost one codebook product per group touched and one addition a cell, and no byte a cell beyond a
   2-byte offset. No floor forbids this: the information a router must read about a cell is its address, log₂ K
   bits (Proposition 2.1), and the address is the position. The construction is in the literature as "grouping and
   pruning" (Baranchuk, Babenko and Malkov 2018), where it skipped half the sub-cells at no loss of recall.
2. *It is worth a factor of 2 to 4 in rows, not 21 to 36* [model]. The 21 to 36 is the clairvoyant order's, and the
   clairvoyant order reads the cells that hold the answers, about k cells whatever their size; it is a statement
   about cell size and says nothing about routing. For a router that does not know the answers, the leaf floor of
   chapter 6 (Theorem 6.20.2) applies to composed cells with no hypothesis relaxed, and at the measured profiles it
   allows 31-row cells 4.7 to 6.6 times fewer rows than 2,000-row cells with free cells and exact means, and 2.5 to
   5 times with composed keys that keep 0.6 to 0.85 of the cells' share (§3.4). The gate's first table (yahoo, one
   seed) agrees with the free-cell figure: 6.7 times by the centre order with exact means, where the model's ratio
   is 6.3. In a bill weighted to the leaves study's times that is 1.6 to 4.4 times over the best flat cell size at
   10⁶ to 10⁷ rows on the LAION and yahoo fits and 1.2 to 2 on glove's, with an exponent in N 0.05 to 0.13 below the
   best flat rule's (§4.4). That bill leaves out the cost of opening a parent, which item 3 puts back; with it my
   prediction in time is 1.1 to 2.
3. *Which obstacle binds.* Not storage, and not the scan of K centres as such: a tree of stored centres removes the
   scan. What binds a cell of tens of rows is **the cost of forming one key from one stored centre**, n bytes
   against the 18.5 B of a row: a cell must hold more rows than its key costs in rows (Proposition 1.2), which is
   the positional budget's "centres stop paying near 100 rows". A composed key removes that term. What then binds
   is, in rows, the **leaf floor**: the share of a neighbour's score that no cell of that size explains. The
   positional budget is not violated; a composed cell is exactly its use (§3.1). **In time something else binds
   first, and the gate's harness found it while I wrote: opening a cluster on the index path costs 8.1 µs, about
   300 row reads** (glove; §7 item 6). A reader of 31-row cells opens 24 to 35 parents to read 1,000 rows, so it
   spends seven times more on opening parents than on rows. With that cost in the bill the gain over the best flat
   size falls to 1.1 to 1.2 times at 10⁶ rows and 1.2 to 2.0 at 10⁷; at the direct path's 0.44 µs it is 1.2 to 2.8
   and 1.6 to 4.0 (§4.4). The lever small cells need is a cheaper parent, not a better cell.
4. *Two things I did not expect.* (a) Chapter 6's open conjecture, that a sub-centre coded as a row cannot rank
   because the code's error is as large as the spread, is **false as a statement about ranking**: a key whose
   error equals its spread is a level with half the share (Proposition 2.2), and keeps about half the gain in the
   model and 0.27 to 0.50 of it in four toys. It is true only of that code at that scale. (b) **The exact spread
   of a 31-row cell is mostly memory of the answer it holds** (Lemma 2.5): one neighbour at 4 standard deviations
   raises the key μ + 3σ of its own 31-row cell by 0.76 of a standard deviation, and no stored summary can
   reproduce a small cell's exact spread without storing the cell. In two toys with nothing built in, removing the
   answers from the cell's statistics cost 1.7 and 2.4 times in rows at 31 rows. The gate's first table shows the
   pattern the lemma predicts, a spread worth 1.19 times at 2,000 rows and 2.49 times at 31 (§7), and cannot yet
   tell memory from information; its test S3 can. If S3 confirms it, the prize curve "static order with exact
   spreads" (14 times on yahoo) overstates what any index can reach at small cells, and the honest prize at 31 rows
   is the centre order's 5 to 7 times (yahoo) or the borrowed spread's 2.5 to 5.8 (audit §2.4), before the price of
   composing.

The recommendation is §4: **residual-prefix cells** inside parents of 2,000 rows, or of 8,000 while opening a
parent costs what it does today, at 125 rows a cell unless a parent's cells can be pruned by stage (the gate's
first table already fails my bar on keys formed at 31 rows, §7), gated on three measurements (S1, S2, S3 of the
tests file) and, for time, on the cost of opening a parent (S10). The strongest reasons to expect less than
predicted are in §4.6. If S1 fails, §4.7 says what is then proved.

**Map.**

| Section | Question | Results |
|---|---|---|
| §1 | What does a query cost when routing is counted, and what can "not scaling with the cells" mean? | Model 1.1; Propositions 1.2, 1.3; which of time and storage binds at 10⁶, 10⁸, 10⁹ |
| §2 | How much must be read about a cell, and what does structure cost? | Proposition 2.1 (the address floor); Proposition 2.2 (a noisy key is a level); Corollary 2.3 (bits for a described offset); Identity 2.4 (the ledger); Lemma 2.5 (memory); Proposition 2.6 (no price in a Gaussian model); Model 2.7; the conjecture decided (§2.6) |
| §3 | Is the right object a tree-structured code, and do the leaf floors cap it? | Definition 3.2; Proposition 3.3; the cap at realistic parameters (§3.4) |
| §4 | What to build, and what it should give | the construction; Proposition 4.1 (the exponent); exact modes, filters, failure modes |
| §5 | Tests | pointer and summary |
| §6 | Known against new | table |

---

## 0. Setting, sources, local symbols

The index is chapter 0's: N unit rows in ℝⁿ, K clusters by k-means with centres stored at 8 bits a dimension, G
groups with a basis each, and per row a key and coded levels read in order. The approximate k-NN path scores every
centre, reads clusters in decreasing μ_c + ψσ_c and stops by a rule; chapter 6, §6.11 measures its read as
rows ∝ n̄^u·N^v with n̄ = N/K.

*What I read.* `theory/README.md`, `00-notation.md`; chapter 6, §6.11, §6.19 to §6.24, §6.27 and its Open list;
chapter 8, §8.9, items 8.9.10 to 8.9.13; chapter 2, §2.2, §2.3 (statements and the proof of Theorem 2.3.6) and
§2.5's opening; chapter 5's opening; chapter 1, the passages on how a level is coded and scored (lines on the
nested per-coordinate code, 4-bit units, 16-entry tables and blocks of 32 rows, and the item scale η); proposal 04,
Direction 2; proposal 02, Direction 2 and Lemma 3.2; the referee's report on the static floor, Summary and §5 to §8;
the headroom audit, §2 to §6; the leaves-study input; gate A's notebook and `out/tables.md`; the small-cells gate's
notebook and `compose.py` as they stood at 23:40 on 24 November. *At the source:* Baranchuk, Babenko and Malkov
(arXiv:1802.02422, pages 6 to 12 read); SPANN (arXiv:2111.08566, pages 4 to 8 read); the Faiss wiki page "Additive
quantizers", section "Additive coarse quantizers" (through a summary of the page). Everything else is from memory
and tagged so.

*Local symbols* (also in the table at the end). b: the mean number of rows in a cell. A **parent** is a cluster
whose centre is stored; b₀ its rows, K₀ = N/b₀ their number, F = b₀/b the cells a parent. ROW: the cost of one row
read, in bytes of a centre scored (§1). c_key: the cost of forming one cell key, in row reads. λ ∈ [0, 1]: the
share of a cell system's variance share that a key keeps (Proposition 2.2); the multiplier of chapter 6's knapsack
proofs is written ℓ here. κ_g: the share of the free cells' *log gain in rows* that a composed system keeps
(§4.4); in the model κ_g ≈ λ. ρ_e: the variance of a key's error over the variance of the offset it estimates.
ϑ_c, ϑ_ex, ϑ_key, ϑ_het: shares of a query's score variance (Identity 2.4). k̃: the number of coordinates of a
codeword in a group's basis. k_q: the quantisation dimension n_quant of proposal 02, §2.2 (ϑ(K) = 1 − K^(−2/k_q)).

---

## 1. The bill of a query, with routing on it

This section writes a query's cost as routing plus rows, says what "does not scale with the number of cells" can
mean, and shows which term stops small cells. The unit is one first-level row read.

**Model 1.1** (the bill). [model] A **cell system** is a partition of the rows into K cells, a stored description
of the cells, and a rule by which a query forms a **key** for some cells and reads cells whole in an order. For a
query,

    Cost = R_fix + c_open·(parents opened) + c_key·(cells keyed) + (rows read),

where R_fix is what the query computes once whatever it reads (centres scored, codebook products), in row reads,
and c_open is what opening a cluster costs before any of its rows is read. I wrote the model without c_open and
added it on 25 November when the gate's harness measured it (§7 item 6): 8.1 µs on the index path and 0.44 µs for
a cluster read directly, against 0.022 to 0.031 µs a row, so c_open ≈ 300 or 16 row reads [measured by the gate's
harness, glove, n = 100]. The tables below say which version they use.
A stored centre scored exactly costs n/ROW row reads. ROW is 18.5 if cost is bytes touched and a row is its first
level (key, 16 B level, norm codes). In time a row costs more than its first level, because a share of rows read go
on to further levels and to the stored vector. Two figures of the leaves study fix it [computed from measured
figures, `toys/p08/cost.py`]: routing at 14 to 34% of a query at 9.65M rows, 4,823 centres and n = 512, and
1,000-row clusters at 0.80 to 0.92 of the time of 2,000-row clusters at 0.96M. With chapter 6's law for LAION text
both are met at ROW ≈ 50 (routing share 26%; ratio 0.79) and neither at 18.5 (ratio 0.94). So **in time a centre at
n = 512 costs about 10 row reads, and in bytes 28**. Both are carried below. A third figure of the study the model
does not meet: at 9.65M it puts plain 2,000-row clusters at 0.62 of today's 8,000-row rule, and the study measured
0.74 to 1.09 (and leaves at 0.69 to 0.95 where the model gives 0.52). So a constant ROW overstates what smaller
cells save in time at that size by 1.3 to 1.8, which the study's own remark that its row law fails across cell
sizes also says. c_open, which favours large clusters, closes only a little of that gap (with c_open = 300 the
model's 0.62 becomes 0.66); the rest is unexplained, and every time figure below inherits it.

**What "does not scale with the number of cells" can mean.** Four things, of which three can be had.

- (M1) *Stored description*: bytes of description per cell that do not grow with n, so that description bytes per
  row vanish as b shrinks. Free cells have n bytes a cell.
- (M2) *Fixed routing*: R_fix independent of K at a fixed N.
- (M3) *Marginal routing*: c_key a constant number of table operations, independent of n.
- (M4) *Cells keyed independent of K*. This cannot be had: a reader keys at least the cells it reads, and it reads
  at least the answer's footprint, about min(k, cells holding the k answers) cells.

**Proposition 1.2** (when a cell pays). [proved, unrefereed; Corollary 6.21.3 with the costs named] Let a parent of
b₀ rows be read whole, or be split into F cells of b = b₀/F rows whose keys cost c_key row reads each, after which a
share s of its rows is read. Splitting lowers the parent's cost if and only if b > c_key/(1 − s), and the key cost
is a share c_key/(c_key + s·b) of what the split parent costs.

*Proof.* Whole, the parent costs b₀. Split, it costs F·c_key + s·b₀. The difference is b₀(1 − s) − F·c_key, positive
if and only if b₀/F > c_key/(1 − s). The share is F·c_key/(F·c_key + s·b₀). ∎

With a stored centre, c_key = n/ROW. The measured s at 16 and 64 cells a parent is 0.3 to 0.5 with keys that need
no new state (audit §2.4: factors 2.1 to 5.8). So a cell with a stored centre must hold more than 40 to 56 rows in
bytes, or 14 to 20 in time, at n = 512, merely to break even, and b = 3·c_key/s for its keys to be a quarter of
the split parent's cost: 170 to 280 rows in bytes, 60 to 100 in time. This is proposal 04's "centres stop paying
near 100-row cells", as arithmetic. The gate's first table makes it sharper than I had it: at 31-row cells the
reader opens 24 to 35 parents to read 31 cells, so s is 0.02, not 0.3 (§7), and stored sub-centres would cost 12
to 48 times the rows they select (time to bytes, n = 384). With c_key = 2 B (a table entry and an add,
c_key ≈ 0.04 to 0.1) the condition is b > 0.2: it no longer constrains the size of a cell.

**Proposition 1.3** (the best flat size; proposal 02, §2.3). [proved, unrefereed, as calculus on Model 1.1 with the
law of §6.11] For flat cells with stored centres, Cost = (n/ROW)·N/b + C·b^u·N^v is least at
b* ∝ N^((1 − v)/(1 + u)), where routing is u/(1 + u) of the cost and the cost grows as N^((u + v)/(1 + u)).

**Which of time and storage is the constraint.** [computed, `cost.py`; n = 512]

| | 10⁶ rows | 10⁸ | 10⁹ |
|---|---|---|---|
| First-level rows, hot memory | 0.02 GB | 1.85 GB | 18.5 GB |
| Stored centres of 2,000-row parents | 0.26 MB | 26 MB | 0.26 GB |
| Stored centres of 31-row cells (16.5 B a row) | 0.02 GB | 1.65 GB | 16.5 GB |
| Scoring every 31-row centre, flat, per query | 17 MB | 1.65 GB | 16.5 GB |
| A whole query today, to recall 0.95 (this model, LAION and glove fits, ROW 18.5 to 50) | 1.3 to 6 MB | 20 to 120 MB | 100 to 400 MB |

Stored centres of 31-row cells are 1.3% of an index that keeps each row's f16 vector (2n bytes a row), so
**storage as such never binds**. As hot memory they double the first level, which matters from 10⁸ rows. **Time
binds first and at every N**: a flat scan of 31-row centres is 3 to 13 times a whole query at 10⁶ and 14 to 80 times
at 10⁸. A tree of stored centres removes the scan (only the children of opened nodes are scored) and leaves
Proposition 1.2's term untouched: every cell keyed still costs n bytes. So the binding constraint on small cells is
(M3), the marginal cost of a key, at every N; (M1) follows it, because a key that is a table entry needs no stored
centre; and (M2) is the centre scan of the parents, which is today's problem and has today's remedies (a stored
level above the parents, chapter 6, §6.19: 3.6 to 10 times fewer centres scored at up to 5% more rows [measured]).

---

## 2. What must be read about a cell, and what structure costs

Three questions are separated here that the phrase "routing information" runs together: what a router must *know*
about a cell (its address, Proposition 2.1), how *precisely* it must know a key (Proposition 2.2 and Corollary 2.3),
and what is lost when keys are *composed from shared parts* (Identity 2.4 to Model 2.7).

### 2.1 The address floor

**Proposition 2.1** (a router knows a cell by at most its description). [proved, unrefereed: Theorem U of the
static-floor referee, §6, applied to a coarser partition] In the setting of Theorem U, let a static rule read cell
c with a probability φ(q, y, c) that depends on c only through a description D(c) taking at most M values. Then its
(share, recall) is that of a static rule on the partition D∘c, which has at most min(K, M) cells. Hence
r ≤ β_{D∘c}(Sh) and kl(r‖Sh) ≤ I(D(C); Q) + KL(π‖η), and in the Gaussian pair model of the referee's Proposition W,
with rows distributed as the answers, kl(r‖Sh) ≤ W(min(ln K, ln M)). Conversely D(c) = c attains everything the partition allows: **no floor exceeds
log₂ K bits a cell**.

*Proof.* Write φ(q, y, c) = φ̃(q, y, D(c)) and let η′_d = Σ_{c: D(c) = d} η_c. Then r = E φ̃(Q, Y, D(C)) and
Sh = E Σ_c η_c φ̃(Q, Y, D(c)) = E Σ_d η′_d φ̃(Q, Y, d): the recall and share of the rule φ̃ on the partition D∘c, to
which Theorem U (i) and (ii) apply, and Proposition W bounds I(D(C); Q) by W(H(D(C))) ≤ W(min(ln K, ln M)). The
converse is the definition of β. ∎

Two readings. *From below*: a router that distinguishes fewer than M cell classes cannot beat M free cells, and
since W(R) ≤ ϱ₁²·R, reaching recall 0.9 at a share of 0.2% of the rows needs
ln M ≥ kl(0.9‖0.002)/ϱ₁² = 5.27/ϱ₁² nats: 10.5 bits a cell at ϱ₁ = 0.85 [computed]. *From above*: the floor on
what must be read about a cell stops at its address, 15 bits for 31-row cells in 10⁶ rows and 25 in 10⁹. The n
bytes of a stored centre are not information the router needs; they are one way of computing a key from the
address. **So no theorem of the information kind stands between small cells and a cheap router.** Whatever stands
there is a statement about how well a cheap *function* of (q, address) approximates the likelihood ratio, which is
the rest of this section.

*Remark* (operations). If keys are linear in q, key_c = q·v_c, and the v_c span k_v dimensions, the query must
compute k_v coordinates of q in some basis. The index computes V_gᵀq, all n coordinates of q in a group's basis,
whenever it opens a group (chapter 6, §6.24), so for codewords written in the top k̃ coordinates of that basis the
fixed part R_fix is F·k̃ multiply-adds per group touched and per stage, 4 centres' worth at F = 64, k̃ = 32, n = 512.

### 2.2 A key known imprecisely is a level with a smaller share

**Setting** (model T with a noisy last key). Unit total variance. A leaf (a row) in cell c has value
U = A_c + S_c + W, where A_c ~ N(0, ϑ_c) is its parent's value, S_c ~ N(0, v_s) the cell's offset, shared by the
cell's b leaves, and W ~ N(0, v_w) the leaf's own part, with ϑ_c + v_s + v_w = 1 and all independent, as in model T
(chapter 6, §6.19). The reader is given every A_c, and for every cell a **noisy offset** Y_c = S_c + E_c with
E_c ~ N(0, v_e) independent of everything else. Write ρ_e = v_e/v_s, λ = 1/(1 + ρ_e), ϑ_f = ϑ_c + v_s and

    Â_c = A_c + λ·Y_c,        ϑ′ = ϑ_c + λ·v_s = ϑ_c + λ(ϑ_f − ϑ_c).

**Proposition 2.2** (a noisy key is a level of share ϑ′). [proved, unrefereed, in model T] Let a reader name cells
one at a time, read each named cell whole, and stop when it chooses, each choice a function of the A_c, the Y_c, its
own independent randomness and the cells already read. With targets the leaves of value at least a fixed T and
recall the ratio of expectations of Theorem 6.20.2, recall r < 1 needs

    E[rows read] ≥ B_leaf(r; ϑ′),

the leaf floor of Theorem 6.20.2 at share ϑ′, and the rule "read the cells with Â_c above a threshold" attains it.
In particular the key to rank by is the shrunk key Â_c, not A_c + Y_c.

*Proof.* Let 𝒢′ be the σ-field of all A_c and Y_c. (S_c, E_c) are independent across cells and of the A's, so
given 𝒢′ the S_c are independent with S_c ~ N(λY_c, λv_e), by the normal regression of S on S + E:
Var(S | Y) = v_s·v_e/(v_s + v_e) = λv_e. Hence a leaf of cell c has, given 𝒢′, the law N(Â_c, λv_e + v_w), and
λv_e + v_w = (1 − λ)v_s + v_w = 1 − ϑ′. Unconditionally Â_c ~ N(0, ϑ_c + λ²(v_s + v_e)) = N(0, ϑ′) and
Cov(Â_c, U) = ϑ_c + λv_s = ϑ′. So (Â_c, U) has the joint law of (A_{D−1}, U) in Theorem 6.20.2 at share ϑ′.
Let p_c = Φ̄((T − Â_c)/√(1 − ϑ′)); the expected number of targets in cell c given 𝒢′ is b·p_c. Given 𝒢′ the
contents of different cells are independent, so the event that cell c is read, a function of 𝒢′, the randomness
and the contents of other cells, is independent of the content of cell c given 𝒢′ (the argument of Theorem 6.20.2
with "leaf" replaced by "cell": run the rule with cell c's content replaced by constants). Therefore
E[targets found] = E Σ_{c read} b·p_c. For every ℓ ≥ 0, Σ_{c read} b·p_c ≤ ℓ·b·#{c read} + Σ_c b(p_c − ℓ)₊, and the
rest is the computation of Theorem 6.20.2 word for word, with N = K·b leaves and p of a continuous law
(0 < ϑ′ < 1): E[rows read] ≥ N·P(Â > θ_r) = B_leaf(r; ϑ′). The threshold rule on Â attains it as there. ∎

The leaves of one cell are not independent given 𝒢′ (they share S_c − λY_c), which is why the statement is for
readers of whole cells. A reader that stops inside a cell can do better, and that is the row levels' job.

**What it buys.** The loss from an imprecise key is read off one number, λ, with no new theory: in rows it is the
leaf floor moved from ϑ_f to ϑ′. Evaluated at N = 10⁶, k = 10, r = 0.9 [computed, `floors.py`, part C]:

| ϑ_c → ϑ_f | parents | exact keys | ρ_e = 0.25 | ρ_e = 0.5 | ρ_e = 1 | ρ_e = 2 | ρ_e = 4 |
|---|---|---|---|---|---|---|---|
| 0.43 → 0.61 (the k_q = 22.5 profile, 2,000 → 31 rows) | 25,287 | 3,746 | 5,616 | 7,307 | 10,080 | 13,800 | 17,645 |
| 0.36 → 0.52 | 49,410 | 10,080 | 14,088 | 17,524 | 22,902 | 29,760 | 36,553 |
| share of the log gain kept, both rows | 0 | 1 | 0.79 | 0.65 | 0.48 | 0.32 | 0.19 |

The share of the log gain kept is λ to within 0.02 in every cell computed. **A key whose error is as large as the
spread it must rank (ρ_e = 1) keeps half the gain.**

*Toy* [model, `composed.py`]. Independent noise of variance ρ_e·v_s added to the exact keys of free 31-row and
125-row cells, on four synthetic corpora of 200,000 rows (described in §2.5), shrunk key, rows to recall 0.9, share
of the log gain kept:

| ρ_e | model | S (sphere) | G (graded Gaussian) | P (private subspaces) | PM (common subspace) |
|---|---|---|---|---|---|
| 0.25 | 0.78 | 0.70, 0.75 | 0.71, 0.64 | 0.74, 0.73 | 0.76, 0.72 |
| 1 | 0.48 | 0.39, 0.43 | 0.38, 0.27 | 0.50, 0.44 | 0.46, 0.44 |
| 4 | 0.19 | 0.18, 0.17 | 0.16, 0.08 | 0.21, 0.16 | 0.22, 0.17 |

(Two entries a cell: 125-row and 31-row cells.) The proposition is within 0.10 on three corpora, mostly on the
optimistic side, and up to 0.21 optimistic on the graded Gaussian, whose scores are far from model T's (its B_leaf is 60 times below its measured
rows). One seed, 400 queries; the differences between corpora are not resolved, the ordering in ρ_e is.

**Corollary 2.3** (the bits a described offset needs). [proved, unrefereed; the rate–distortion function of a
Gaussian vector under a quadratic distortion cited from memory: Cover and Thomas, Theorem 10.3.3] Let a cell's
offset o = s − m_c be N(0, Σ_S), let the query offset Δ be independent of it with second moment Σ_Q, and let T be
any description of o with I(T; o) ≤ B nats. Then every estimate ô(T) has

    E(Δ·(o − ô))² ≥ D(B) = Σᵢ min(γᵢ, θ),      Σᵢ ½ ln⁺(γᵢ/θ) = B,

γ₁ ≥ γ₂ ≥ … the eigenvalues of Σ_Q^½ Σ_S Σ_Q^½, so that ρ_e ≥ D(B)/Σᵢγᵢ and λ ≤ 1/(1 + D(B)/Σᵢγᵢ). For γ equal on
k dimensions, ρ_e ≥ e^(−2B/k).

*Proof.* E(Δ·e)² = E eᵀΣ_Q e for e = o − ô independent of Δ, a quadratic distortion in the coordinates Σ_Q^½ o,
whose covariance has eigenvalues γᵢ. For any channel from o to ô, the expected distortion is at least the
distortion–rate function at I(o; ô) ≤ I(T; o) ≤ B, by its definition as an infimum over channels, and for a
Gaussian vector that function is reverse water-filling. ∎

This is chapter 2's water level in its mean-square form. Theorem 2.3.6 bounds the certified half-width by
W(H) = Σᵢ √min(γᵢ, θ) at the same θ; the mean-square error is Σᵢ min(γᵢ, θ). With aᵢ = √min(γᵢ, θ) the root of the
second over the first is ‖a‖₂/‖a‖₁, the ratio that chapter 6 calls ρ_{g,ℓ}, a level's statistical width as a share
of its certified one. So the routing floor is chapter 2's floor read statistically, and Proposition 2.2 turns it
into rows. Numbers [computed, `floors.py`, part D]: for an offset of 20 effective dimensions, λ = 0.5, 0.75, 0.9
and 0.97 need at least 10, 20, 33 and 51 bits; at 30 dimensions 15, 30, 50 and 76. **A description of a
sub-centre's offset needs 3 to 6 bytes, not n bytes**, if it is matched to the offsets' spectrum.

Corollary 2.3 is a floor for *describing given* offsets, as free sub-centres are. A composed system does not
describe given offsets: it chooses the cells so that their offsets are codewords, and B = ln F nats of address
then carry a description with ρ_e = ϑ_het/v_s, which the corollary does not bound. That is the next subsection.

### 2.3 The ledger of a composed key

**Identity 2.4** (the ledger). [proved, unrefereed: the law of total variance] Fix a query, a partition into cells
and any key κ_cell. With E the mean over rows, μ_cell the mean score of a row's cell and V_tot the variance of the
scores,

    E(s − κ_cell)² = E(s − μ_cell)² + E(μ_cell − κ_cell)²,        that is        1 − ϑ_key = (1 − ϑ_ex) + ϑ_het,

where ϑ_ex = 1 − E(s − μ_cell)²/V_tot is the cells' share with exact means, ϑ_het = E(μ_cell − κ_cell)²/V_tot and
ϑ_key = ϑ_ex − ϑ_het. For composed keys κ = μ_c + q·w_j with least-squares codewords (w_j the mean residual of the
rows of codeword j over the parents of its group), Σ_c n_{cj}·q·(r̄_{cj} − w_j) = 0 for every j, with r̄_{cj} the mean
residual of cell (c, j), and ϑ_het·V_tot = Σ_j (n_j/N)·Var_c(q·r̄_{cj}): **the heterogeneity is the between-parent
variance of the offsets of same-codeword cells.**

*Proof.* The cross term E(s − μ_cell)(μ_cell − κ_cell) vanishes because μ_cell − κ_cell is constant on a cell and
s − μ_cell has mean zero on it. The second statement is the same decomposition over the cells of one codeword,
weighted by rows. ∎

So a composed system has two losses against free cells at the same F, and the ledger separates them:
*membership* (ϑ_ex of its cells against ϑ_ex of free cells: cells cut by a shared rule fit a parent less well) and
*key* (ϑ_het). If μ_cell − κ is uncorrelated with κ, Proposition 2.2 applies with ϑ′ = ϑ_key and
λ = (ϑ_key − ϑ_c)/(ϑ_ex(free) − ϑ_c); otherwise ϑ_key is replaced by the share explained by the best affine function
of κ, and the slope says how to shrink the key. Test S1 measures the ledger; the gate's measurement 3 already
separates the two losses in rows.

### 2.4 Memory: what an exact summary of a small cell knows about the answer

**Lemma 2.5** (the self-share). [proved, unrefereed: arithmetic]

(a) Let a cell hold b rows, one of them an answer whose score is ζ·σ_w above the mean of the other b − 1, whose
scores have standard deviation σ_w. Against the same statistics computed without the answer, the cell's exact mean
is higher by ζσ_w/b and its exact standard deviation is σ_w·√((1 − 1/b)(1 + ζ²/b)). So its key μ + ψσ is higher by

    σ_w·[ ζ/b + ψ·(√((1 − 1/b)(1 + ζ²/b)) − 1) ].

(b) The exact spread σ_cell(q) of a b-row cell is a function of q through Σ_cell = RᵀR/b, R the b × n matrix of the
cell's centred rows. Any stored datum from which σ_cell(q) can be computed for every q determines RᵀR, that is the
centred rows up to one orthogonal map of ℝᵇ: (b − 1)·n − (b − 1)(b − 2)/2 numbers when b ≤ n.

*Proof.* (a) Take the other rows' mean as origin. The mean of the b scores is ζσ_w/b. Their second moment is
((b − 1)σ_w² + ζ²σ_w²)/b, so their variance is σ_w²[(b − 1)/b + ζ²/b − ζ²/b²] = σ_w²(1 − 1/b)(1 + ζ²/b).
(b) q ↦ qᵀΣq determines the symmetric matrix Σ by polarisation; RᵀR determines R up to left multiplication by an
orthogonal matrix; a b × n matrix of rank b − 1 modulo that action has the stated number of parameters. ∎

At ζ = 4, ψ = 3 the boost (a) is 0.76·σ_w at b = 31, 0.21·σ_w at b = 125, 0.05·σ_w at b = 500 and 0.014·σ_w at
b = 2,000 [computed]. The spread of the cells' keys within a parent is of the order of σ_w itself (ϑ_F near 0.3),
so **at 31 rows the answer lifts its own cell's exact key by most of a standard deviation of the keys; at 2,000
rows by nothing.** By (b) this boost is not available to an index: a rank-16 sketch of Σ, which costs 4 B a row for
a 2,000-row cluster at n = 512, costs 264 B a row for a 31-row cell, and an exact Σ_cell is the cell.

*Toy* [model, `composed.py`]. Free cells; the same keys with the query's own ten answers removed from each cell's
mean and spread; rows to recall 0.9 and their ratio to the exact statistics:

| | S | G | P | PM |
|---|---|---|---|---|
| 125-row cells, exact mean alone | 1.06 | 1.06 | 1.02 | 1.04 |
| 125-row cells, mean and spread | 1.28 | 1.22 | 1.04 | 1.10 |
| 31-row cells, exact mean alone | 1.26 | 1.16 | 1.11 | 1.12 |
| 31-row cells, mean and spread | **2.42** | **1.70** | 1.23 | 1.24 |

On S and G, where a cell's spread has no structure of its own, the whole gain of the exact spread at 31 rows is
memory: with the answers left out the spread adds nothing to the mean. These toys built nothing in on this point,
but they are toys: real cells have spreads of their own (chapter 6, §6.23 measures 1.4 to 3.4 times from the exact
spread at 125 rows, where the lemma allows 0.2σ_w). **Prediction for the gate** (test S3): at b = 31 the leave-out
keys read at least 1.25 times the rows of the exact keys; at b ≥ 500 the two agree within 3%. If so, the prize
curve must be quoted with leave-out keys below about 125 rows, and the audit's 5.1 to 8.3 times at 64 cells "with
the exact spread" is not an attainable reference; the 2.5, 5.8 and 3.3 times of the borrowed `spread` key
(arithmetic on audit §2.4: 6.51/2.63, 2.49/0.43, 4.06/1.23) is, up to the exact mean's smaller share.

This is the referee's R2 (a partition fitted on the answers reads 31% fewer rows at 117 rows a cell in its model)
one step on: there the *partition* remembered the answer; here the *summary* does, and more strongly as b falls. A
composed key cannot remember: a codeword is fitted on N/(G·F) rows or more.

### 2.5 The price of structure in a Gaussian model is nil

**Proposition 2.6** (product cells lose nothing in the information bound). [proved, unrefereed; uses the referee's
Proposition W] In the setting of Proposition W (independent canonical coordinates, correlations ϱᵢ), let the
coordinates be split into S₁ and S₂ and let C = (C₁, C₂) with C_a a function of X_{S_a}. Then

    I(C; Q) = I(C₁; Q_{S₁}) + I(C₂; Q_{S₂}) ≤ W_{S₁}(H(C₁)) + W_{S₂}(H(C₂)) ≤ W(H(C₁) + H(C₂)),

and the last inequality is an equality exactly when the water-filling rates of W at total rate H(C₁) + H(C₂) sum
to H(C_a) on S_a.

*Proof.* (X_{S₁}, Q_{S₁}) is independent of (X_{S₂}, Q_{S₂}), so (C₁, Q_{S₁}) is independent of (C₂, Q_{S₂}) and the
mutual information of the pairs adds. Proposition W applies to each block. An allocation of rates on S₁ and one on
S₂ form an allocation on the whole at the summed rate, so the sum of the two maxima is at most the joint maximum,
with equality when the joint maximiser splits that way. ∎

So a system of K₁ × K₂ product cells can carry as much about the query as the bound allows K₁K₂ free cells, if the
halves are cut along the canonical coordinates with matched rates. For additive (residual) cells the corresponding
fact is that a Gaussian source is successively refinable: coding a coarse description and then the residual loses
no rate [cited, unchecked: Equitz and Cover 1991, from memory]. And even cells that are products of scalar
quantisers keep most of it: the sign of a coordinate carries 0.85 of the best one-bit description's information
about the query as ϱ → 0 (the ratio (ϱ²/π)/(3ϱ²/8)), 0.82 at ϱ = 0.8 and all of it as ϱ → 1 [computed for the two
limits; the middle value is the referee's, §7 of its report; no bound for every ϱ is claimed].

**The tool the brief proposed therefore prices nothing.** Theorem U and Proposition W bound what a partition can
know; in the pair model a structured partition can know as much. The price of structure is invisible to a Gaussian
model because in it every parent's residual has one law. On data the price is the ledger's two terms, and both are
measures of how far a parent's residual law is from its group's.

**Model 2.7** (the price as a ratio of dimensions). [model] If the residuals of one parent have quantisation
dimension k_c and the pooled residuals of the group that shares a codebook have k_g ≥ k_c, then F shared codewords
explain 1 − F^(−2/k_g) of the pooled residual energy where F free ones explain 1 − F^(−2/k_c) of a parent's, so

    λ ≈ (1 − F^(−2/k_g)) / (1 − F^(−2/k_c)).

At F = 64 and k_c = 20: λ = 1, 0.83, 0.67 and 0.50 for k_g = 20, 25, 32 and 45 [computed]. The two dimensions are
functions of the residual spectra the build already has: k_c from a parent's Σ_c and k_g from the group's Σ_R, each
in the query metric. That a group's basis serves all its clusters' residuals is the premise of LIMINAL's groups
(chapter 1, §1.3), so k_g/k_c is a number the index bets on already.

*Toy* [model, `composed.py`; 200,000 rows, n = 64, 100 parents, 400 queries, one seed; the corpora **bracket** the
question and do not answer it]. S: a 20-dimensional sphere with a private part. G: one Gaussian with spectrum
i^(−1.2). P: 100 components, each with its own random 8-dimensional subspace of ℝ⁶⁴: the worst case for sharing. PM:
the same with the subspaces inside one common 16-dimensional space. Codebooks shared by all parents (G = 1) or by
10 groups; 31-row cells; rows to recall 0.9 by the key alone, as a factor fewer than the parents' centre order:

| | S | G | P | PM |
|---|---|---|---|---|
| λ of the composed key, G = 1 / 10 | 0.79 / 0.84 | 0.85 / 0.89 | 0.58 / 0.75 | 0.50 / 0.78 |
| free cells, exact means | 3.84 | 3.26 | 7.31 | 7.06 |
| free cells, leave-out means | 3.06 | 2.81 | 6.61 | 6.27 |
| composed key, G = 1 / 10 | 2.73 / 2.98 | 2.33 / 2.50 | 1.66 / 2.48 | 3.48 / 3.15 |
| composed cells with their exact means, G = 1 / 10 | 3.28 / 3.41 | 3.42 / 3.45 | 2.42 / 2.32 | 3.35 / 3.24 |
| share of the free cells' log gain (leave-out) the composed key keeps, G = 10 | 0.98 | 0.89 | 0.48 | 0.62 |

Where parents share a residual law (S, G) a composed key reads within 3 to 12% of free cells with honest keys.
Where each parent has a private subspace (P) it keeps half the log gain, and at G = 10 the loss is in
*membership*, not in the key: the composed cells read no better with their exact means. A spread pooled per (group, codeword) added
nothing on any of the four, which says only that these corpora have no spread structure to share.

### 2.6 The conjecture on sub-centres as coded rows, decided

Chapter 6, Open, item 10: "A sub-centre stored as one more 20-byte coded row would not rank sub-centres, since the
code's error (sd 0.011 on BioCLIP-2) is as large as the spread of q·(s − m_c) on LAION text (rms 0.013)."

**Decision: false as a statement about ranking; true of that code at that scale, and only there.**

1. *The inference fails* [proved in model T: Proposition 2.2]. Error as large as spread is ρ_e ≈ 1, λ ≈ ½: the
   coded sub-centres are a level with half the sub-centres' share, and keep about half the log gain in rows (0.48
   in the model; 0.27 to 0.50 in the toys of §2.2). At the conjecture's own figures, ρ_e = (0.011/0.013)² = 0.72,
   λ = 0.58.
2. *The premise is about one scale* [model]. The 0.011 is a row's error; a row's residual is about twice as long as
   a cell's offset (proposal 04, §2.4). The deterministic levels code a row relative to an item scale η (chapter 1,
   §1.6), so an offset coded as an item of its own, at its own scale, has an error smaller in proportion to its
   length, and ρ_e falls by about the ratio of the energies, to 0.2 to 0.3 (λ ≈ 0.8) if the offset's spectrum is
   no flatter than a residual's. I have not checked this against the coder; test S4 (b) does.
3. *Bits are not the constraint* [model: Corollary 2.3]. 20 to 50 bits matched to the offsets give λ of 0.75 to
   0.97 at 20 effective dimensions; 160 bits are three to eight times that.
4. *Cost is not the constraint either* [proved: Proposition 1.2]. A coded sub-centre read as a row has c_key = 1,
   so it pays for any cell of more than 1/(1 − s) ≈ 2 rows, and at 31 rows it adds 3% to the rows of an opened
   parent and 0.6 B a row of storage.
5. *But it is dominated* [model]. Where a composed key keeps λ ≥ 0.6 it costs 2 B to form and nothing to store, and
   a coded sub-centre is needed only as a correction where sharing fails.

So item 10 should be restated: *a sub-centre coded at a row's scale with ρ_e near 1 ranks half as well as an exact
one*; and proposal 04's "if that conjecture holds, Direction 2 is closed for the approximate mode" does not follow
even where the conjecture's premise holds.

---

## 3. The positional budget, and the object that respects it

### 3.1 The collision, stated

Proposition 2.1 of proposal 04: an arrangement of a cluster's n_c rows is a shared summary of at most log₂(n_c!)
bits, 9.5 bits a row at 2,000 rows. A label among F cells is log₂ F bits of it, 6 bits at F = 64. To make those 6
bits usable, free cells store n bytes a cell: 8n/b = 132 bits a row at n = 512 and b = 31, twenty times the label
they explain and more than a row's own first level. That is the collision, and it is the same fact as Proposition
1.2: the label is cheap, the *map from label to key* is dear.

The map is dear only when it is free. If the cell of a row is a function of the row and of a rule fixed for a
whole group, the label is a **code of the row** (the first stage of a residual quantiser), the arrangement stores
it in position, and the map from label to key is the codebook: G·F·k̃ bytes for the whole index, whatever N. The
budget is not evaded. It is spent exactly: log₂ F bits a row, in position, and no byte elsewhere.

This also says why **the leaves tied**. Proposal 04 reads the tie as "a leaf and a smaller cluster buy the same
label bits and differ only in who pays": flat clusters pay n bytes for every centre every query, leaves n bytes for
every centre of an opened parent. Both pay n bytes a key. In Model 1.1 at ROW = 50, leaves of 2,000 rows in
8,000-row parents at 9.65M rows come out at 0.84 of plain 2,000-row clusters [computed from `cost.py`'s
functions], and the study measured a tie on text queries and 1.11 on image queries at recall 0.99: **the model is
optimistic by about a fifth about a stored level**, for reasons outside it (layout; the per-cluster overhead of
more opened parents). I carry that discount to §4.4.

### 3.2 The object

**Definition 3.2** (residual-prefix cells). For each group g fix stage codebooks W¹_g of F₁ words and, optionally,
W²_g of F₂ words (or one W²_{g,j} per first word: a residual tree), each word a vector in the top k̃ coordinates of
the group's basis. A row x of parent c in g, with residual r = x − m_c, has the **prefix** j₁ = the nearest word of
W¹_g to r and j₂ = the nearest word of W² to r − w_{j₁}. The rows of a parent are stored in lexicographic order of
prefix, and the parent stores the F₁F₂ + 1 positions where the prefix changes. For a query, T^a = W^a·(V_gᵀq) is
computed once per group touched and stage, and

    key(c, j₁) = μ_c + T¹[j₁],        key(c, j₁, j₂) = μ_c + T¹[j₁] + T²[j₂],

each shrunk as Proposition 2.2 says and with a spread term if one is available (§4.2). A **cell** is the run of
rows of one full prefix; a **node** (c, j₁) is the run of its F₂ cells. The rows' own levels code what the prefix
leaves, r − w_{j₁} − w_{j₂}.

A node's key is one table entry and an add, and a node whose key fails is skipped with its F₂ cells and all their
rows untouched: this is "a subtree pruned by one lookup". Nothing is stored per cell but a 2-byte position.

**Relation to LIMINAL's levels.** A deterministic level is a nested per-coordinate code in the group's coordinates,
scored by adding 16-entry table lookups over blocks of 32 rows (chapter 1). The prefix is the same kind of object
one level up: a code in the group's coordinates scored from a per-query table. It differs in three ways. It is a
vector code (F words in k̃ dimensions), not a per-coordinate one, which is what makes 6 bits explain a share of
0.3 of a parent's variance where 128 per-coordinate bits explain 0.72 to 0.84 (audit §2.5). It is stored in
position, not in bytes. And it is read once per cell, not once per row: at b = 32 a cell is one block of the
row kernel, and the prefix costs 2 B per block against the block's 592 B. For the exact modes the prefix is at most
Proposition 2.1 of proposal 04's 9.5 bits a row of side information, a factor 0.73 on the certified floor at best,
and I claim nothing for them.

### 3.3 Is it inside the tree model?

**Proposition 3.3** (the leaf floor applies to residual-prefix cells). [proved, unrefereed, in model T: an
application of Proposition 2.2] Model the parents' values, the cells' offsets and the rows as the last three levels
of model T, and let a reader of whole cells know every parent's value and every composed key, with the key error
independent of the offsets as in §2.2. Then E[rows read] ≥ B_leaf(r; ϑ_key) at recall r, with
ϑ_key = ϑ_c + λ(ϑ_ex − ϑ_c) ≤ ϑ_ex.

*Proof.* Take ϑ_f = ϑ_ex in §2.2 and let the composed offset q·w_j play λY_c: under the stated independence it
is the regression of the cell's offset on what the reader sees, the unexplained part has variance
ϑ_het = (1 − λ)(ϑ_ex − ϑ_c) by Identity 2.4, and Proposition 2.2 gives the floor at ϑ_c + λ(ϑ_ex − ϑ_c). ∎

So the object is *inside* model T, and more firmly than free cells are. Three hypotheses of Theorem 6.20.2 can
fail on data, and for each the composed system is on the side of the model:

- (H1) *The internal values are independent of the leaves' increments.* False for an exact mean or spread of a
  small cell (Lemma 2.5); true for a composed key, which no single row moves.
- (H2) *Equal variance within the nodes of a level.* False on data: a cell's own spread is worth 1.4 to 3.4 times
  at 125 rows [measured, §6.23]. A reader that knows each cell's spread is outside the theorem, and below its
  floor. But by Lemma 2.5 (b) a small cell's own spread cannot be stored, so the composed reader has at most a
  spread shared by many cells, which is a function of 𝒢 and leaves it inside.
- (H3) *Normal increments.* The within-cluster tail is close to exponential (§6.9). This moves the floor for free
  and composed cells alike, in a direction I cannot sign without the gate (test S7).

**So the leaf floor binds composed cells, as a statement of the model.** It did not obviously bind the measured
prize curves, which used exact statistics. On data the floor's *level* is wrong where the model's is: on yahoo the
parents themselves read 0.52 to 0.62 of B_leaf (the audit's "the data are easier than the model on yahoo";
confirmed by the gate, §7). What I use below is the *ratio* of the floor between cell sizes.

### 3.4 What the floor allows at realistic parameters

With the profile ϑ(K) = 1 − K^(−2/k_q) that fits the three corpora (proposal 02, §2.2: k_q = 22.4 to 22.7 for yahoo
and LAION text, 30.7 for glove), N = 10⁶, k = 10, recall 0.9 [computed, `floors.py`, parts B and C]:

| rows a cell | ϑ (k_q = 22.5) | B_leaf | fewer than 2,000-row cells | ϑ (k_q = 30.7) | B_leaf | fewer |
|---|---|---|---|---|---|---|
| 8,000 | 0.349 | 54,717 | 0.49 | 0.270 | 110,544 | 0.57 |
| 2,000 | 0.424 | 26,706 | 1 | 0.333 | 63,354 | 1 |
| 500 | 0.491 | 13,636 | 2.0 | 0.391 | 37,067 | 1.7 |
| 125 | 0.550 | 7,295 | 3.7 | 0.443 | 22,193 | 2.9 |
| 31 | 0.603 | 4,076 | 6.6 | 0.492 | 13,586 | 4.7 |
| 8 | 0.648 | 2,418 | 11.0 | 0.534 | 8,640 | 7.3 |

These are for free cells with exact means and no memory. The floor for the k best is 1.05 to 1.9 times B_leaf at
these shapes (chapter 6, §6.20) at both ends of a ratio, so the ratios stand to about 1.3. A composed key that
keeps λ of the share keeps λ of the log gain (§2.2): at λ = 0.6 to 0.85 the 31-row figures become **3.1 to 5.0
(k_q = 22.5) and 2.5 to 3.7 (k_q = 30.7)**, and the 125-row figures 2.2 to 3.0 and 1.9 to 2.5. Against the
clairvoyant factor of 21 to 36, a static router of 31-row cells is capped a factor 4 to 14 short of it in this
model, and chapter 6, §6.19 found the model optimistic by 1.5 to 4 one level below the clusters.

Measured factors to compare with. The borrowed-spread ones of the audit, 2.5, 5.8 and 3.3 at 31 rows and 2.3, 3.6
and 2.1 at 125 (glove, yahoo, LAION text; 100 queries), are all below the model's free-cell figures (4.7 for
glove, 6.6 for the other two). The gate's first table (yahoo, 677,305 rows, one seed, 1,000 queries, centre order
with exact means) gives 3.3 at 125 rows and 6.7 at 31 at recall 0.9, where the floor's ratio at yahoo's N and
k_q = 22.7 is 3.6 and 6.3, and 2.7 and 5.2 at recall 0.95, where it is 3.4 and 5.9 [measured by the gate; ratios
computed with `floors.py`]. So for the centre order the model's ratio is within 1.3 of the one corpus measured.
With the exact spread the gate's factor is 14, twice the model's; §2.4 and test S3 are about that factor.

---

## 4. Recommendation: residual-prefix cells, gated on three measurements

### 4.1 What is stored

- Parents: today's clusters, centres as today (0.26 to 0.5 B a row at n = 512 at 1,000 to 2,000 rows). Their size
  is set by the bill: 1,000 to 2,000 rows if opening a parent is cheap, today's 8,000 if it costs 300 row reads
  (§4.4), in which case the prefix needs two stages (F = 64 to 256). From about 10⁷ rows, one stored level of
  centres above them (chapter 6, §6.19).
- Per group: W¹ (and W²), int8 in the top k̃ = 32 coordinates of the group's basis. At F₁ = 64 that is 2 KB a
  group and stage; 0.13 MB at G = 64. It does not grow with N at a fixed number of groups, and grows as N/(κn²)
  under the group rule (§6.24): at most 2 KB per n²/2 rows, 0.016 B a row at n = 512.
- Per parent: F + 1 positions of 2 B: 0.064 B a row at b₀ = 2,000 and F = 64.
- Per (group, word), if test S2 (c) passes: a rank-16 sketch of the pooled within-cell covariance in the same k̃
  coordinates, 0.5 KB a word.
- The rows of a parent in prefix order, cells padded or balanced to whole blocks of 32 rows. The levels code the
  residual after the prefix; whether to re-code is a second decision and not needed for the approximate mode.

### 4.2 What a query does

Score the parents as today. For each group it touches, form T = W·(V_gᵀq)[1..k̃], F·k̃ multiply-adds on a product
the group's opening has already made. When the order reaches a parent, apply chapter 6's expansion rule
(Theorem 6.21.2) with the expansion cost o_g = F·c_key: a parent with fewer visible rows than about 2F bytes'
worth is read whole (Corollary 6.21.3). Otherwise form its F keys, λ-shrunk, with the spread
σ_{g,j}(q) if stored and else the parent's σ_c scaled by √(1 − ϑ_F), and put its cells into the same order and the
same stop as parents. A cell read is a run of whole blocks.

### 4.3 What it costs

Routing: today's centre scan, plus at most 4 centres' worth per group touched, plus 2 B per cell keyed. In the
toys' terms a parent's 64 keys cost 128 B against the 37,000 B of the parent read whole. Storage: under 0.1 B a row
beyond today's. Build: one k-means of F words on a sample of each group's residuals, and one sort per parent.

### 4.4 What it should give

**Proposition 4.1** (the exponent with composed cells). [proved, unrefereed, as calculus on Model 1.1 with the law
of §6.11] Let cells of a fixed size b inside parents of b₀ rows read C·b^(uκ_g)·b₀^(u(1−κ_g))·N^v rows, that is, keep
a share κ_g of the log gain that the law gives free cells of size b over cells of size b₀, and let routing cost
(n/ROW)·N/b₀ with cell keys free. Then the best b₀ ∝ N^((1−v)/(1+u′)) and the cost grows as

    N^((v + u′)/(1 + u′)),        u′ = u(1 − κ_g).

κ_g = 0 is the best flat rule, (u + v)/(1 + u); κ_g = 1 is the fixed-cell-size exponent v.

*Proof.* Minimise a·N/b₀ + c·b₀^(u′)·N^v over b₀: a·N/b₀ = u′·c·b₀^(u′)·N^v, so b₀^(1+u′) ∝ N^(1−v), and both terms
are of order N·N^(−(1−v)/(1+u′)). ∎

With §6.11's fits at recall 0.95 and κ_g = 0.6: 0.59 against 0.66 (glove), 0.43 against 0.56 (yahoo), 0.50 against
0.60 (LAION text); with κ_g = 0.4: 0.61, 0.48 and 0.54. `cost.py` reproduces these to 0.02 up to the N where
parents reach its cap of 8,000 rows.

**Predicted bill** [model: the measured law of §6.11 at recall 0.95 carried to 31-row cells and to 10⁹ rows;
ROW = 50; 31-row cells in parents of at most 8,000 rows; 5 parents opened per parent's worth of rows the flat order
reads, the gate's count (§7); `cost_50.out`, `cost_50_nomid.out`]. MB of centre-equivalent bytes per query; each
composed entry is with / without a stored level above the parents:

| LAION text | today's rule | best flat (rows a cell) | composed, κ_g = 0.6 | composed, κ_g = 0.4 | gain over best flat |
|---|---|---|---|---|---|
| 10⁶ | 3.09 | 2.33 (590) | 0.79 / 1.07 | 0.99 / 1.45 | 1.6 to 2.9 |
| 10⁷ | 15.3 | 9.37 (1,668) | 2.51 / 3.40 | 3.44 / 5.01 | 1.9 to 3.7 |
| 10⁸ | 42.5 | 37.6 (3,968) | 7.99 / 12.9 | 11.9 / 17.8 | 2.1 to 4.7 |
| 10⁹ | 153 | 151 (9,438) | 29.1 / 80.0 | 41.7 / 92.0 | 1.6 to 5.2 |

On yahoo's fit the last column reads 1.7 to 3.3 at 10⁶ and 2.0 to 4.4 at 10⁷; on glove's, where n = 100 makes a
centre cost only two rows, 1.2 to 1.6 and 1.4 to 2.0. Without a stored level the advantage fades at 10⁹, where the
parents' scan is again the bill. Raising the parents opened from 1.7 to 5 moved no entry by more than 3%: a key at
2 B is cheap enough that the count of keys does not matter, which is the point of the construction.

**The same bill with the cost of opening a parent** [model; `cost_50_open300.out`, `cost_50_open16.out`;
c_open from the gate's harness on glove, applied to all three fits, which is a liberty]. Gain of composed 31-row
cells (κ_g = 0.6, a stored level above the parents) over the best flat size, each with its own best parent size:

| | c_open = 0 (the table above) | c_open = 16 rows (direct read) | c_open = 300 rows (index path) |
|---|---|---|---|
| glove, 10⁶ / 10⁷ | 1.6 / 2.0 | 1.2 / 1.6 | 1.07 / 1.18 |
| yahoo, 10⁶ / 10⁷ | 3.4 / 4.4 | 2.8 / 4.0 | 1.14 / 1.96 |
| LAION text, 10⁶ / 10⁷ | 2.9 / 3.7 | 2.4 / 3.4 | 1.20 / 1.77 |

At c_open = 300 the best parents are 8,000 rows (the model's cap) and the best flat cells grow to 500 to 2,000
rows: **the opening cost, not routing, is then what keeps cells large, and what small cells inside a parent are
for is to make a large parent cheap to read.** The model charges 5 opened parents per parent's worth of rows; a
reader that priced openings would open fewer and read more, so the last column is somewhat pessimistic. Directly
from the gate's yahoo counts and glove's constants [arithmetic across two corpora]: flat 2,000-row clusters cost
17 + 53 + 358 = 428 µs (centres, 6.5 openings, 13,271 rows), 31-row cells in 24 parents 17 + 194 + 27 = 238 µs,
125-row cells in 16 parents 17 + 130 + 79 = 226 µs: a gain of 1.8 to 1.9 with 55 to 80% of what remains spent on
opening parents, and about 7 times if a parent opened at the direct path's price.

*Which κ_g.* The law carried to 31 rows promises free cells 64^u = 7 to 18 times at recall 0.9. The audit's
borrowed-spread factors are 2.5 to 5.8, which is κ_g = 0.46 to 0.61 on the law before anything is composed; the
gate's centre order on yahoo is 6.7, κ_g = 0.66. So κ_g = 0.6 is "free cells as measured, composed at no loss" and
κ_g = 0.4 is "composed keeping about two thirds of their log gain". The toys' range for that share is 0.5 to 1.

*How far to trust it.* Three discounts, all in one direction. Without c_open the bill overstates what smaller
cells save in time by 1.3 to 1.8 at the one size where it can be checked (§1). The stored level is optimistic by a fifth (§3.1). And
the measured free-cell factors carry the exact mean's memory, 1.1 to 1.26 in the toys. **My prediction, to be held
against a build: 2 to 4 times fewer rows than 2,000-row parents at recall 0.9 to 0.95 at 10⁶ rows on yahoo and
LAION, 1.5 to 2.2 on glove; 1.1 to 2 times in time over the best flat size at 10⁶ to 10⁷ where n ≥ 384 with
today's cost of opening a cluster, 2 to 4 if that cost came down to a direct read's, and little on glove either
way; an exponent in N 0.05 to 0.13 below the best flat rule's.** At recall 0.99 I predict less: the law's u
falls to 0.29 to 0.47 there, and the read is governed by isolated answers (gate A, 23:05), which no cell key finds.

For scale, the one published system of this kind reports that with 64 composed sub-cells a region (about 15 rows
a sub-cell at 10⁹ rows and 2²⁰ regions) "the search process could filter out up to half of the subregions without
accuracy loss" [cited: Baranchuk et al., §3.2 and §4]: a factor 2 in rows, with sub-centres that are points on the
segments to 64 neighbouring centres and one learnt scalar a region, and no spread.

### 4.5 The exact modes and filtered queries

- *Guarantees.* Nothing in a certificate changes: a row's interval is computed from its own key and levels, and
  the order of rows in a cluster is not an input to soundness. If the levels are re-coded after the prefix, each
  row's reference point becomes m_c + w_{j₁} + w_{j₂} and the certificates of chapter 1 hold with that point, which
  is a change to the build to be refereed like any other.
- *Cost.* The sorted range (chapter 1, §1.7) needs the rows of a cluster in key order. Prefix-major order turns
  one range into F; chapter 6, §6.23 measured 2 to 17% on exact queries for that layout and the leaves study 5 to
  11%. The band-major arrangement of proposal 04 (key bands outermost, cells inside a band) is the candidate
  remedy and is untested. Until it is tested, **the cost to the exact modes is the leaves study's 5 to 11%**, and
  it is the main argument against building.
- *Filters.* Cells are implicit, so an unexpanded parent costs nothing extra. Under a random 1% set a parent holds
  about 20 visible rows and Corollary 6.21.3 says read it whole; the construction then does nothing, and the centre
  scan remains the cost (§6.11). Under 25% sets cells hold 8 visible rows at b = 32 and the rule expands. Under
  region or correlated sets the keys are of all rows, not of visible ones, and the errors chapter 6 found for
  whole-cluster centres (3 to 5 times in rows) recur one level down; I expect no gain there.

### 4.6 Failure modes, most likely first

1. *Parents' residual laws differ* (S1 (a) fails). Then λ is low because membership is poor, more groups are the
   only remedy, and at one group per parent the construction is the leaves again.
2. *The cost of opening a parent.* On yahoo the reader opens 24 to 35 parents to read 30 to 40 rows in each (§7).
   A cluster's level tables are built at its own step (chapter 1, §1.6), and the gate's harness puts opening one
   at about 300 row reads on the index path and 16 read directly (glove). I wrote this item as a guess ("if it is
   30 rows the read doubles") before that figure was in; at 300 it is the largest term of the bill (§4.4). It
   favours 125-row cells in few, large parents, a reader that prices an opening (Theorem 6.21.2 with o_g = c_open
   + F·c_key), and above all a cheaper opening: tables shared by a group, or a prefix-keyed pass that reads a
   cell's block before the parent's tables exist.
3. *The prize was memory* (S3 fails its bar). Then the honest prize at 31 rows is the borrowed-spread one or less,
   and after composing, 125-row cells at a factor 1.7 to 2.5 may be all there is.
4. *The spread is not shareable* (S2 (c) fails). The exact spread was worth 1.4 to 3.4 times at 125 rows on data;
   whatever part of that is real and private to a cell is lost.
5. *Time is not bytes.* Short runs, and the stop, which is tuned to clusters. Sub-clusters gained 0.65 to 0.82 in
   time, not their 2 to 3.6 in rows, and the bill here is optimistic by 1.3 to 1.8 against the leaves study (§1).
6. *The exact modes pay 5 to 11%* and no arrangement avoids it.
7. *High recall.* At 0.99 the isolated answers set the read.

### 4.7 If the gate says no: what is then proved

If S1 (a) fails at every G, the following negative holds for the class "cells inside stored parents whose keys are
table entries shared by a group": by Identity 2.4 and Proposition 2.2 the class reads at least
B_leaf(r; ϑ_c + λ(ϑ_ex − ϑ_c)) rows in the model with the measured λ, and with λ < 0.4 that is under 1.8 times fewer
rows than the parents at 31 rows on the measured profiles. Together with Proposition 1.2 (stored centres cannot go
below 40 to 170 rows a cell) that closes cells of tens of rows for the approximate mode, and the lever that
remains is the row's own first level. I do not have, and do not expect, an unconditional impossibility: Proposition
2.1 shows the obstacle is not information.

---

## 5. Tests

`08-small-cells-TESTS.md` holds nine tests with bars fixed before any small-cells measurement was seen, and a
tenth added after the first. In brief,
cheapest first:

| Test | Decides | Bar |
|---|---|---|
| S1 the ledger | Identity 2.4; whether sharing works | λ ≥ 0.6 at b = 31, G = G_lim, on two of three corpora; below 0.4 closes composed keys |
| S3 leave-out keys | Lemma 2.5; whether the prize curve is memory | leave-out rows > 1.25 × exact at b = 31 ⇒ quote the prize with leave-out keys |
| S4 noise and codes | Proposition 2.2; chapter 6's item 10 | at ρ_e = 1 at least 0.35 of the log gain kept; some code of ≤ 128 bits with ρ_e ≤ 0.25 |
| S2 composed key with a spread | the construction | ≤ 0.5 of the parents' rows at recall 0.9 on two of three; kill above 0.7 |
| S5 routing counts | (M3), (M4) | keys formed ≤ 0.25 × rows read; parents opened ≤ 2 × flat. **Both already failed on yahoo at 31 rows; at 125 the first holds and the second fails (§7)** |
| S6 depth | whether a subtree can be pruned | 8 × 8 within 1.2 of 64 |
| S7 the leaf floor on data | §3.3, §3.4 | measured rows within [0.7, 4] × B_leaf(ϑ_ex). **Lower bar already failed on yahoo, at the parents too (§7)**; the ratio between sizes is within 1.3 |
| S10 the cost of opening a parent (added after the gate's first table) | §4.6 item 2 | a parent's set-up in row reads under a quarter of the rows read per opened parent. **The harness's glove constants already answer it: 300 rows on the index path (failed at both sizes), 16 read directly (met at 125 rows, not at 31)** |
| S8 nested N | Proposition 4.1 | the gain does not shrink by more than 15% over a 16-fold N |
| S9 the bill | whether to ask for a build | ≤ 0.6 of the best flat size's bytes at 10⁶ |

**Where the gate corrected this proposal.** See §7.

---

## 6. Known against new

| Statement | Standing |
|---|---|
| Composed sub-centres with no stored description, rows grouped contiguously, sub-cells pruned by a key from precomputed products | **Known**: Baranchuk, Babenko and Malkov 2018 ("grouping" and "pruning"; read). Their sub-centres are c + α(s_l − c) on the segments to neighbouring centres; a residual codebook in a group's basis is a different choice of shared part, not a new idea |
| K₁ × K₂ cells from K₁ + K₂ codewords, additive or product; best-first enumeration by an additive score | **Known**: the inverted multi-index and its multi-sequence algorithm (Babenko and Lempitsky 2012) [cited, unchecked]; NO-IMI and GNO-IMI, centres as sums of two codewords (Babenko and Lempitsky 2016) [cited, unchecked: a search summary]; Faiss's residual coarse quantiser, whose wiki says "compared to a flat coarse quantizer, the accuracy is a bit lower" and that it is noticeably more accurate than the multi-index at 128² centres [cited: through a summary of the page]. On DEEP1B a multi-index of 2²⁸ cells quantises worse than 2¹⁸ free cells (average distance 0.321 against 0.315) [cited: Baranchuk et al., Table 2, read]: a measured price of product structure on deep descriptors of ten bits in twenty-eight |
| Tens of rows a cell with routing that does scale | **Known, and the opposite design**: SPANN keeps a full vector in memory for 10 to 16% of the rows as posting-list heads, routes by a tree-and-graph index over them, caps a list at 12 KB or 48 KB, copies boundary rows into up to 8 lists, and finds no gain beyond 16% (read). It pays n bytes a cell because its rows are on disk; LIMINAL's rows are the cost |
| Tree-structured and residual vector quantisation; successive refinability | classical [cited, unchecked] |
| Time–space trade-offs for near neighbours (Andoni, Laarhoven, Razenshteyn and Waingarten 2017) | [cited, unchecked: title, venue and the left side of the trade-off confirmed by search; the statement not read]. A partition with each row stored once is the near-linear-space end of that trade-off; SPANN's copies move along it. I use no result from it |
| Model 1.1, Proposition 1.2, Proposition 1.3 | 1.2 is Corollary 6.21.3 with costs; 1.3 is proposal 02's. The calibration ROW ≈ 50 from the leaves study's two figures is **new**, and a computation |
| Proposition 2.1 (address floor) | a two-line corollary of the referee's Theorem U. **New here** only as the observation that the floor on routing information is the address |
| Proposition 2.2 (a noisy key is a level of share ϑ_c + λ(ϑ_f − ϑ_c)) | **New in these notes**; in substance the normal regression lemma inside Theorem 6.20.2's proof, extended to readers of whole cells. Routine |
| Corollary 2.3, and its identity with chapter 2's water level | rate–distortion theory; the observation that the mean-square routing floor and Theorem 2.3.6 share a water level, with ratio chapter 6's ρ_{g,ℓ}, is **new here** and elementary |
| Identity 2.4 | analysis of variance. The reading "heterogeneity = between-parent variance of same-codeword offsets" is the definition made usable |
| Lemma 2.5 (memory in a small cell's exact statistics) | arithmetic; **new as a caution** on the prize curve. Related to the referee's R2 |
| Proposition 2.6 (no price of structure in the Gaussian bound) | a corollary of Proposition W; **new here**, and negative for the tool the brief proposed |
| Model 2.7 | a guess with a formula; its test is S1 |
| The decision on chapter 6's item 10 | **new**: the inference from "error equals spread" to "cannot rank" is refuted in the model; the gate's S4 decides it on data |
| Definition 3.2 as a level of LIMINAL (prefix in the group's basis, one block a cell, the expansion rule as its controller) | a placement of a known construction. Proposition 3.3 and §3.4's cap are **new computations** on chapter 6's theorem |
| Proposition 4.1 | calculus; **new here** |

Nothing here is a publishable theorem. What would be worth writing up, if the gate confirms it, is empirical:
that the exact-spread prize of small cells is memory (Lemma 2.5 with S3), and a measured λ for group-shared
residual codebooks on modern embeddings.

---

## 7. Corrections from the gate

`gates/small-cells/RESULTS.md` appeared at 00:07 UTC on 25 November with one table: yahoo (677,305 × 384, item
queries held out), seed 0, nested cells from 1,000 to 31 rows, the idealised reader with exact means and spreads
[measured by the gate; one seed; `analyse_m1.py`, `out/tables_m1.md`]. Nothing on composed centres, on glove or on
LAION had been measured when this was written. The table changed four things here and confirmed one; the gate's notebook then changed a fifth (item 6), the most
important. The composed arms and tests S1 to S4 were running and had reported nothing when I stopped at 00:35.

1. **Parents opened: my 1.7 was wrong by a factor 3** (corrected in `cost.py` and §4.4). To read 31 cells of 31
   rows at recall 0.9 the gate's readers open 24 parents (best P) or about 35 (lazy), where the flat order reads
   6.5 parents; I had taken "up to 1.7" from chapter 6, §6.23, which was for 16 cells a parent. So at 31-row cells
   1.5 to 2.3 keys are formed for every row read (1,537 to 2,214 keys for 961 to 1,004 rows), and 0.09 to 0.23 at
   125 rows. Consequences: (a) Proposition 1.2 is far harsher on stored sub-centres than I wrote, since s = 0.02;
   (b) the bill moves by under 3%, because a 2 B key is cheap; (c) **bars S5 (a) and (b), fixed before the table
   was seen, are already failed on yahoo at 31 rows** (1.5 to 2.3 keys a row against a bar of 0.25; 3.7 to 5.3
   times the flat order's parents against a bar of 2). At 125 rows (a) holds (0.09 to 0.23) and (b) fails (16 to 40
   parents). I leave the bars as fixed. By the rule
   written with them the cell size is 125 rows unless a parent's cells can be pruned by stage (S6); (d) a new
   failure mode, §4.6 item 2: a parent is opened to read 30 to 40 of its rows, so any cost per opened parent of the
   order of tens of rows is as large as the read.
2. **After small cells the parents' scan is the bill.** On yahoo 339 centres are 130 KB; the 951 to 2,368 rows of
   31-row cells are 18 to 44 KB at 18.5 B and 48 to 118 KB at ROW = 50. So whatever cells do, the whole query on
   this corpus falls by at most (130 + 664)/(130 + 48) = 4.5 times (exact spread) or 3.2 times (centre order) at
   ROW = 50 [arithmetic on the gate's counts]. The bill of §4.4 has this in it (its best parents are larger than
   2,000 rows from 10⁷), but I had not seen how soon it bites: at 0.68M rows and n = 384 already.
3. **The centre-order prize matches the model's ratio** (§3.4): 6.7 at 31 rows against 6.3, 3.3 at 125 against 3.6,
   at recall 0.9; 5.2 and 2.7 against 5.9 and 3.4 at 0.95. This is the one confirmation, on one corpus and one
   seed, with a profile fitted to the same corpus's shares by another instrument and nothing fitted to rows.
4. **The floor's level is not a floor on yahoo** (§3.3, reworded). The parents read 0.52 (μ + ψσ) to 0.62 (μ) of
   B_leaf at yahoo's size, and 31-row cells 0.24 and 0.59. Test S7's lower bar, written for levels, is therefore
   failed on yahoo at every size, the parents included; one corpus of the two it needs. I had written §3 as if the
   level bound; only the ratio is used now.
5. **"The spread matters more, not less, as cells shrink"** (the gate's reading): μ over μ + ψσ is 1.19, 1.28, 1.37,
   1.52, 1.72, 2.12 and 2.49 at 2,000, 1,000, 500, 250, 125, 62 and 31 rows at recall 0.9 [arithmetic on the gate's
   table]. Lemma 2.5 (a) gives the boost of an answer's own cell as 0.014, 0.03, 0.05, 0.10, 0.21, 0.40 and 0.76 of
   a within-cell standard deviation at those sizes. The shape is what memory predicts, and in toys S and G memory
   alone produced 1.2 at 125 rows and 1.9 at 31 on S (1.4 and 1.6 on G). But a real private spread would give the same shape, since small
   cells differ more. **This is not yet evidence for or against Lemma 2.5's reading; S3 is the measurement, and it
   should run before any composed arm is read with exact spreads.** Until then the 14 times at 31 rows is not a
   figure to plan with, and the 6.7 times is.

6. **Opening a parent costs about 300 row reads** (gate notebook, 00:05, harness constants on glove: a row read
   0.022 to 0.031 µs, a cluster opened on the index path 8.1 µs, a cluster read directly 0.44 µs, a cluster's σ
   0.58 µs; a centre 0.014 to 0.51 µs out of cache at n = 100 to 512 and 0.007 to 0.028 µs in cache) [measured by
   the gate's harness; one corpus, n = 100, a contended core]. This is the largest correction. My Model 1.1 had no
   such term, my item 2 of §4.6 guessed 30 rows, and my answer to "which obstacle binds" named the leaf floor. In
   rows it is the leaf floor. In time, with today's index path, it is the opening of parents: §1, §4.4 and the
   answer at the head were rewritten for it, and `cost.py` takes c_open as a fourth argument. It explains a little
   of the bill's failure against the leaves study (§1), and it is one reason flat small clusters stopped paying
   near 1,000 rows there. The centre constants bracket my ROW ≈ 50 (a centre at n = 512 is 1 to 18 row reads by them, 10 by mine).

Two things I took from the gate's plan: its measurement 3 already separates membership from key precision (so S1
adds only the variance ledger and S2 the spread), and it reads composed cells with no spread, which is the right
default given item 5.

From gate A (glove and yahoo at 1,000 to 8,000 rows, read before writing) I took three corrections to the model I
began with:

- The clairvoyant rows are nearly proportional to the cell size (glove at recall 0.9: 6,731, 11,292, 19,389 and
  33,051 rows at 1,000 to 8,000 rows a cluster, in 3.8 to 5.5 clusters; yahoo in the small-cells gate: 232 rows in
  6.3 cells at 31 rows against 6,661 in 3.3 at 2,000), so the clairvoyant "prize" of small cells is the cell size
  itself and carries no information about routing. I had begun by treating 21 to 36 as a ceiling to take a share
  of.
- Sixteen exact sub-centres a cluster improved the *order of whole clusters* by only 0.71 to 0.97. That is not
  evidence against cells: a sub-centre's worth is in reading its cell and not its siblings, which that arm did not
  do. But it does bound what finer keys add to the parents' order, and I assume no gain there.
- Answers are isolated: 63 to 86% of one half of a query's answers share a cluster with any of the other half.
  This is why I predict less at recall 0.99 (§4.4) and why best-first enumeration from found answers is not in
  the recommendation.

---

## Symbols

| Symbol | Meaning |
|---|---|
| b, b₀, F | rows in a cell; rows in a parent (a cluster with a stored centre); F = b₀/b cells a parent |
| K₀ | the number of parents, N/b₀ |
| ROW | the cost of one row read, in bytes of a centre scored: 18.5 in bytes, about 50 in time (§1) |
| c_key, c_open, R_fix | the cost of forming one cell key and of opening one parent, in row reads; what a query computes once |
| W_g, w_j, T | a group's residual codebook, its words, and the per-query table W·(V_gᵀq) |
| k̃ | the coordinates of a codeword in the group's basis (32 in the examples) |
| S_c, Y_c, E_c, Â_c | a cell's offset, its noisy observation, the noise, and the shrunk key (§2.2) |
| ρ_e, λ | the key's error variance over the offset's variance; λ = 1/(1 + ρ_e), the share of the cells' share kept |
| ℓ | the multiplier in the knapsack step of Proposition 2.2 (chapter 6 writes λ) |
| ϑ_c, ϑ_ex, ϑ_key, ϑ_het, ϑ_F | shares of score variance: the parents'; the cells' with exact means; a key's; the heterogeneity; the cells' share of a parent's within variance |
| κ_g | the share of the free cells' log gain in rows that a composed system keeps (§4.4) |
| k_q, k_c, k_g | quantisation dimensions: of a corpus (proposal 02's n_quant), of one parent's residuals, of a group's pooled residuals |
| ζ, ψ, σ_w | an answer's height above its cell's other rows in their standard deviations; the spread multiplier; that standard deviation (Lemma 2.5) |
| u, v, u′ | the exponents of §6.11's law; u′ = u(1 − κ_g) |

## Scripts

All under `theory/program/less-work/toys/p08/`, run as
`taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 <script>`; numpy and scipy; under 1 GB.

- `floors.py` → `floors.out`: B_leaf and the noisy key; reproduces chapter 6's 85,084, 20,735 and 4,198 as 85,066,
  20,732 and 4,197. Part E (exponents of the Gaussian model with a fixed profile) gives v of 0.05 to 0.3 and
  falling, below every measured v; it is printed and **not used**.
- `composed.py <S|G|P|PM>` → `composed_<model>.out`: free against composed cells, the ledger, the noisy key,
  leave-out keys. One seed, 400 queries; nothing in it has been repeated.
- `cost.py <ROW> [MID] [OPEN] [COPEN]` → `cost_18.5.out`, `cost_50.out`, `cost_50_nomid.out` (MID = 1),
  `cost_50_open1.7.out` (the first version's count of opened parents), `cost_50_open300.out` and
  `cost_50_open16.out` (the cost of opening a parent, in row reads): the bill.
