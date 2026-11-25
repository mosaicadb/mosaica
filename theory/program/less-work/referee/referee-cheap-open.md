# Referee report: reading a cluster with its group's tables ("the cheap parent")

**Referee, 25 November 2026.** Refereed: `gates/open-cost/RESULTS.md` §4.3, the bullet "Shared across the clusters of a
group: sound, with a different decomposition", and §5.3 (d) and §5.4, which recommend building it. The claim was written
by an implementation agent, was not refereed and was not prototyped.

**The question.** Today the reader builds, per (query, cluster, level), an integer table whose entry is
v = Tq − α·s·θ. The proposal reads every cluster of a group with the group's table Tq alone and adds −α·B_r per row,
B_r a stored constant of the row, so that opening a cluster no longer pays for tables or for an integer step. Is the
identity true as the code stands, is the error accounting complete, what does the coarser step cost in width, can it be
broken numerically, and what exactly should be built and tested?

**How the report is organised.** §0 gives the verdicts. §1 describes what the reader computes today, from the code.
§2 proves the identity. §3 goes through the four error terms and what they leave out. §4 restates the result with its
hypotheses and proofs. §5 bounds and measures the width. §6 is the numerical attack. §7 is the smallest sound prototype,
§8 the acceptance tests, §9 two remarks on the bars of §5.4, §10 what was not done. Everything stated and proved here is
[proved, unrefereed]: the referee wrote it and nobody else has read it. No tag of the notes is changed.

**Map of results.**

| Result | Says | Status |
|---|---|---|
| Lemma C1 (§2) | a part's table sum splits into a query part and −α times a centre part that no query touches | [proved, unrefereed] |
| Proposition C2 (§4.2) | the group's quantised table is the built kernel at α = 0, so Lemma 1.6.1 and Propositions 1.6.7 and 1.6.8 cover it | [proved, unrefereed] |
| Theorem C3 (§4.3) | integer decisions made from the group's Θ, per-level thresholds and a stored remainder are implied by the real certificate | [proved, unrefereed] |
| Proposition C4 (§4.3) | the stored constants computed at open meet C3's hypothesis, with an explicit allowance | [proved, unrefereed] |
| Proposition C5 (§4.4) | with one stored scalar per (row, level, part), every accumulator of the reader holds what it holds today within an explicit allowance; the randomised levels keep their law | [proved, unrefereed] |
| Proposition C6 (§4.5) | one κ-weighted scalar per (row, level) is also sound, with the κ-rounding term bounded by parts | [proved, unrefereed] |
| Proposition C7 (§5) | the group's steps are at most the cluster's plus \|α\| times a constant of the cluster; the grid terms of the bounds compare accordingly | [proved, unrefereed] |
| Tables R1 to R4 and R6 (§5, §6; R5 is in `cheap-open/out/tables.md`) | soundness ratios, decisions checked, steps, half-widths and rows passed on LAION and glove | [measured] |

## 0. Verdicts

| # | Claim of RESULTS §4.3 (and §5.3 (d), §5.4) | Verdict |
|---|---|---|
| 1 | A cluster's entry is v = Tq − α·s·θ, "α and s a part's step, both per (query, cluster)" | **wrong in one word, harmless**: α is per (query, cluster); s is σ_m, the step of the *stored* centre table, per (cluster, level, part), fixed when the index is built (§1.3) |
| 2 | "a row's level sum splits exactly: Σ_u v_u(c_u) = A_r(q) − α·B_r" | **correct**, per part of a level (Lemma C1) |
| 3 | "B_r is a constant of the row … stored once per row and level" | **correct with repair**: true for a part's sum. The estimate multiplies the sums by per-row scalars: η at the deterministic levels (one scalar a level suffices) and a different κ̂_j for each block at the randomised levels, so there the constant is per (row, level, part), or one κ-weighted scalar with a second for the κ-rounding term (§3 M2, C5, C6) |
| 4 | "the reader would read every cluster of a group with the group's table alone, quantised once per (query, group) at a step chosen from the group's ranges" | **correct**: it is the built kernel at α = 0; accumulator range, saturation and the 64-unit bound hold by the existing results (C2) |
| 5 | "the computed estimate differs from it by (i) … (iv) … so the row's interval widened by their sum contains its true level sum" | **gap named; false as listed** when B_r is read off the stored centre tables, which is what "its codes against its own cluster's centre tables" says: the centre tables' own error, today's \|α\|·err_m, is in none of (i) to (iv). A row's true sum lay outside the listed interval for 9 of 18,000 (query, cluster) pairs of ordinary text queries on LAION (worst 1.31 times the bound), and by up to 18,153 times for constructed queries (§6, Table R1). **Sound after repair**: compute B_r from the centre's f32 weights, or carry \|α\|·err_m |
| 6 | "the exact modes keep their guarantee with these e terms in place of the per-cluster ones" | **correct with repair** (C3, C5): on the integer path the constant enters through the thresholds, which become per level; its rounding goes into the margins or the fixed term, not into "an f32 multiply-add"; the randomised levels need C5 or C6. Exact answers are then identical as sets (§8 says what "identical" can mean) |
| 7 | "Cost: 2 to 4 B a row and level" | **not for the sound forms as they stand** [model]: 4 B per (row, level, part) is 52 B a row on LAION and 28 B on glove; one scalar a level is 40 B and 24 B at f32. 16-bit storage halves these at an allowance that C3 and C5 can carry |
| 8 | "saving … net 500 to 1,000 u an opening"; bar "an opening ≤ 600 u" (§5.4) | **[model], not refereed in depth**; one arithmetic remark: Table 1C's own lines leave 598 to 943 u once the tables and the integer step are gone, so the bar is at the very bottom of what the change can reach (§9) |

**In one paragraph.** The idea stands. The identity is linearity of a table in its weights, which the notes already
have as Proposition 1.6.8 (i), and the group's table is literally today's kernel run at α = 0. What was written as the
error accounting does not stand: it omits the stored centre tables' error (a real, measured violation), it does not
address the randomised levels, where most of the saving is, and it describes a float operation where the integer path
needs per-level thresholds. All three are repaired below without loss: computed from the centre's f32 weights, the row
constants carry only a rounding of 2⁻²⁴ relative. In width the change costs nothing that matters: the table error is
10⁻⁵ to 10⁻³ of a row's half-width today, the group's bound is usually *smaller* at the first level (it pays one grid
where today's pays two), half-widths move by at most 0.06% on average (per-part form, real queries) and the rows a
level passes by at most 0.1% on LAION and glove. Over 7·10⁹ integer decisions made by the proposed rule with the
library's own threshold and margin routines, none was one the real certificate does not imply.

## 1. What the reader computes today

This section fixes, from the code, the objects the claim is about. The code read is the repository's
`crates/liminal/src/v2/` as it stands on 25 November 2026. The study's working copy has the same `kern.rs` and `mod.rs`
byte for byte; its `q.rs` differs only by time-stamp counters (checked by `diff`).

### 1.1 Tables

For a query and a group, w_q are the query's f32 weights in the group's coordinates (`GQ2::wq`, and for the randomised
levels the rotated weights `Rot2::wq`). For a cluster, w_m are the centre's f32 weights in the same coordinates
(`Cl2::wm`, `mod.rs` line 1287). A level's code is cut into **units** of 4 bits, and its units into **parts**: a
deterministic level is one part, a randomised level has one part for each block j it codes. As in §1.6 of chapter 1,
L^q_u(v) and L^m_u(v) are the ideal entries of unit u for nibble value v, in real arithmetic on the f32 weights w_q and
w_m, and L_u = L^q_u − α·L^m_u is the ideal entry of the cluster (Proposition 1.6.8 (i)).

- *Per (query, group, level)*: `GTab`, the f32 table Tq_u(v) of w_q with each unit's extremes and, per part,
  err_q ≥ Σ_u |Tq_u − L^q_u| (`group_tab`, `kern.rs` line 833).
- *Per (cluster, level), stored*: `CTab`, the 16-bit table θ^m_u(v) of w_m with, per part, its step σ_m, its offset
  Σ lo^m_u and a bound err_m ≥ Σ_u |σ_m·θ^m_u + lo^m_u − L^m_u| (`centre_tab`, `kern.rs` line 877; built for every
  cluster when the index is built or opened, `mod.rs` lines 2333 to 2337).
- *Per (query, cluster, level)*: `combine_lut` (`kern.rs` line 952) computes t_u(v) = fl32(Tq_u(v) −
  θ^m_u(v)·fl32(α·σ_m)) by one fused operation, shifts each unit by its smallest computed value μ_u, and rounds (t_u(v)
  − μ_u)/σ to 16 bits. σ is one step for all the deterministic levels on the integer path (`CQ2::enable_int`, `q.rs`
  line 711, from `det_spans`), and a step per part otherwise. Its bound per part is the expression of Proposition 1.6.8
  (ii).

### 1.2 Estimates

- *Deterministic level ℓ* (`q.rs` lines 1937 to 1962; integer path: thresholds at lines 1616 to 1625, margins at 1705
  to 1724): est = q·m + α·m·r + η·ŝ_ℓ(x), with ŝ_ℓ(x) the sum of the entries the row looks up through level ℓ, and m·r
  and η > 0 derived from the row's 16-bit key in f32. One scalar η multiplies the whole sum.
- *Randomised level ℓ* (`rand_half`, `q.rs` line 1395): Ê = c₀ + Σ_j κ̂_j·a_j over the coded blocks j, with
  c₀ = q·m + α·m·r + η·ŝ of the last deterministic level, a_j the accumulated table sums of block j's parts, and κ̂_j
  the estimator's scale of chapter 3, §3.1, decoded from the row's stored scalars at the block's latest rise. The index
  has J = 4 blocks. The half-width is (c_ℓ·sd + h_par)(1 + 10⁻⁶), and h_par carries, for each coded block, the table
  allowance κ̂_j·(e_j + ewj)(1 + dk°_j) and the **κ-rounding term** dk_j·|κ̂_j·a_j| (`q.rs` lines 1490 and 1491), with
  dk°_j the relative rounding of the decoded κ̂_j and dk_j = dk°_j + 16·2⁻²⁴. On the LAION index dk°_j is 0.14% to 2.5%
  (κ codes of 8 and of 4 bits).

### 1.3 What s is

In `unit_v` and `combine_lut` the multiplier is `am = alpha * ct.step[p]` (`kern.rs` lines 921 and 975).
`ct.step[p]` is the step σ_m of the stored centre table of part p: (the largest unit range of the centre's own table in
that part)/65,535, set in `centre_tab` and kept in `Index2::ctab`. It depends on the cluster, the level and the part,
and on nothing of the query. It is not constant across the units of a level that has several parts, so it cannot be
taken out of a level's sum; it does not need to be, because it is a build-time constant. RESULTS §4.3 calls it "a
part's step, both per (query, cluster)"; only α is.

## 2. The identity

The claim rests on one identity. It is true, and it is already in the notes as the linearity of Proposition 1.6.8 (i);
what is new is reading it per row.

For a part P of a level and a row x with nibbles v_u(x), write

    S^q_P(x) = Σ_{u∈P} L^q_u(v_u(x)),      S^m_P(x) = Σ_{u∈P} L^m_u(v_u(x)).

ŝ^q_ℓ(x) and ŝ^m_ℓ(x) are their sums over the parts of the deterministic levels through ℓ. For a randomised level ℓ and
block j, a^q_j(x) and a^m_j(x) are their sums over block j's parts through ℓ.

**Lemma C1** (the split). [proved, unrefereed] For every real α, every part P and every row x of a cluster,
Σ_{u∈P} L_u(v_u(x)) = S^q_P(x) − α·S^m_P(x). S^m_P(x) is a function of the row's codes at that level and of its
cluster's centre weights alone. Consequently, with m·r and η the reader's f32 values,

(a) at a deterministic level, est = q·m + α·ϖ_ℓ(x) + η·ŝ^q_ℓ(x), where ϖ_ℓ(x) = m·r − η·ŝ^m_ℓ(x);

(b) at a randomised level, a_j = a^q_j − α·a^m_j for each coded block, and
Ê = q·m + α·ϖ_ℓ(x) + η·ŝ^q + Σ_j κ̂_j·a^q_j with ϖ_ℓ(x) = ϖ_{n_d−1}(x) − Σ_j κ̂_j·a^m_j(x), ŝ^q that of the last
deterministic level n_d − 1 and the sums over the blocks coded at ℓ.

*Proof.* A unit's ideal entry is linear in the weights and the cluster's weights are w_q − α·w_m (Proposition 1.6.8
(i)), so L_u = L^q_u − α·L^m_u entry by entry; sum over the units the row reads. For (a), substitute ŝ_ℓ = ŝ^q_ℓ −
α·ŝ^m_ℓ in est = q·m + α·m·r + η·ŝ_ℓ. For (b), substitute a_j = a^q_j − α·a^m_j in Ê and collect the terms in α. κ̂_j,
η and m·r are functions of the row's stored bytes. ∎

So the query's part can be read with a table that knows nothing of the cluster, and the centre's part is a number the
build can compute once. ϖ_ℓ(x) has a meaning: η·ŝ^m_ℓ is the centre's product with the part of the residual decoded so
far, so ϖ_ℓ(x) is, up to the basis rounding, m·(r − r̂_ℓ), the centre's product with what level ℓ has not coded.

Two things in the lemma are not in RESULTS §4.3. The sums are multiplied by per-row scalars before they are added, η
once and κ̂_j block by block, so "a constant of the row per level" is the right count at the deterministic levels only
(verdict 3). And S^m_P is defined on the centre's f32 weights, not on the stored 16-bit centre table; §3 shows that
the difference matters.

## 3. The error accounting, term by term

RESULTS §4.3 lists four terms. This section checks each against §1.6 of chapter 1 and the code, then lists what is
missing, then what was checked and found in order.

**(i) "the group table's f32 error, bounded today per part by `gt.err`".** Correct. It is err_q of Proposition 1.6.8.

**(ii) "its quantisation at the group's step, bounded by half a step a unit".** Correct for the leading term. The built
bound also has float terms per unit (4·2⁻²⁴·mag_u + 3·2⁻²⁴·65,536 steps) and 4·2⁻²⁴·|off| for the offset's cast. They
come with no new argument if the group's table is made by the existing routine at α = 0 (Proposition C2).

**(iii) "B_r's storage rounding, bounded at build (|B_r − B̂_r| ≤ ε_B), times |α|".** Correct only if B̂_r approximates
the *ideal* S^m. The text defines B_r as the row's "codes against its own cluster's centre tables", that is
Σ_u (σ_m·θ^m_u + lo^m_u), and says the identity "is exact in real arithmetic" for v = Tq − α·s·θ. That identity is
about the computed entries. The true level sum is the ideal one, and the stored centre table differs from L^m by up to
err_m per part: half a step σ_m per unit, plus (48 + 2n_p)·2⁻²⁴·Σ|w_m|·max|E|. Today's bound carries this as |α|·err_m
(Proposition 1.6.8 (ii)); the list of (i) to (iv) does not. See M1.

**(iv) "the f32 multiply-add of α·B̂_r, 2U(|α·B̂_r| + |A|)".** This describes the float path. On the integer path, which
decides the deterministic levels of threshold queries and of approximate k-NN, nothing is added to an accumulator: a
row is decided by comparing the integer Θ with integer thresholds computed once per row from (c − α·m·r)/(η·σ)
(`int_thresholds`). The constant can only enter there, see M3.

**What is missing.**

- **M1. The centre tables' own error.** Falsified as listed, [measured] (§6, Table R1): with B̂_r from the stored centre
  tables and the bound (i) + (ii) + (iv), 9 of 18,000 (query, cluster) pairs of 1,000 text queries on LAION have a row
  whose ideal sum lies outside the interval at the first level, by up to 1.31 times the bound; a query built to make
  the group's deterministic tables vanish gives 18,153 times. With |α|·err_m added the worst ratio over every set is
  0.49. With S^m computed from the f32 weights it is 0.55 on the integer step and 0.90 on per-part steps for real
  queries, 0.83 and 0.89 for constructed ones. The second repair is the better one: it replaces a bound of half a
  step σ_m per unit by a rounding of 2⁻²⁴ relative.
- **M2. The randomised levels.** They hold nine tenths of the tables a fully read LAION cluster pays (1,460 to 2,660 u
  of 1,640 to 2,950 u, summing the per-level figures of RESULTS Table 1C), so the saving depends on them, and §4.3
  does not treat them. Two things are specific to them. The estimate weights each block's sum by the row's κ̂_j
  (Lemma C1 (b)). And the κ-rounding term needs |κ̂_j·a_j| block by block, which one scalar a level does not give.
  Propositions C5 and C6 are the two ways out.
- **M3. Thresholds per level.** With the split, est = q·m + α·ϖ_ℓ(x) + η·ŝ^q_ℓ and ϖ_ℓ(x) changes with ℓ, so the integer
  thresholds must be computed at each deterministic level for the rows still live there, where today one pair serves
  every level (Theorem C3). The "multiply-add a surviving row a level" of the cost estimate is this f64 computation.
- **M4. Where the constant's rounding goes.** The margins are tabulated per norm code, 15 values a level, not per row.
  An allowance in table units that is a constant of the cluster fits there; one in score units fits the fixed term.
  A per-row allowance fits neither (Theorem C3, Proposition C4).
- **M5. Cancellation in f32.** The query's part and α times the centre's part can each be far larger than their
  difference (they cancel exactly when the query lies along α times the centre). An f32 allowance taken relative to
  the difference is then too small. A fused operation avoids the problem for the per-part form (Proposition C5); the
  float term of the deterministic path, 16·2⁻²⁴·(|q·m + α·m·r| + |η·ŝ|) in the code, is safe only when fed the operands
  actually combined.
- **M6. The hand-over to the randomised levels.** On the integer path the deterministic sum is converted once to f32
  with an allowance (|B| + σ·THETA_MAX)·2⁻²³ (`q.rs` line 1673). With the group's tables this becomes
  (|B^g| + σ^g·THETA_MAX + |α|·|Σb̂|)·2⁻²³: the centre's part is added at that point and its size counts.

**Checked and in order.**

- *The per-unit minimum shift.* `combine_lut` shifts each unit by the smallest of its computed values, so entries run
  from 0. For the group's table the shift is the smallest of Tq_u, a value of the (query, group). The row constant is
  not shifted and may have either sign; it never enters an accumulator.
- *Accumulator range and saturation.* The step rule is the same function of the ranges it is given, so the sum of the
  units' largest entries is at most 256·IHMAX for the group's table as for a cluster's; Θ^g ∈ [0, THETA_MAX]. The
  largest such sum seen was 2,076,623 against the limit 2,080,768 (Table R3). Thresholds are clamped as today and a
  clamp only withholds (Proposition 1.6.7 (c)).
- *The 64-unit bound.* Unchanged: the same units are summed.
- *The direction of rounding of B̂_r.* Symmetric allowances suffice: α has either sign and both sides are decided, so a
  directed rounding would buy nothing.
- *The key clamp* (§1.9, defect 1, repaired). m·r and η are still derived from the key, and the cluster's clamp excess
  stays in h_fix. ϖ is computed from the reader's own f32 m·r and η, so nothing new depends on the key's accuracy.
- *The statistical guarantee of the randomised levels.* Unchanged, see §4.6.
- *Approximate mode.* The level width multiplies the stored-norm term; it reads no table. See §4.6.

## 4. The restatement

This section states what is true, with hypotheses, in the notation of chapters 0 and 1. §4.1 adds the symbols. §4.2
shows that the group's table needs no new error analysis. §4.3 is the integer path. §4.4 is the per-part form, which
covers the float path and the randomised levels. §4.5 is the one-scalar form. §4.6 says what the guarantees keep.

### 4.1 Symbols added

A superscript g marks a quantity built from the group's table alone: σ^g, θ^g_u, μ^g_u, B^g_ℓ, δ^g_ℓ, Θ^g. ϖ_ℓ(x) is the
**centre's remainder** of Lemma C1. b̂ and ϖ̂ are stored or computed approximations, with allowances ε. The table at the
end lists every symbol.

### 4.2 The group's table is the kernel at α = 0

For a query and a group, let S^g and M^g be the sum and the largest of the ranges max_v Tq_u(v) − min_v Tq_u(v) over the
units of the deterministic levels, U their number, and

    σ^g = max( S^g·(1 + 1/512)/(256·IHMAX − 3U),  M^g·(1 + 1/512)/65,533,  10⁻³⁰ )   (in f32),

which is what `enable_int` computes when `det_spans` is called with α = 0. Let θ^g_u(v) = rne((Tq_u(v) −
μ^g_u)·fl(1/σ^g)) with μ^g_u = min_v Tq_u(v), B^g_ℓ the sum of the μ^g_u through level ℓ rounded to f32 per part, δ^g_ℓ
the bound of Proposition 1.6.8 (ii) evaluated at α = 0, and Θ^g(x) the sum of the θ^g_u a row looks up.

**Proposition C2** (the group's table). [proved, unrefereed]

(a) `combine_lut` and `det_spans` called with α = 0 return tables, offsets, bounds and a step that do not depend on the
centre table they are given: they are functions of the (query, group, level) alone.

(b) |σ^g·Θ^g(x) + B^g_ℓ − ŝ^q_ℓ(x)| ≤ δ^g_ℓ for every row x of every cluster of the group.

(c) Θ^g satisfies the hypotheses of Proposition 1.6.7: at most 64 units, entries in [0, 65,535], and the sum of the
units' largest entries at most 256·IHMAX.

The same holds part by part with a step per part, σ^g_P = (the largest unit range of Tq in P)/65,533.

*Proof.* (a) The combine forms t_u(v) = fl32(Tq_u(v) − θ^m_u(v)·fl32(α·σ_m)). At α = 0 the factor is 0, the product is 0
and the fused result is Tq_u(v) exactly. Every term of the bound with a factor |α| is 0, and mag_u reduces to
2·max_v |Tq_u(v)|/σ. So no value of the centre table survives. (b) This is Proposition 1.6.8 (ii)
with Lemma 1.6.1, applied to the cluster of weights w_q − 0·w_m, whose ideal entries are L^q_u. (c) The step is
`enable_int`'s rule on the ranges of the values the combine recomputes, so no entry saturates, as in the proof of
1.6.8 (ii); and Σ_u (⌈R_u·(1 + 10⁻⁶)/σ^g⌉ + 1) ≤ (256·IHMAX − 3U)·(1 + 10⁻⁶)/(1 + 1/512) + 2U < 256·IHMAX for U ≤ 64,
which is the code's assertion. ∎

The proposition is the reason the proposal needs no new float analysis on the query's side: the group's table is a
cluster table for a centre that is not there. It inherits the status of 1.6.8, [proved, unrefereed], and its float
constants, the kernel referee's count by hand.

### 4.3 The integer path

Fix a cluster, a row x and a deterministic level ℓ. est = q·m + α·m·r + η·ŝ_ℓ(x) and hh = η·X_ℓ(c_ν) + h_fix are the
estimate and half-width of §1.6, so that the certificate of 1.2.3 reads |q·x − est| ≤ hh. The reader holds a number ϖ̂
for the row and level, the integer Θ^g, margins Rin and Rout per norm code and thresholds T_in and T_out per row and
level. The rule is the kernel's: IN iff Θ^g − Rin ≥ T_in, OUT iff Θ^g + Rout < T_out.

**Theorem C3** (integer decisions with the group's tables). [proved, unrefereed] Let ε_ϖ, ε_b ≥ 0 and suppose

(H1) |σ^g·Θ^g + B^g_ℓ − ŝ^q_ℓ(x)| ≤ δ°, for an allowance δ° ≥ 0;

(H2) |ϖ̂ − ϖ_ℓ(x)| ≤ ε_ϖ + η·ε_b, with ϖ_ℓ(x) = m·r − η·ŝ^m_ℓ(x);

(H3) σ^g·Rin ≥ X_ℓ(c_ν) + δ° + |α|·ε_b − B^g_ℓ and σ^g·Rout ≥ B^g_ℓ + δ° + |α|·ε_b + ψ_ℓ·X_ℓ(c_ν);

(H4) T_in ≥ K^ϖ_in/σ^g and T_out ≤ K^ϖ_out/σ^g, where

    K^ϖ_in  = (t − tol + h_fix + |α|·ε_ϖ − q·m − α·ϖ̂)/η,
    K^ϖ_out = (t − ψ_max·h_fix − |α|·ε_ϖ − q·m − α·ϖ̂)/η;

and η > 0, σ^g > 0, h_fix ≥ 0, X_ℓ(c_ν) ≥ 0, 0 ≤ ψ_ℓ ≤ ψ_max. Then

(i) IN at level ℓ implies est − hh ≥ t − tol;

(ii) OUT at level ℓ implies est + ψ_ℓ·η·X_ℓ(c_ν) + ψ_max·h_fix < t, hence est + ψ_ℓ·hh < t, and est + hh < t when ψ_ℓ ≥
1.

These are the conclusions of Theorem 1.6.4 for the same est and hh: the decisions are implied by the same real
certificate, at the same half-width.

*Proof.* By Lemma C1 (a), est = q·m + α·ϖ_ℓ(x) + η·ŝ^q_ℓ(x). By (H2), |α·ϖ_ℓ(x) − α·ϖ̂| ≤ |α|·ε_ϖ + η·|α|·ε_b.

(i) Θ^g ≥ T_in + Rin gives, by (H4) and (H3), σ^g·Θ^g ≥ K^ϖ_in + X + δ° + |α|·ε_b − B^g_ℓ. By (H1),
ŝ^q_ℓ ≥ σ^g·Θ^g + B^g_ℓ − δ° ≥ K^ϖ_in + X + |α|·ε_b. Multiplying by η > 0,
η·ŝ^q_ℓ ≥ t − tol + h_fix + |α|·ε_ϖ − q·m − α·ϖ̂ + η·X + η·|α|·ε_b. Therefore
est = q·m + α·ϖ_ℓ + η·ŝ^q_ℓ ≥ t − tol + h_fix + η·X + [α·(ϖ_ℓ − ϖ̂) + |α|·ε_ϖ + η·|α|·ε_b] ≥ t − tol + hh.

(ii) Θ^g + Rout < T_out gives σ^g·Θ^g + B^g_ℓ + δ° + |α|·ε_b + ψ_ℓ·X < σ^g·T_out ≤ K^ϖ_out. By (H1),
ŝ^q_ℓ + |α|·ε_b + ψ_ℓ·X < K^ϖ_out, so η·ŝ^q_ℓ + η·|α|·ε_b + ψ_ℓ·η·X < t − ψ_max·h_fix − |α|·ε_ϖ − q·m − α·ϖ̂, and
est + ψ_ℓ·η·X + ψ_max·h_fix < t + [α·(ϖ_ℓ − ϖ̂) − |α|·ε_ϖ − η·|α|·ε_b] ≤ t. Since h_fix ≥ 0 and ψ_ℓ ≤ ψ_max,
est + ψ_ℓ·(η·X + h_fix) < t; and hh ≥ 0 gives est + hh ≤ est + ψ_ℓ·hh when ψ_ℓ ≥ 1. ∎

Three remarks. The thresholds are per (row, level): one T_out no longer serves every deterministic level, though ψ_max
on the fixed term may stay. The two allowances are alternatives: ε_ϖ, in score units, sits beside h_fix in the
thresholds; ε_b, in table units, sits beside δ° in the margins, and must be a constant of the cluster and level because
the margins are tabulated per norm code. And as in 1.6.4, at ψ_ℓ < 1 an OUT is a statistical exclusion and nothing
more; the theorem keeps |α|·ε_ϖ unscaled by the dial.

**How the hypotheses would be met as built.** (H1) is Proposition C2 (b), with δ° related to δ^g_ℓ as §1.6 relates δ°_ℓ
to δ_ℓ (Editor's query 16 of chapter 1 is not touched here). (H3) is Lemma 1.6.3 (i) and (ii) with
(B^g_ℓ, δ^g_ℓ + |α|·ε_b, σ^g) in place of (B_ℓ, δ_ℓ, σ): its proof uses nothing else of the tables, and (ii) keeps its
restriction to a negative offset sum. (H4) is Lemma 1.6.2 with the f32 value ϖ̂ in place of m·r and h_fix + |α|·ε_ϖ in
place of h_fix: its proof uses of m·r only that it is an f32 value entering through fl(α·m·r), and one more f64
addition in c_in and c_out fits its factor of 14. It stays first order in ū, as 1.6.2 is.
The compare is exact by Proposition 1.6.7 and C2 (c). So Theorem C3 as built inherits the tags and the open queries of
Lemmas 1.6.2 and 1.6.3 and Propositions 1.6.7 and 1.6.8; it adds none.

**Proposition C4** (the constants at open). [proved, unrefereed] For a part P of a cluster let b̂_P(x) be the f32
nearest to the value of S^m_P(x) computed in f64 from the f32 weights w_m and the f32 codebook entries, and let
A_P = max_x Σ_{u∈P} Σ_f |w_f·E_f(v)| over the rows of the cluster, the largest sum of absolute field contributions. Then

    |b̂_P(x) − S^m_P(x)| ≤ ε_P := (2⁻²⁴ + 2⁻⁴²)·A_P.

Consequently (H2) holds (a) with ε_b = Σ_{P through ℓ} ε_P and ε_ϖ = 0 up to f64 rounding, if the reader forms
ϖ̂ = m·r − η·Σ_{P through ℓ} b̂_P(x) in f64; or (b) with ε_b = 0 and ε_ϖ = 2⁻²⁴·max_x|ϖ̂_ℓ(x)| + 2⁻⁴²·max_x(|m·r| +
η·Σ_P A_P), if ϖ̂_ℓ(x) is computed in f64 from the f64 sums and stored as an f32.

*Proof.* Each product of two f32 numbers is exact in f64. A part has at most 257 units of at most 4 fields, so its f64
sum of at most 1,028 products is within 1,028·2⁻⁵³ < 0.996·2⁻⁴² of the exact sum, relative to the sum of absolute
values, which is at most A_P. Rounding to the nearest f32 loses at most 2⁻²⁴ of the result's magnitude, which is at
most A_P·(1 + 2⁻⁴²); and 0.996·2⁻⁴² + 2⁻²⁴·(1 + 2⁻⁴²) ≤ 2⁻²⁴ + 2⁻⁴². For ϖ̂: in (a) the remaining error is η times the
sum of the parts' errors, plus two f64 roundings of relative size 2⁻⁵³ on |m·r| + η·|Σb̂|, which the threshold
routine's slack must be sized for (§7, step 7); in (b) the f64 value is within 2⁻⁴²·(|m·r| + η·ΣA_P) of ϖ_ℓ(x) and the
f32 rounding adds 2⁻²⁴·|ϖ̂|. ∎

The allowances are tiny. On LAION, |α|·ε_ϖ is of order 10⁻⁸, against h_fix near 8·10⁻⁶.

### 4.4 A scalar per part: the float path and the randomised levels

The form that changes least stores one scalar per (row, level, part), b̂_P(x) of Proposition C4, and corrects each part
value as it is added. Let P^g(x) be the reader's f32 value of a part from the group's quantised table (offset plus
step times the integer sum, as `part_sums2` and `fmadd` give it today), and err^g_P its bound from Proposition C2, so
that |P^g(x) − S^q_P(x)| ≤ err^g_P. Let P^g_max bound |P^g| over the codes (for instance |off| + step·Σ_u θ^max_u).

**Proposition C5** (the per-part form). [proved, unrefereed] Let the reader add to an accumulator, in place of today's
part value, v_P(x) = fl32(P^g(x) − α·b̂_P(x)) computed by one fused operation. Then for every row

    |v_P(x) − Σ_{u∈P} L_u(v_u(x))| ≤ err′_P := err^g_P + 2⁻²³·P^g_max + 3·2⁻²⁴·|α|·A_P.

So each accumulator of the reader, the deterministic sum and each block's a_j, is within the sum of the err′_P of its
parts of the ideal sum it tracks today, plus the rounding of its own additions, which is as today. Every other term of
the reader's intervals, X_ℓ(c_ν), h_fix, the weight allowances, the κ-rounding term dk_j·|κ̂_j·a_j| and c_ℓ·sd, is
computed from the same quantities as today. Hence, if today's interval at a level is sound (deterministic) or δ-valid
(randomised) whenever its table allowance bounds the error of the table sums, the same interval formula with err′_P in
place of the parts' bounds is sound or δ-valid for the proposal.

*Proof.* By Lemma C1 the ideal sum is S^q_P − α·S^m_P. The fused operation computes P^g − α·b̂_P exactly and rounds
once, so |v_P − (P^g − α·b̂_P)| ≤ 2⁻²⁴·|v_P| ≤ 2⁻²⁴·(1 + 2⁻²⁴)·(P^g_max + |α|·A_P·(1 + 2⁻²³)), where |b̂_P| ≤ A_P·(1 +
2⁻²³). And |P^g − α·b̂_P − (S^q_P − α·S^m_P)| ≤ err^g_P + |α|·ε_P by C2 and C4. Adding the two, the coefficient of
P^g_max is 2⁻²⁴·(1 + 2⁻²⁴) ≤ 2⁻²³ and that of |α|·A_P is 2⁻²⁴·(1 + 2⁻²⁴)·(1 + 2⁻²³) + 2⁻²⁴ + 2⁻⁴² ≤ 3·2⁻²⁴, which is
err′_P. The rest is a statement about which quantities the other terms read: none reads a table. ∎

The conditional form is deliberate. The float allowances of the reader's intervals are a named gap of the notes
(1.2.3: e_fl, `edet`, `fl` and the 4·10⁻⁶ have no written proof), and the randomised levels' deterministic terms are
described in chapter 3, §3.1 and §3.3, not proved there. Proposition C5 does not close those gaps; it shows the proposal
opens no new one.

On the integer path the deterministic accumulators hold Θ^g, not corrected sums, and Theorem C3 applies with
realisation (a) of Proposition C4. At the hand-over to the randomised levels the deterministic sum is then
fl32(B^g + σ^g·Θ^g − α·Σ_P b̂_P(x)), formed in f64, with the allowance
δ^g + |α|·Σ_P ε_P + (|B^g| + σ^g·THETA_MAX + |α|·Σ_P A_P)·2⁻²³ in place of today's (M6), the sums over the parts of
the deterministic levels.

### 4.5 One scalar a level

If 4 B per part is too much, one κ-weighted scalar per (row, randomised level) carries the centre's part, at a price in
width that §5 measures.

**Proposition C6** (the one-scalar form). [proved, unrefereed] At a randomised level ℓ let the row store
Ĝ_ℓ(x) ≈ Σ_j κ̂_j·a^m_j(x) and Ξ̂_ℓ(x) ≥ Σ_j dk_j·|κ̂_j·a^m_j(x)|, the sums over the blocks coded at ℓ, with κ̂_j the
reader's own decoded value. Then Ê = c₀^q − α·Ĝ_ℓ(x) + Σ_j κ̂_j·a^q_j, with c₀^q = q·m + α·ϖ̂_{n_d−1}(x) + η·ŝ^q, is
the estimate of Lemma C1 (b), and the κ-rounding term may be replaced by Σ_j dk_j·|κ̂_j·a^q_j| + |α|·Ξ̂_ℓ(x).

*Proof.* The first statement is Lemma C1 (b). For the second, a_j = a^q_j − α·a^m_j gives
|κ̂_j·a_j| ≤ |κ̂_j·a^q_j| + |α|·|κ̂_j·a^m_j|; multiply by dk_j and sum. ∎

The bound by parts is loose exactly when the two parts cancel. The stored scalars must be computed with the reader's
decoding of κ̂_j, operation for operation, escapes included, as the item scale already is.

### 4.6 What the guarantees keep

- **The exact modes.** A threshold query returns S(t) ⊆ R ⊆ S(t − d) whenever every decision is implied by a valid
  interval, and exact k-NN is exact under the same condition (chapter 3, §3.6 and §3.7). Theorem C3 and Proposition C5
  give that condition for the proposal wherever the notes give it for today's reader.
- **The randomised levels' statistical guarantee.** The error law (Lemma 3.2.1) concerns Δ_j·E_j, the product of the
  block's offset with the coding error. The proposal changes neither the code, nor Δ = q − α·m, nor the estimate as a
  real number (Lemma C1 (b)), nor sd, which is computed from ‖Δ_j‖ and the row's stored scalars. The lemma's conditions
  concern how the code is chosen; the stored constants are functions of the finished code and of the rotated centre and
  choose nothing. The union over N·L events is over the same events. So δ-validity on the harmful side is kept as soon
  as the deterministic part of the half-width still bounds the deterministic error, which C5 and C6 show.
- **Approximate mode.** The level width (`wrule::factor`) is computed from the cluster's forms and reads no table, and
  the randomised dial min(1, ψ/c_ℓ) likewise. What changes is the table allowance, which the integer OUT test adds
  unscaled to ψ_ℓ·X, and the rounding of each estimate. Rows nearest the cut are decided differently, in both
  directions, since the group's bound is sometimes smaller than today's. Approximate answers will therefore not be
  identical to today's, as the study found for its O_STEP option; they must be judged by time at recall.

## 5. What it costs in width

A step chosen from a group's ranges can be coarser than a cluster's. This section bounds how much, shows that the
bounds on the table sums compare term by term, and measures the effect on half-widths and on the rows a level passes.

Write a_P = fl32(α·σ_m,P), θ^max_u for the largest entry of unit u's stored centre table, and

    σ^m_int = max( Σ_u σ_m,P(u)·θ^max_u·(1 + 1/512)/(256·IHMAX − 3U),  max_u σ_m,P(u)·θ^max_u·(1 + 1/512)/65,533 ),

the step the centre's own tables would take on the integer path: a constant of the cluster. Since θ^max_u ≤ 65,535 and
U ≤ 64, σ^m_int ≤ 2.02·max_P σ_m,P.

**Proposition C7** (the group's steps). [proved, unrefereed] Let R^q_u and R_u be the ranges of Tq_u and of the
cluster's computed entries t_u, and ρ_u = 2⁻²³·max_v |t_u(v)|. Then R^q_u ≤ R_u + |a_P|·θ^max_u + ρ_u for every unit.
Hence

(a) with a step per part, σ^g_P ≤ σ_P + |a_P|·65,535/65,533 + max_{u∈P} ρ_u/65,533;

(b) on the integer path, σ^g ≤ σ + |α|·σ^m_int·(1 + 2⁻²³) + ρ, with ρ the same rule applied to the ρ_u, up to the f32
rounding of the steps themselves;

(c) for the grid terms of the bounds: n_P·σ^g_P/2 ≤ n_P·σ_P/2 + |α|·n_P·σ_m,P/2·(1 + 3.1·10⁻⁵) + float, that is, at most
today's two grid terms, the cluster's and the centre table's; and on the integer path
U_ℓ·σ^g/2 ≤ U_ℓ·σ/2 + |α|·U_ℓ·σ^m_int/2 + float, against today's U_ℓ·σ/2 + |α|·Σ_{P through ℓ} n_P·σ_m,P/2.

*Proof.* t_u(v) = Tq_u(v) − a_P·θ^m_u(v) + r_v with |r_v| ≤ 2⁻²⁴·|t_u(v)|, so for any v and v′,
Tq_u(v) − Tq_u(v′) = t_u(v) − t_u(v′) + a_P·(θ^m_u(v) − θ^m_u(v′)) − r_v + r_v′ ≤ R_u + |a_P|·θ^max_u + ρ_u, the stored
entries lying in [0, θ^max_u]. A maximum and a sum of sums are at most the sums of the maxima and of the sums, which
gives (a) and (b) from the step rules, |a_P| ≤ |α|·σ_m,P·(1 + 2⁻²⁴). (c) multiplies by half the unit count. ∎

What this buys. At the randomised levels the proposal's grid term is never more than what today's bound already pays.
At the deterministic levels it can exceed today's by at most |α|·(U_ℓ·σ^m_int/2 − Σ n_P·σ_m,P/2). Since today's δ_ℓ is
at least |α|·Σ n_P·σ_m,P/2 and σ^m_int ≤ 2.02·max_P σ_m,P, the ratio δ^g_ℓ/δ_ℓ is, up to the float terms, at most
2.02·max_P σ_m,P/σ̄_m, with σ̄_m the mean of the centre steps over the units through ℓ: about 2 when the parts' steps
are equal, whatever the query. The float terms compare as follows: the per-unit magnitude term of the group's table is
no larger than the cluster's (|a_P|·θ^max_u + max|t_u| ≥ max|Tq_u| up to rounding); the term 3·2⁻²⁴·65,536·σ per unit
grows with the step; the offset's term 4·2⁻²⁴·|off| has no fixed relation; and the centre table's float allowance
(4 to 8% of err_m at the first level on LAION and glove, the rest being its grid) disappears. Nothing here bounds the
*relative* change of a row's half-width: when the query lies along α times the centre, X_ℓ tends to 0 with the offset
while the group's table error stays in proportion to the query. That is the regime of Proposition 1.6.8 (iii), where
today's bound is already many steps a unit, and it is where the measurements below find the only large relative changes.

*Measured* [measured]. On LAION and glove the change in width is below anything a timing could resolve: with a scalar
per part, half-widths move by at most 0.06% on average and the rows a level passes by at most 0.1%; with one scalar a
level the κ-rounding term adds up to 0.4% on average at the last level and up to 0.44% of the rows. Datasets, sizes and
scripts are in §6; the tables are `cheap-open/out/tables.md`.

**Table R3. Steps and table-error bounds, proposal over today, per (query, cluster) pair.**

| query set | α: median (range) | integer step σ^g/σ: median, p99, max | δ^g_ℓ/δ_ℓ at each deterministic level: median (max) | block bound e^g_j/e_j at the last level: median (max) | largest sum of largest entries (limit 2,080,768) |
|---|---|---|---|---|---|
| LAION, OOD (text prompts) | 0.20 (−0.09 to 0.76) | 1.23, 2.32, 4.27 | 0.68 (1.00); 0.85 (1.42) | 0.92 (1.000) | 1,962,393 |
| LAION, image queries (held out) | 0.62 (−0.06 to 1.37) | 1.87, 4.76, 10.61 | 0.87 (1.00); 1.13 (1.67) | 0.78 (0.999) | 1,298,841 |
| glove, item queries (held out) | 0.63 (−0.31 to 1.72) | 1.36, 2.78, 7.26 | 0.74 (1.00); 0.90 (1.55) | 0.81 (1.000) | 2,076,617 |
| LAION, corpus rows as queries | 0.66 (−0.02 to 1.38) | 1.81, 5.45, 8.51 | 0.85 (1.00); 1.07 (1.62) | 0.78 (0.999) | 1,575,756 |
| glove, corpus rows as queries | 0.64 (−0.18 to 1.67) | 1.28, 2.81, 4.16 | 0.74 (1.00); 0.90 (1.36) | 0.82 (0.999) | 2,024,384 |
| LAION, a centre's direction | 0.76 (0.10 to 1.72) | 2.20, 17,385, 66,281 | 0.92 (1.00); 1.19 (1.86) | 0.71 (0.977) | 826,739 |
| glove, a centre's direction | 1.02 (−0.36 to 2.25) | 1.68, 16,238, 63,993 | 0.85 (1.00); 1.03 (1.78) | 0.78 (0.999) | 1,805,906 |
| LAION, constructed | 0.22 (−0.04 to 1.41) | 0.34, 1.71, 2.28 | 0.16 (1.00); 0.22 (1.17) | 0.90 (0.999) | 2,076,623 |
| glove, constructed | 0.42 (−0.57 to 1.29) | 1.03, 2.43, 4.26 | 0.75 (1.00); 0.85 (1.36) | 0.87 (1.000) | 2,076,620 |

The group's integer step is 1.2 to 1.9 times the cluster's at the median and up to 11 times on real queries, yet its
bound δ^g_ℓ is usually the smaller at the first level. Today's bound pays two grids, the cluster's and the centre
table's (|α|·err_m is 46 to 54% of δ_ℓ at the first level, at the median, on the three real query sets); the proposal
pays one, on a step that Proposition C7 bounds by their sum and that is in practice well below it. For a query along a
centre the cluster's own step collapses (ratios to 66,000) and the bounds still differ by less than a factor 2, as
Proposition C7 says.

**Table R4. A row's half-width, proposal / today − 1, in per cent: mean (largest single row) over the rows entering
each level in today's exact cascade. Levels 0 and 1 are deterministic (LAION has four randomised levels, glove two).**

| query set | form | level 0 | level 1 | level 2 | level 3 | level 4 | level 5 |
|---|---|---|---|---|---|---|---|
| LAION, OOD (text prompts) | per part | −0.0014 (−0.000) | −0.0013 (+0.003) | −0.0020 (+0.004) | −0.0057 (+0.009) | −0.0160 (+0.019) | −0.0608 (+0.045) |
| | one scalar | as above | as above | −0.0006 (+0.070) | +0.0164 (+0.620) | +0.0007 (+0.353) | +0.0083 (+1.783) |
| LAION, image queries (held out) | per part | −0.0017 (−0.000) | +0.0028 (+0.029) | +0.0026 (+0.038) | +0.0029 (+0.097) | −0.0014 (+0.200) | −0.0085 (+0.503) |
| | one scalar | as above | as above | +0.0079 (+0.366) | +0.0818 (+2.989) | +0.0705 (+2.425) | +0.3571 (+7.732) |
| glove, item queries (held out) | per part | −0.0033 (−0.000) | −0.0031 (+0.099) | −0.0107 (+0.234) | −0.0441 (+0.902) | – | – |
| | one scalar | as above | as above | +0.0305 (+2.850) | +0.0646 (+4.947) | – | – |
| LAION, corpus rows as queries | per part | −0.0020 (−0.000) | +0.0025 (+0.022) | +0.0020 (+0.029) | +0.0011 (+0.072) | −0.0073 (+0.147) | −0.0249 (+0.389) |
| | one scalar | as above | as above | +0.0086 (+0.287) | +0.1048 (+2.482) | +0.0759 (+1.554) | +0.3719 (+5.104) |
| glove, corpus rows as queries | per part | −0.0034 (−0.000) | −0.0038 (+0.046) | −0.0130 (+0.166) | −0.0557 (+0.513) | – | – |
| | one scalar | as above | as above | +0.0360 (+1.929) | +0.0676 (+4.303) | – | – |
| LAION, a centre's direction | per part | −0.0043 (−0.000) | +0.0233 (+8.3) | +0.0401 (+15.9) | +0.1401 (+25.7) | +1.80 (+32.2) | +7.82 (+41.8) |
| | one scalar | as above | as above | +0.116 (+107) | +1.95 (+606) | +9.73 (+205) | +53.7 (+511) |
| glove, a centre's direction | per part | −0.0074 (−0.000) | +0.0090 (+15.6) | +0.105 (+41.6) | +2.15 (+47.8) | – | – |
| | one scalar | as above | as above | +1.08 (+296) | +13.4 (+396) | – | – |
| LAION, constructed | per part | −0.0034 (−0.000) | −0.0056 (+0.001) | −0.0078 (+0.001) | −0.0185 (+0.002) | −0.0510 (+0.003) | −0.1527 (+0.004) |
| | one scalar | as above | as above | −0.0059 (+0.189) | +0.0148 (+1.676) | −0.0298 (+0.783) | −0.0565 (+2.986) |
| glove, constructed | per part | −0.0031 (−0.000) | −0.0053 (+0.030) | −0.0172 (+0.070) | −0.0713 (+0.242) | – | – |
| | one scalar | as above | as above | +0.0155 (+1.058) | +0.0026 (+2.531) | – | – |

The reason the numbers are so small is in the shares of today's half-width (exact-cascade rows, mean; full table in
`out/tables.md`): the table-error term is 4·10⁻⁵ to 3·10⁻⁴ of the half-width at the deterministic levels and 2·10⁻⁵ to
2·10⁻³ at the randomised ones; the κ-rounding term is 10⁻⁴ to 1.1·10⁻² and rises by a tenth to a half when bounded by
parts. For a query along a centre the cluster's own half-widths are tiny, the table terms are 5% of them at the last
level today, and the κ-rounding term bounded by parts multiplies a row's half-width by up to 7; with a scalar per part
the largest increase is 42% (LAION) and 48% (glove), and the rows left for their stored vectors rise by 1.5% and 0.3%.

**Table R6. Rows entering the levels, summed over the pairs, in cascades simulated at the true k-th best score:
today's count, then the ratio to it of the per-part form and of the one-scalar form. "Levels" is the range of the
ratio over the levels after the first; "vectors" the rows left for their stored vectors. Exact cascade (certified
widths), and approximate cascade (level width at ψ = 4.5, randomised dial min(1, ψ/c_ℓ)).**

| query set | candidates | exact, levels: per part; one scalar | exact, vectors: today; per part; one scalar | approximate, levels: per part; one scalar | approximate, vectors: today; per part; one scalar |
|---|---|---|---|---|---|
| LAION, OOD (text prompts) | 20,194,712 | 0.9994 to 1.0000; 1.0000 to 1.0005 | 32,341; 0.9993; 1.0004 | 0.9994 to 0.9998; 0.9997 to 1.0003 | 16,774; 0.9995; 1.0001 |
| LAION, image queries (held out) | 20,906,619 | 1.0000 to 1.0001; 1.0000 to 1.0027 | 12,322; 0.9995; 1.0036 | 0.9997 to 1.0003; 0.9997 to 1.0020 | 8,015; 0.9998; 1.0044 |
| glove, item queries (held out) | 44,807,772 | 0.9997 to 0.9999; 0.9999 to 1.0012 | 15,047; 0.9995; 1.0011 | 0.9997 to 0.9998; 0.9997 to 1.0007 | 10,139; 0.9991; 1.0006 |
| LAION, corpus rows as queries | 1,921,474 | 1.0000 to 1.0002; 1.0000 to 1.0029 | 2,889; 0.9990; 1.0024 | 0.9997 to 1.0004; 0.9997 to 1.0026 | 1,934; 1.0000; 1.0021 |
| glove, corpus rows as queries | 4,224,733 | 0.9997 to 0.9999; 0.9999 to 1.0015 | 2,710; 0.9996; 1.0015 | 0.9995 to 0.9998; 0.9995 to 1.0008 | 1,864; 0.9989; 1.0011 |
| LAION, a centre's direction | 146,899 | 1.0000 to 1.0006; 1.0000 to 1.0046 | 535; 1.0150; 1.0299 | 0.9999 to 1.0010; 0.9999 to 1.0051 | 467; 1.0021; 1.0086 |
| glove, a centre's direction | 483,990 | 0.9992 to 1.0002; 0.9998 to 1.0051 | 648; 1.0031; 1.0139 | 0.9997 to 1.0022; 0.9997 to 1.0066 | 537; 1.0037; 1.0093 |
| LAION, constructed | 1,799,202 | 0.9985 to 1.0000; 0.9990 to 1.0001 | 31,682; 0.9958; 0.9990 | 0.9984 to 0.9997; 0.9991 to 0.9999 | 11,008; 0.9977; 1.0003 |
| glove, constructed | 4,372,307 | 0.9997 to 1.0000; 0.9998 to 1.0005 | 3,192; 0.9997; 1.0000 | 0.9994 to 0.9997; 0.9996 to 0.9999 | 2,070; 0.9986; 1.0000 |

In bits of width the per-part form costs less than 10⁻⁴ bit on average at every level on real queries (its largest
mean increase is 0.003%), and the one-scalar form at most 0.005 bit on average at the last level (log₂ 1.0036).
Neither can decide whether the change is worth building. The choice between the two forms is a choice of bytes against
0.1 to 0.4% of the rows of the last levels.

**What would have to be measured** on a prototype, since the cascades above are simulated: (1) the reader's own counts
of rows entering each level (`Stats::enter`) with and without the change, in exact mode and in approximate mode at
matched recall, on LAION text and image, glove and yahoo; (2) recall at fixed ψ, which may move either way by a few
parts in 10⁴; (3) the cost per candidate of fetching the stored scalars and of the per-level thresholds, in place,
because that cost, not the width, is what the saving of an opening is spent on; (4) the same at 4,000 rows a cluster
and on an index with few groups, where a group's step covers more clusters.

## 6. The numerical attack

The attack has three parts: a harness on real indexes that compares the proposal with today's reader row by row
against an f64 reference; the proposed integer rule run with the library's own threshold and margin routines and
checked against the real certificate; and an exact-rational model of Theorem C3 with controls. Nothing was found
against the repaired statements. The accounting as listed in RESULTS §4.3 was broken (verdict 5).

**The harness** [measured; `cheap-open/harness/cheap.rs`, a mode added to a private copy of `liminal-cli` (the library
itself unchanged, so the saved indexes open as built); `run_all.sh`, `run_final.sh`; summaries by `summarise.py` and
`tables.py`, outputs `out/summary_all.txt` and `out/tables.md`; core 0, one thread, AVX-512 build]. Indexes: private
copies of the open-cost study's `laion_pc1000_s0` (999,448 × 512, 999 clusters, 8 groups, 2 + 4 levels of 32, 32, 48,
76, 120 and 204 units in 1, 1, 1, 3, 3 and 4 parts) and `glove_pc2000_s0` (1,183,514 × 100 padded to 128, 592 clusters,
237 groups, 2 + 2 levels in 1, 1, 3 and 2 parts), seed 0, one build each. Query sets: 1,000 text prompts (OOD) and
1,000 held-out images on LAION, 1,000 held-out items on glove, each against its 16 nearest clusters by centre score and
2 far ones; and three constructed sets of 300 queries, each against the cluster it was made from, its 4 nearest and
2 far ones: a cluster's centre direction; a corpus row; and a centre with the basis vectors of the deterministic
levels' coordinates projected out, which makes the group's deterministic tables vanish up to the query's f16 rounding
while α stays ("constructed" in the tables). For each (query, cluster) pair and every row of the cluster the harness
computes: the ideal sums S^q_P and S^m_P in f64 on the f32 weights (verify mode's reference); today's tables
(`combine_lut` at the cluster's α, on the integer
step and on per-part steps); the group's tables (`combine_lut` at α = 0, on `enable_int`'s step at α = 0 and on per-part
steps); the stored constants in f32; the library's own intervals and block state at each randomised level
(`run_cluster` in interval mode with verify on, threshold NaN so that nothing is decided); and both cascades at the
true tenth-best score, with the level width of approximate k-NN computed as `KnnReader::width` computes it at ψ = 4.5.
The library's verify mode found 0 violations of its own intervals in these runs.

**Table R1. Soundness of the table sums: the worst |computed − ideal| / bound over every row; at most 1 is sound.**

| query set | pairs; rows × levels checked | today, integer step | proposal, integer step (C2, C4) | as listed in §4.3 (centre part from the stored tables, no \|α\|·err_m) | pairs with a row outside, as listed | today, per-part steps | proposal, per-part steps (C5) |
|---|---|---|---|---|---|---|---|
| LAION, OOD (text prompts) | 18,000; 122,334,618 | 0.42 | 0.47 | 1.31 | 9 | 0.68 | 0.72 |
| LAION, image queries (held out) | 18,000; 131,778,858 | 0.42 | 0.55 | 0.81 | 0 | 0.66 | 0.72 |
| glove, item queries (held out) | 18,000; 180,088,080 | 0.42 | 0.50 | 0.85 | 0 | 0.83 | 0.90 |
| LAION, corpus rows as queries | 1,836; 12,440,322 | 0.36 | 0.46 | 0.79 | 0 | 0.60 | 0.67 |
| glove, corpus rows as queries | 1,848; 16,997,612 | 0.38 | 0.47 | 0.68 | 0 | 0.82 | 0.90 |
| LAION, a centre's direction | 1,804; 12,507,018 | 0.44 | 0.54 | 0.65 | 0 | 0.61 | 0.74 |
| glove, a centre's direction | 1,801; 16,864,052 | 0.44 | 0.50 | 0.71 | 0 | 0.82 | 0.90 |
| LAION, constructed | 1,834; 10,798,614 | 0.33 | 0.83 | 18,152.75 | 936 | 0.69 | 0.85 |
| glove, constructed | 2,016; 17,531,636 | 0.41 | 0.51 | 1,355.47 | 50 | 0.85 | 0.89 |

Proposition C2 (a) was checked on the way: for the 8,300 (query, group) pairs of the three real query sets that
have more than one cluster among the 54,000, the group's step, offsets, bounds and per-part steps came out bit for bit
the same from every cluster's call, each made with a different centre table as the ignored argument.
A by-product: today's bound of Proposition 1.6.8 (ii), which the notes have from a model only, held on every row
here, with a worst ratio of 0.44 on the integer step and 0.85 on per-part steps over 5.2·10⁸ (row, level) pairs.
The proposal's worst ratios are a little above today's because its bound is smaller, not because its error is larger.
They approach 1 where they should: for parts of few units, and for constructed queries whose unit ranges fall below a
step, where every unit rounds the same way. The column "as listed" is the falsification of verdict 5. It needs no
adversary: nine pairs of seven ordinary text queries, eight of them the nearest or second nearest cluster, with α
between 0.21 and 0.58, have a row beyond the bound. The stored centre table's rounding, summed over 32 units, reaches
about 5 of its standard deviations somewhere among 20 million rows, while the group's bound is 16 of its own, smaller,
steps.

**The integer rule, with the library's routines.** For each pair and deterministic level the harness computes
thresholds with `int_thresholds` from (η, ϖ̂_ℓ, c_in = t − tol + h_fix + |α|·ε_ϖ − q·m,
c_out = t − ψ_max·h_fix − |α|·ε_ϖ − q·m, σ^g), with ϖ̂_ℓ stored in f32 and ε_ϖ as in Proposition C4 (b), and margins
with `rtab` from (B^g_ℓ, δ^g_ℓ, σ^g). It decides every row by the exact integer compare on Θ^g, and checks each
decision against the real statement of §1.6 as
`check_det` does: est and hh in f64 from the ideal sum, IN ⟹ est − hh ≥ t − tol, OUT ⟹ est + ψ_ℓ·hh < t. Thresholds
used: the true tenth-best score, with tol = 0 and 10⁻³; and, for three rows of the cluster, the values of t at which
that row's own integer decision flips, in and out, with neighbours 1 and 4 ulps away. Both ψ = 1 and the level width
of approximate k-NN.

**Table R2. The proposed integer rule against the real certificate.**

| query set | decisions in | decisions out | not implied (in / out) | decisions within 10⁻³·hh of the certificate's edge |
|---|---|---|---|---|
| LAION, OOD (text prompts) | 607,604,010 | 676,734,919 | 0 / 0 | 5,367,048 |
| LAION, image queries (held out) | 661,566,105 | 774,068,162 | 0 / 0 | 3,357,965 |
| glove, item queries (held out) | 1,376,147,371 | 1,635,205,502 | 0 / 0 | 4,540,345 |
| LAION, corpus rows as queries | 62,744,380 | 72,103,903 | 0 / 0 | 329,877 |
| glove, corpus rows as queries | 134,021,735 | 152,580,280 | 0 / 0 | 438,922 |
| LAION, a centre's direction | 71,595,321 | 85,737,746 | 0 / 0 | 155,164 |
| glove, a centre's direction | 156,271,507 | 171,709,036 | 0 / 0 | 222,817 |
| LAION, constructed | 32,225,590 | 34,658,900 | 0 / 0 | 438,898 |
| glove, constructed | 134,168,190 | 153,479,036 | 0 / 0 | 497,869 |

In all, 6.99·10⁹ decisions, 15.3 million of them within a thousandth of the half-width of the certificate's edge, and
none not implied. This is the binary's `int_thresholds` and `rtab`, not a transcription; the compare is the exact
integer one, which Proposition 1.6.7 equates with the two-word compare.

**The model of Theorem C3** [model; `cheap-open/model_c3.py 300000 7`, exact rationals, output `out/model_c3.txt`].
Each trial draws a row and a query, places every error at the extreme its hypothesis allows and the threshold where the
integer test holds with equality or just fails. Result: 225,523 decisions, 126,017 of them within two steps of the
certificate's edge, the least margin 6·10⁻⁵ of a step, none not implied. Three controls each drop one ingredient and
are broken, as they must be: without |α|·ε_ϖ and |α|·ε_b, 265 decisions of 22,517 are not implied; with an uncarried
centre-table error (RESULTS §4.3 as listed), 628 of 22,575; with one threshold for every level, 16,221 of 22,384.

**Limits.** The cascades of §5 are simulated in f64 from the library's tables and state, at the final k-th best score
and not the reader's running one; they compare like with like but are not the reader's counts. One build and one seed
per corpus; LAION at 1,000 rows a cluster and glove at 2,000 only; yahoo not run. The harness was built for AVX-512
only. The float allowances that Proposition C5 inherits were not attacked beyond the library's own verify mode. The
binary-level check of Table R2 exercises realisation (b) of Proposition C4, the remainder stored in f32 with its
allowance in the thresholds; realisation (a), which §7 recommends because the per-part scalars are needed anyway,
differs only in where the allowance sits and is covered by the theorem and by the model, not by that check. The
harness's half-widths for the per-part form carry C5's float allowance with |b̂_P| in place of A_P and 2⁻²⁴ in place of
2⁻²³, and its ε_ϖ has 2⁻⁴⁴ where C4 has 2⁻⁴² (enough for the 64 units of the deterministic levels); the differences
are of order 10⁻⁶ of a half-width.

## 7. The smallest sound prototype

The form to build first is the per-part one (Proposition C5 with Theorem C3): it stores more than the minimum, but
every accumulator of the reader then holds what it holds today, so nothing downstream of the accumulators changes and
the width is today's. It needs no format change if the constants are computed when the index is opened. It should sit
behind a plan switch, off by default.

*At open, per cluster* (query-independent; about one table look-up per stored nibble, 512 a row on LAION):

1. For every level, part P and row x: b̂_P(x), the f32 nearest to Σ_{u∈P} L^m_u(v_u(x)) computed in f64 from `Cl2::wm`
   and the codebooks `ExpTab::e`. **Not from `Index2::ctab`.**
2. Per (cluster, level, part): A_P of Proposition C4, rounded up.
3. Memory: 4 B per (row, level, part): 52 B a row on LAION, 28 B on glove.

*In the reader, per (query, group)*, cached beside `GQ2::gtab`:

4. σ^g from `det_spans` at α = 0 by `enable_int`'s rule, once per group.
5. Per level, the group's quantised table: `combine_lut` at α = 0, on step σ^g for the integer deterministic levels and
   on per-part steps otherwise. **Two slots per deterministic level**, one per kind of step: the cache is shared by
   every cluster and every mode of a query, so the mistake of §1.9, defect 6, would no longer be unreachable.

*Per opened cluster*: no table and no step. Still per cluster: the centre products (α, dwa, nd), the margins, the level
width.

6. Margins `rtab` from (B^g_ℓ, δ^g_ℓ + |α|·Σ_{P through ℓ} ε_P, σ^g), ε_P = (2⁻²⁴ + 2⁻⁴²)·A_P.
7. Integer deterministic level ℓ: thresholds for the rows live at ℓ from ϖ̂ = m·r − η·Σ_{P through ℓ} b̂_P(x), formed in
   f64 inside the threshold routine, with its slack sized by |α|·(|m·r| + η·|Σb̂|) in place of |α·m·r|; `int_level`
   on the group's table, unchanged.
8. Float deterministic path and randomised levels: each part value becomes fl32(P^g − α·b̂_P(x)) by one `fnmadd` before
   it is added; the part's bound becomes err′_P of Proposition C5. Nothing else in `rand_half` changes.
9. Hand-over: fl32(B^g + σ^g·Θ^g − α·Σ_P b̂_P(x)) in f64, with the allowance of §4.4.
10. The scalars travel with the rows: read in place when the block is held in place, gathered and compacted with the
    survivors otherwise.

The one-scalar form (C6) and 16-bit storage are later economies; each needs its allowance carried (C3's ε_b or ε_ϖ) and
its width measured (Table R4).

## 8. Acceptance tests

An implementer should pass these in order; the first three come before any timing.

1. **The kernel bound, as a unit test** (beside `combine_lut_within_bound`, `kern.rs` line 1381): for random weights in
   the regimes of the kernel referee's `k4_tables.py`, plus w_q = α·w_m·(1 ± 10⁻³), plus w_q scaled by 10⁻⁴ and 10⁻¹²
   with α of order 1, plus |α| up to 30 and both signs, and for all 16 codes of every unit:
   |P^g − α·b̂_P − S_P| ≤ err′_P on per-part steps and |σ^g·Θ^g + B^g_ℓ − α·Σb̂ − ŝ_ℓ| ≤ δ^g_ℓ + |α|·Σε_P on the
   integer step, against an f64 reference. The test must fail if b̂ is taken from the stored centre tables without
   |α|·err_m; the constructed query of §6 is the sharpest case.
2. **The tables do not depend on the cluster**: `combine_lut` at α = 0 gives bit-identical tables for two different
   centre tables; the sum of the units' largest entries is at most 256·IHMAX.
3. **Verify mode**, switch on, through the public entries (threshold queries at the usual answer sizes, forced index
   path, and k-NN): `viol_det`, `viol_rand`, `cert_viol` and `imp_fail` all 0, on LAION text and image, glove and
   yahoo, and on the three constructed query sets of §6; with tol = 0 and tol > 0; with and without `out.iv`; on an
   AVX-512 build and on an AVX2 build. `check_det`'s reference (the f64 table sum on w_q − α·w_m) needs no change.
4. **Exact answers.** Threshold queries with tol = 0: the same row set as today's reader on every query and answer
   size, filtered and unfiltered, and as the f16 scan. Exact k-NN: the same k entity ids on every query. Two cautions
   on "identical". With tol > 0 the guarantee is S(t) ⊆ R ⊆ S(t − tol) and the rows in the band may differ: test the
   two inclusions, not equality. And `select_knn` returns +∞ as the score of a row certified without its stored vector
   (`q.rs` line 4321), so the scores and the order of the returned list can differ between two sound readers: compare
   id sets, and scores where both are finite.
5. **Rows.** `Stats::enter` per level within 0.5% of today's in exact mode on LAION and glove (§5 predicts 0.1%).
6. **Approximate mode.** Answers will differ on a few queries in a thousand (§4.6). Judge by time at recall 0.9 and
   0.95 over at least 5 interleaved passes; recall at fixed ψ within noise of today's.
7. **The opening**, measured in place with the study's counters: no cluster-table line, no integer-step line; the
   group's quantisation booked to group set-up; the candidates' line with the new fetches.
8. **The library's tests**, both builds, and the time of the exact modes within the bar of RESULTS §5.4 (iii) if the
   exact modes are switched over; if the switch is given to the approximate reader only, the exact modes are untouched.

## 9. Two remarks on the bars of RESULTS §5.4

These are not about soundness. They are about what the prototype can be held to.

**Bar (i), "an opening ≤ 600 u on LAION".** Table 1C lists an opening's lines. Subtracting the integer step and the
tables from each row leaves 598 to 943 u: 598 to 819 u on LAION at 1,000 and 2,000 rows a cluster, 806 to 943 u at
4,000 rows, 651 to 665 u on yahoo, 606 to 735 u on glove. Only one of the 18 rows is at or below 600 u before the
change adds anything, and it adds the per-level thresholds, the fetches of the stored scalars and its share of the
group's quantisation. §5.3 (d) itself says "about 500 to 800 u". The bar should be restated as the two lines removed,
for instance "the opening falls by at least 85% of today's table and integer-step lines", or 600 u should be reached
with the study's other options (the reused sorted range is worth 70 to 90 u).

**The saving is amortised over the clusters of a group.** The group's quantised tables cost about what one cluster's
tables cost today, once per (query, group, level). A query opens 3 to 11 clusters per group set up on LAION (Table 1B:
3 to 7 for image queries, 6 to 11 for text), so two thirds to nine tenths of the table line goes. On glove under the
rule's 237 groups it opens 1.1 to 1.7, so most of the table line stays, booked to group set-up, and the saving there
is the integer step. The gain on glove depends on the group rule of §4.1 being changed first.

The cost of the change per candidate decides its net gain: [model] a LAION opening at 2,000 rows a cluster has about
2,000 candidates at level 0, 290 at level 1 and 300 row-levels beyond, so the proposal adds one sequential fetch per
candidate, one threshold computation per level-1 survivor, and one fetch per part per surviving row-level. RESULTS'
0.2 to 0.4 u a candidate is plausible for the first two and was not measured for the third.

## 10. Not done

- No reader was changed and nothing was timed. Every cost statement here is [model] or quoted.
- The float allowances of the built reader (1.2.3's named gap) and the first-order status of Lemma 1.6.2 are inherited,
  not closed.
- Storage in 16 bits, and the one-scalar form's stored upper bound Ξ̂, were analysed (C3, C6) but not exercised.
- Inserts, deletes and compaction: the stored scalars are functions of a row's codes and its cluster's centre, so they
  must be rewritten wherever codes are; not examined further.
- The sub-cell designs of §5.3 (b) and (c) were not refereed.

## Notes for the editor

1. RESULTS §4.3 calls s "per (query, cluster)"; it is σ_m, per (cluster, level, part) and stored (§1.3).
2. RESULTS §5.4, bar (i), is tighter than Table 1C allows (§9).
3. Today's δ_ℓ at the first deterministic level is about half |α|·err_m (median 46 to 54% on the three real query
   sets), and err_m there is 92 to 96% grid, n_p·σ_m/2. So today's combined table pays two grids of comparable size,
   which is the loss of tightness of Proposition 1.6.8 (iii) in its everyday form.
4. `knn2` can return +∞ scores (acceptance test 4). This is existing behaviour and is only recorded here.

## Symbols

The symbols of chapters 0 and 1 (§1.6) apply: α, η, m·r, q·m, h_fix, X_ℓ(c_ν), ψ_ℓ, ψ_max, tol, σ, θ_u(v), L_u(v),
t_u(v), B_ℓ, δ_ℓ, δ°_ℓ, Θ, Rin, Rout, T_in, T_out, K_in, K_out, est, hh, w_q, w_m, σ_m, n_p, err_q, err_m. This report
adds:

| Symbol | Meaning |
|---|---|
| L^q_u(v), L^m_u(v) | the ideal entries of unit u for the query's weights and for the centre's, in real arithmetic on the f32 weights; L_u = L^q_u − α·L^m_u |
| P, n_P | a part of a level (a deterministic level, or one block's units at a randomised level) and its number of units |
| S^q_P(x), S^m_P(x) | the sums of L^q_u and of L^m_u over the units of part P at the nibbles of row x |
| ŝ^q_ℓ(x), ŝ^m_ℓ(x) | their sums over the deterministic levels through ℓ; ŝ_ℓ = ŝ^q_ℓ − α·ŝ^m_ℓ |
| a_j, a^q_j, a^m_j | block j's accumulated table sum at a randomised level, and its query and centre parts |
| κ̂_j, dk°_j, dk_j | the decoded estimator scale of block j, its relative rounding, and dk°_j + 16·2⁻²⁴ (the code's `kap`, `dmxj`, `dk`) |
| ϖ_ℓ(x), ϖ̂ | the centre's remainder m·r − η·ŝ^m_ℓ(x) (at a randomised level, less Σ_j κ̂_j·a^m_j), and the reader's value of it |
| b̂_P(x), A_P, ε_P | the stored f32 value of S^m_P(x); the largest sum of absolute field contributions of part P over the cluster's rows; the allowance (2⁻²⁴ + 2⁻⁴²)·A_P |
| ε_ϖ, ε_b | allowances for ϖ̂ in score units (carried by the thresholds) and in table units (carried by the margins) |
| σ^g, θ^g_u, μ^g_u, B^g_ℓ, δ^g_ℓ, Θ^g, S^g, M^g | the step, entries, unit minima, offsets, bound and accumulator of the group's table, and the sum and largest of its unit ranges |
| P^g(x), P^g_max, err^g_P, err′_P, v_P(x) | a part's value from the group's table, a bound on its magnitude, its bound, the proposal's bound for the corrected value, and the corrected value fl32(P^g − α·b̂_P) |
| Ĝ_ℓ(x), Ξ̂_ℓ(x) | the one-scalar form's stored Σ_j κ̂_j·a^m_j and its companion bound on Σ_j dk_j·\|κ̂_j·a^m_j\| |
| a_P, θ^max_u, σ^m_int, R_u, R^q_u, ρ_u | fl32(α·σ_m,P); the largest stored centre entry of unit u; the step the centre's tables would take on the integer path; the ranges of the cluster's and of the group's entries of unit u; 2⁻²³·max\|t_u\| |
| u (in "598 to 943 u") | the open-cost study's unit, one first-level row read |

## Files

- This report: `theory/program/less-work/referee/referee-cheap-open.md`.
- `cheap-open/harness/cheap.rs`, `cli.diff`, `run_all.sh`, `run_final.sh`: the harness (a mode `cheap` of a private copy
  of `liminal-cli`; build with `cargo build --release -p liminal-cli` after applying `cli.diff` and adding `cheap.rs`).
- `cheap-open/summarise.py`, `tables.py`, `model_c3.py`; outputs `cheap-open/out/summary_all.txt`, `tables.md`,
  `model_c3.txt`.
- Scratch (not kept under the repository): `/home/user/liminal-data/work/referee-cheap-open/` holds the private index
  copies (vectors by link to the open-cost study's files, read only), the build and the harness's records
  (`out/*.jsonl`, one line per (query, cluster) pair).
