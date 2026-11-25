# Referee's report on proposal 08 (`proposals/08-small-cells.md`) and on its gate (`gates/small-cells/`)

25 November 2026. Independent referee; no part in the proposal or in the gate, and the first reader of the proposal
after its author.

**Read.** `theory/README.md`; `00-notation.md`; chapter 6, §6.11 (the law and its fit), §6.19 to §6.23 and the Open
list; proposal 08 in full with its §7; `08-small-cells-TESTS.md`; the gate's `RESULTS.md` (as it stood at 08:29 UTC,
read again before this report was closed: §7 says what had changed), `NOTEBOOK.md`, the scripts `common.py`,
`accum.py`, `analyse_m1.py`, `leaveout.py`, `extras.py`, `subq.py`, `compose.py`, `model_m2.py` and the CSV files
under `out/`; the static-floor referee's report (Summary, §6 with Theorem U, §7 with Proposition W, §8); the
adaptive referee's Summary; the open-cost study's `RESULTS.md` §0, §1.1 to §1.3 and §5; `toys/p08/floors.py` and
`composed_G.out`. Not read: `toys/p08/composed.py` and `cost.py` (their outputs are taken from the proposal), the
gate's `exact.py` and `variance.py`. Measurements 5 and 6 of the gate (why sub-centres helped little in gate A; the
exact modes) are not refereed here.

**Run.** Nine scripts and a helper under `referee/small-cells/` (§9), each on core 1 with one thread. They read the prepared
corpora and the gate's working files (its nested partitions and per-cell statistics, seed 0) and write only to the
referee's scratch directory. Corpora: yahoo (677,305 × 384, item queries held out, in-distribution) and LAION
(999,448 × 512; image queries held out, in-distribution; text queries, OOD: captions against images). Every count is
of the gate's idealised reader (whole cells, exact scores inside a read cell, the same number of cells for every
query, linear interpolation to a mean recall@10 over 1,000 queries), with its `curves` and `at` copied. Nothing was
run on glove. The proposal, the gate's files and the chapters were not edited, and no git command was used.

**Sources opened.** Baranchuk, Babenko and Malkov, arXiv:1802.02422, through a fetch of the ar5iv HTML and a model's
answers about it, not page by page: the sub-centroids c + α(s_l − c), L = 64 sub-regions, "the search process could
filter out up to half of the subregions without accuracy loss", and Table 2's average distance 0.321 for a
multi-index of 2²⁸ cells against 0.315 for 2¹⁸ free cells are as the proposal quotes them. Nothing else was opened.
A citation below is [cited] only for that paper and [cited, unchecked] otherwise.

**Tags.** A statement or proof written in this report is [proved, unrefereed] and marked "(referee's)". A number
from quadrature is [computed], from a simulation of model T [model], and from the corpora [measured] with the
script named. Local symbols are in §10; the proposal's symbols (b, b₀, F, λ, ρ_e, ϑ_c, ϑ_ex, ϑ_key, ϑ_het, κ_g) keep
their meaning.

## Summary

**The proofs stand; the model they live in does not describe what decides the rows.** No statement that the
proposal tags [proved, unrefereed] is wrong. Three need a repair of wording (Corollary 2.3's display, Proposition
3.3's hypothesis, a hypothesis of Proposition 2.1 that is used and not stated). Proposition 2.2 sits on its floor
in a simulation of 3,000 trees and is not beaten by three adaptive readers (§1). The proposal's tables of B_leaf
reproduce to 0.1%.

**1. Why the variance ledger fails (§2.5 against measurement 3).** Proposition 2.6 is correct and says less than
its heading: it compares two upper bounds, in a pair model that has no parents. The measured loss comes from two
hypotheses of model T that Propositions 2.2 and 3.3 use when they turn a share into rows, and both fail in the
direction that favours free cells (F1) [measured, `r1_structure.py`, five settings on two corpora]:

- *One share for every parent.* The share of a parent's score variance that its cells explain is not the same in
  the parents a query reads as in the corpus. In the query's best parent, free cells explain 1.2 to 1.6 times their
  corpus-wide share; the shared-codebook key explains 0.76 to 1.12 times its own. The ledger is a row-weighted mean
  over all 339 or 500 parents of each query, of which the query opens 5 to 13. Restricted to the best parent, the
  ledger's λ falls from 0.58 to 0.44 on yahoo and from 0.81 to 0.57 on LAION image queries (31 rows), and the
  membership ratio from 1.02 to 0.83 where the gate found the shared cells explaining *more* variance than free
  cells.
- *Cells of one size.* A shared codebook cuts unequal cells (coefficient of variation of the size 1.1 against 0.6
  to 0.8 at 31 rows), and the answers lie in the large ones: an answer's cell holds 84 to 102 rows against 44 to 54
  for free cells of the same nominal size, and even the clairvoyant order reads 1.6 to 1.8 times the rows.

Normality is not what separates the systems: the regression of a cell's key on a row's score inside a parent is
within 0.65 to 1.08 of linear at the answers, for both. So the statement to withdraw is §2.3's "if μ_cell − κ is
uncorrelated with κ, Proposition 2.2 applies with ϑ′ = ϑ_key", and with it bar S1 (c): uncorrelated on average is
not independent of the parent's rank.

**2. The noisy-key law (§2.2 against S4 (a)): the proposition is right and the test mis-applied it.** The test adds
noise of variance ρ_e times the row-weighted variance of the offsets over *all* cells. On yahoo the offsets'
variance in the query's best parent is 3.6 to 4.1 times that mean, so the noise ratio where the read happens was a
quarter of the nominal one. With the noise scaled to each parent's own offsets the share of the log gain kept is
0.82, 0.72, 0.55, 0.38, 0.23 at ρ_e = 0.25 to 4 (31 rows) against the predicted 0.80, 0.67, 0.50, 0.33, 0.20: within
0.02 to 0.055, with or without memory in the keys. On LAION the ratio is 1.8 to 1.9 for image
queries and 2.3 to 2.5 for text queries, and the excess with the gate's scaling is within 0.05 and up to 0.11; per
parent the law holds within 0.045 on both (F2) [measured, `r2_noise.py`].

**3. Memory (§2.4 against S3).** Lemma 2.5 is arithmetic and correct, and its prediction for the bar came true.
The agreement of the measured shift with the predicted range is partly a coincidence of units: the gate
standardises by the corpus-wide spread of the offsets, which on yahoo is half the spread inside the answer's parent.
In the lemma's own units the shift is 0.20 (mean) and 0.14 (median) of a standard deviation at 31 rows and 0.08 and
0.06 at 125, against 0.2 to 0.3 and 0.05 to 0.1 predicted; the inputs were off both ways (on yahoo ζ is 2.8 to 3.0,
not 3 to 4, and an answer-holding cell holds 1.6 to 1.8 answers, not one). A Gaussian model with the cell's sample mean as its
key (Proposition A, referee's) gives leave-out over exact rows of 1.16, 1.04, 1.01 at 31, 125, 500 rows where
yahoo measures 1.33, 1.09, 1.03: real answers are further out than normal ones.
*Leave-out is the right correction for a shared description and over-corrects for a private one, by little.* A
product-quantiser code of a cell's own mean keeps 7 to 34% of the exact mean's memory at 32 to 256 bits; coding the
leave-out mean instead costs 2 to 11% more rows at 31 rows and at most 1% at 125 (F3) [measured,
`r3_codedmemory.py`]. The bracket for a B-bit code of the mean is therefore narrow and is measured: 3,600 to 3,967
rows at 256 bits and 5,072 to 5,343 at 128 on yahoo, where infinite precision gives 2,368 (all memory) to 3,150
(none). Proposition B (referee's) gives the bracket in the model, and shows that beyond about 40 to 60 bits a
description may know more about a cell's rows than its exact mean does, but only by describing rows.

**4. What survives.** The negative verdict on shared-codebook, multi-index and two-stage cells is supported: three
seeds, two corpora, in and out of distribution, a factor 1.8 to 3.1 against free cells with keys that carry no
memory; my refit reproduces the gate's rows within 2 to 9%; and F1 gives a mechanism that is structural, not a
matter of tuning. The positive verdict, "a private 16 to 32 B code per cell works", is supported **in rows,
against the 2,000-row parents**, and is weaker than the gate's summary reads:

- it was measured on yahoo only, one seed, with a code whose per-query tables cost 256 centre scores and are not
  in its count, and with no spread on the key; I repeated it on LAION, with 16-word tables and with the parent's
  spread (F3, F5);
- against the parents' own order with a spread, which is what the index has, 256-bit codes at 31 rows read 3.7, 1.9
  and 1.1 times fewer rows (yahoo, LAION image, LAION text) as the gate measured them, and 3.9, 3.3 and 2.1 times
  fewer once the coded key carries its parent's spread, which costs nothing new;
- **against plain flat clusters with their own spread the gain is a change of cell size, not of kind**: a 31-row
  cell with a 32 B code reads the rows of a flat cluster of 150 to 200 rows in distribution and of about 350 rows
  for OOD text, and a 125-row cell with the same code those of a flat cluster of 500 rows or a little more;
- the reader opens 35 parents on yahoo, 62 on LAION image queries and 211 on LAION text queries with the gate's
  lazy policy; a policy that fixes the parents opened needs 8 to 12 in distribution and 24 for OOD text, about
  twice the flat order's, at 7 to 13% more rows (F5).

The decision rests on reader costs that neither the proposal nor the gate has: an opening, a cell read inside an
opened parent, and the centre scan. The proposal's 300 and 16 row reads for an opening come from a constant that
is not an opening (open-cost study, §0); measured in place it is 940 to 2,320 first-level row reads, a few hundred
candidate rows. In a count with those costs taken from the open-cost study [model on measured counts, F5], 31-row
coded cells come out between 0.6 and 1.35 of the best flat size if a cell read inside an opened parent costs about
ten rows, and between 1.05 and 1.9 if it costs what it does today. So what survives is the open-cost study's
conclusion, not the gate's: the code is the best key found for small cells, and no design built on it is shown to
beat plain smaller clusters; the parent and the run must be made cheap first, and at today's costs nothing below
the best flat size pays. On glove the prize itself is 2.3, 2.0 and 1.4 times at 31 rows without memory (the gate,
added while this report was written), so there is little for any key to reach.

**5. Known against new.** Nothing in §6 of the proposal that is tagged new is a new theorem, and the proposal says
so. Two items it calls new are restatements (Proposition 2.6 is the product form of the Gaussian bottleneck's
solution; Lemma 2.5 (a) is the leverage 1/b of a group mean). What is new is empirical and is the gate's: that the
exact-spread prize of small cells is memory, and that a group-shared residual codebook has a healthy variance
ledger and twice the rows.

**6. The gate is sound in method and careful about its own limits.** Its tables support its negative verdicts.
Nine figures or comparisons in its summary are not supported as written (§6); the two that matter are the "2.1 to
2.3 times below the parents" of the coded sub-centre (tables left out; 1.3 with them) and "data keep more than
Proposition 2.2 says" (an artefact of the noise's scaling).

Verdicts, one line each (details in §1):

| Statement | Verdict |
|---|---|
| Model 1.1; the calibration ROW ≈ 50; c_open = 300 or 16 row reads | a model; c_open rests on a misread constant and is 3 to 8 times too small in the unit that travels (§1) |
| Proposition 1.2 (when a cell pays) | correct; its use in §2.6 item 4 takes s for a parent read whole |
| Proposition 1.3 (the best flat size) | correct |
| Proposition 2.1 (the address floor) | correct; one hypothesis used and not stated (the description may not depend on the answer row) |
| Proposition 2.2 (a noisy key is a level) | correct in model T; on the floor in simulation; holds on data within 0.035 to 0.055 on three query sets when applied as stated |
| "the share of the log gain kept is λ" | a [computed] reading, within 0.02 at the proposal's parameters, between 0.08 below λ and 0.01 above elsewhere; not a theorem |
| Corollary 2.3 (bits for a described offset) | correct with repair: λ ≤ 1 − D(B)/Σγᵢ; the display mixes two meanings of ρ_e; its numbers use the repaired form; contradicted on data by a factor 5 to 10 in bits |
| Identity 2.4 (the ledger) | correct; its use to predict rows fails (F1) |
| "if μ_cell − κ is uncorrelated with κ, Proposition 2.2 applies" (§2.3) | gap named: needs independence of the parent's value and one variance in every parent; both fail on data |
| Lemma 2.5 (a), (b) (memory) | correct; "not available to an index" holds for the exact spread only (Proposition B) |
| Proposition 2.6 (product cells in the information bound) | correct as an inequality between bounds; the heading "the price of structure in a Gaussian model is nil" is not proved and its own toy shows 1.2 to 1.4 |
| Model 2.7 | untested |
| §2.6, the decision on chapter 6's item 10 | "false as a statement about ranking": supported (yahoo and LAION image). "True of that code at that scale, and only there": not shown. Item 2 untested; items 3 and 5 contradicted by measurement |
| §3.1 (the positional budget) | the arithmetic is right; the reading of the leaves' tie is a model |
| Proposition 3.3 (the leaf floor applies to composed cells) | correct with repair (the error must be independent of the key, not of the offset); a statement of the model, which S1 (c) refutes as a description of data |
| §3.4 (what the floor allows) | the table reproduces; "a composed key at λ = 0.6 to 0.85 reads 3.1 to 5.0 times fewer" is refuted by measurement (1.7 to 2.3) |
| Proposition 4.1 (the exponent) | correct; its input u is inflated by memory below about 250 rows a cell |
| §4.4, the predicted bill and the prediction to hold against a build | superseded: κ_g measured at 0.29 (composed) to 0.52 (256-bit codes) where 0.4 to 0.6 was assumed, and c_open as above |

## 1. Verdict per statement

Each entry: the statement, the proof, the attack, the verdict.

**Model 1.1 and the cost of opening a parent.** The bill is a model and is tagged so. Its fourth term was added
from a constant in the gate's notebook, 8.1 µs "a cluster opened on the index path", divided by 0.022 to 0.031 µs
"a row". The open-cost study (§0) read the code: the 8.1 µs is the intercept of the library's cost model, not an
opening, and the divisor is the fitted cost of a row's whole path, not a first-level row read. Measured in place,
an opening is 940 to 1,130 u on glove, 1,510 to 2,320 u on LAION and 1,680 to 1,870 u on yahoo, with u one
first-level row read [measured by the open-cost study, §1.1]. A candidate row costs 3.5 to 5.5 u in its levels
(§5.1 of that study), so in candidate rows an opening is about 170 to 660, not 16, and at the top of that range
twice the proposal's 300. Every time figure of §4.4, the answer 3 at the head of the proposal and §7 item 6 rest on the
misread constant. The direction of the proposal's conclusion ("the lever small cells need is a cheaper parent") is
right and is stronger than it wrote. The calibration ROW ≈ 50 was not recomputed here. **A model; one input
superseded.**

**Proposition 1.2** (when a cell pays). The proof is three lines of arithmetic and is right; the figures 40 to 56
rows (bytes), 14 to 20 (time), 170 to 280 and 60 to 100 follow from c_key = 512/18.5 and 512/50 with s = 0.3 to 0.5.
*Attack:* none possible on the algebra. On its use: §2.6 item 4 says a coded sub-centre read as a row "adds 3% to
the rows of an opened parent", which is F keys against b₀ rows, the cost against a parent read whole. Against the
rows the reader does read, the gate's lazy policy forms 2,247 keys for 3,600 rows with 256-bit codes at 31 rows on
yahoo and 4,374 for 5,522 on LAION image queries, 0.6 to 0.8 keys a row; a policy that opens the best 12 parents
forms 777 for 3,955 [measured, `r3_codedmemory.py`, `r5_bill.py`]. So at c_key = 1 the keys are 20 to 80% on top of
the rows at 31 rows, and 2 to 14% at 125. The proposal's §7 item 1 makes this correction for stored sub-centres and
not for §2.6. **Correct; one use to repair.**

**Proposition 1.3** (the best flat size) and **Proposition 4.1** (the exponent with composed cells). Calculus,
checked: b* ∝ N^((1−v)/(1+u)), routing u/(1+u) of the cost, cost ∝ N^((u+v)/(1+u)); with u′ = u(1 − κ_g) in place
of u for 4.1. The quoted exponents follow from §6.11's fits at recall 0.95 (glove 0.41, 0.52; yahoo 0.62, 0.29;
LAION text 0.54, 0.39): 0.59 against 0.66, 0.43 against 0.56, 0.50 against 0.60 at κ_g = 0.6, and 0.61, 0.48, 0.54
at κ_g = 0.4 [computed by hand]. *On the inputs.* §6.11's u is fitted with exact spreads on partitions down to 62
rows a cell, and the gate's S3 shows those keys carry memory. On the gate's flat cells at recall 0.9 the slope of
log rows on log cell size between 2,000 and 31 rows is 0.68 with exact keys (chapter 6: 0.69) and 0.50 with
leave-out keys on yahoo, and 0.60 (chapter 6: 0.62) and 0.36 on LAION text; between 2,000 and 500 rows the two
nearly agree (0.69 and 0.62 on yahoo) [computed from the gate's tables]. So the law's u does not carry below about 250
rows a cell, and "64^u = 7 to 18 times" at 31 rows is 8.0 and 4.5 measured without memory. The measured κ_g, as a
share of the law's log gain at recall 0.9 on yahoo, is 0.72 for free flat cells with leave-out keys, 0.55 for
nested ones, 0.52 and 0.41 for nested cells with 256-bit and 128-bit codes, and 0.29 for the composed key (each against the parents in the same order); the
proposal planned with 0.6 and 0.4. **Both correct; the inputs of 4.1 are optimistic at small cells.**

**Proposition 2.1** (the address floor). The reduction is right: a rule that sees c through D(c) is a rule on the
partition D∘c, with r = E φ̃(Q, Y, D(C)) and Sh = E Σ_d η′_d φ̃(Q, Y, d), so Theorem U (i) and (ii) apply. The
display writes KL(π‖η) where the coarse partition has KL(π′‖η′) ≤ KL(π‖η); the stated inequality is the weaker one
and holds. kl(0.9‖0.002) = 5.27 and 5.27/0.85² = 7.29 nats = 10.5 bits [recomputed]. *Attack* (`r4_model.py`, G):
2,000 random discrete laws of (C, Q) with 12 cells, descriptions of 4 values and random rules; none is above the
coarse partition's Neyman–Pearson curve. *What is not stated.* Theorem U fixes the partition before (Q, X) is
drawn, and its side information is independent of the answer X given Q. A description "D(c) taking at most M
values" is covered only if it is a function of the label. A stored centre, a spread, or a code of either is
computed from the cell's rows, the answer among them, and is not covered: this is the static-floor referee's R2,
and Lemma 2.5 with S3 measures it at 1.25 to 1.36 times in rows for the mean at 31 rows. So "the n bytes of a
stored centre are not information the router needs" is true of the population cell and false of the stored one by
that factor. The conclusion drawn, that no information floor stands between small cells and a cheap router, stands
in Theorem U's setting; the proposal's own next sentence (what stands there is how well a cheap function
approximates the likelihood ratio) is the accurate one. **Correct; state the hypothesis.**

**Proposition 2.2** (a noisy key is a level of share ϑ′ = ϑ_c + λ(ϑ_f − ϑ_c)). Checked line by line.
Var(S | Y) = v_s v_e/(v_s + v_e) = λv_e = (1 − λ)v_s; a leaf given 𝒢′ is N(Â_c, 1 − ϑ′); Var Â_c = ϑ_c + λ²(v_s + v_e)
= ϑ′ = Cov(Â_c, U). Given 𝒢′ the contents of different cells are independent because the pairs (S_c, E_c) and the
W's are, so the event that cell c is read is independent of its content given 𝒢′; the expected targets of a cell
are b·p_c whatever the dependence of its leaves; the knapsack step and E[rows] = b·E[cells read] need cells of one
size b. The threshold rule on Â attains the bound. Nothing is missing. Two remarks. (i) The proof does not need the
Y_c independent across cells, only the unexplained parts S_c − λY_c; this matters for composed keys, which are
identical across the parents of a group (Proposition 3.3 below). (ii) "The share of the log gain kept is λ to
within 0.02" is a [computed] reading at two profiles; on a grid of ϑ_c from 0.2 to 0.6, steps of 0.05 to 0.3 and
recall 0.5 to 0.99 the share kept is at most 0.01 above λ and up to 0.08 below it [computed, `r4_model.py`, A]. So
within the model no choice of parameters explains data keeping 0.07 to 0.16 *more* than λ.
*Attack* (`r4_model.py`, B; 400 parents × 64 cells × 31 leaves, ϑ_c = 0.43, v_s = 0.18, 3,000 trees for each of
ρ_e = 0.5, 1, 2) [model]:

| reader | ρ_e = 0.5: recall, rows / floor at that recall | ρ_e = 1 | ρ_e = 2 |
|---|---|---|---|
| threshold on the shrunk key | 0.901, 0.99 [0.94, 1.05] | 0.902, 0.98 [0.92, 1.03] | 0.901, 1.00 [0.94, 1.05] |
| threshold on the unshrunk key A + Y | 0.901, 1.21 | 0.900, 1.64 | 0.900, 2.81 |
| threshold on the parent's value alone | 0.902, 3.28 | 0.902, 2.39 | 0.899, 1.83 |
| shrunk key to θ_r + 0.10; on to θ_r − 0.15 if a target was found | 0.941, 1.02 [0.96, 1.07] | 0.941, 1.00 [0.95, 1.06] | 0.940, 1.02 [0.97, 1.07] |
| shrunk key to θ_r; on to θ_r − 0.30 if two targets were found | 0.964, 1.08 | 0.964, 1.06 | 0.962, 1.10 |
| shrunk key to θ_r − 0.10; stop once 12 targets are found | 0.694, 5.3 | 0.690, 5.4 | 0.702, 5.0 |

(Brackets: the floor at the recall less and plus two standard errors.) The shrunk threshold is on the floor, no
adaptive reader is below it, and the unshrunk key costs 1.2 to 2.8 times; at ρ_e = 2 it is worse than no key.
**Correct.** Its meeting with data is §2, F2.

**Corollary 2.3** (the bits a described offset needs). The distortion bound E(Δ·(o − ô))² ≥ D(B) is the
distortion–rate function of a Gaussian vector under a quadratic form and is right, given that Δ is independent of
(o, T) [reverse water-filling cited, unchecked: Cover and Thomas, parallel Gaussian sources]. The display then
writes "ρ_e ≥ D(B)/Σγᵢ and λ ≤ 1/(1 + D(B)/Σγᵢ)". Here two different ratios carry one letter. In §2.2, ρ_e is the
variance of an *independent noise* added to the offset, and the share kept is 1/(1 + ρ_e). For an *estimate* ô(T)
with error variance D, the share of the offset's score variance that the best key from T explains is at most
1 − D/Σγᵢ: E(Δ·o)² = E(E[Δ·o | T, Δ])² + E(Δ·o − E[Δ·o | T, Δ])², and the last term is at least D(B) by the
corollary's own argument. So

    λ ≤ 1 − D(B)/Σᵢγᵢ,    and for γ equal on k dimensions λ ≤ 1 − e^(−2B/k)                (referee's) [proved, unrefereed]

which is stronger than the display (1 − d ≤ 1/(1 + d)); a noise ratio in the sense of §2.2 is then ρ_e ≥
D/(Σγᵢ − D), not D/Σγᵢ. The proposal's numbers (10, 20, 33 and 51 bits for λ = 0.5, 0.75, 0.9, 0.97 at k = 20) are
those of the repaired form; the displayed form would give 0, 16, 32 and 50 [computed, `r4_model.py`, D]. A
Lloyd–Max scalar quantiser shows the difference: at 1 bit D = 0.363 and the share kept is 0.637 = 1 − D, not
1/(1 + D) = 0.734 [model, same script]. The same confusion is in the gate's S4 (b) (§6, G5).
*On data the corollary's count is far off.* It promises λ of 0.75 to 0.97 from 20 to 50 bits "matched to the
offsets' spectrum" and concludes that a sub-centre's offset "needs 3 to 6 bytes, not n bytes". A product quantiser
of 256 words a sub-vector leaves a relative error of q·o of 0.63, 0.55, 0.44, 0.28 at 32, 64, 128, 256 bits on
yahoo's 31-row cells, 0.49 to 0.25 on LAION image queries and 0.74 to 0.54 on LAION text queries [measured,
`r3_codedmemory.py`]. That quantiser is not the best code, but at 32 B it is where the model put 3 B: the offsets
of 31-row cells are not a 20-dimensional Gaussian. **Correct with repair; its numerical promise is refuted.**

**Identity 2.4** (the ledger). The law of total variance; the cross term vanishes cell by cell. The second
statement is right for least-squares codewords: E(μ_cell − κ)² = Σ_j (n_j/N) Σ_c (n_cj/n_j)(q·(r̄_cj − w_j))², the
row-weighted variance over parents of the offsets of same-codeword cells about their mean q·w_j. The gate's `add`
codewords are k-means centres of a 200,000-row sample, not the least-squares ones; the measured slope of the
offset on the key is 0.93 to 1.00, so the difference is small. **Correct.** What fails is the sentence after it:
"If μ_cell − κ is uncorrelated with κ, Proposition 2.2 applies with ϑ′ = ϑ_key". Proposition 2.2 needs the
unexplained part normal, independent of the parent's value A_c and of one variance in every parent. Zero
correlation over all cells is a much weaker fact, and it holds (the slope is 1) while the conclusion fails by a
factor 2 to 5 in rows. **Gap named; F1 measures it.**

**Lemma 2.5** (memory). (a) The mean rises by ζσ_w/b and the variance becomes σ_w²(1 − 1/b)(1 + ζ²/b); checked by
hand and against a direct computation at b = 31, 125, 500, 2,000 (0.763, 0.205, 0.053, 0.013 σ_w at ζ = 4, ψ = 3)
[computed, `r4_model.py`, C]. (b) q ↦ qᵀΣq determines Σ by polarisation, RᵀR determines R up to an orthogonal map
on the left, and the positive semi-definite n × n matrices of rank b − 1 form a set of dimension
(b − 1)n − (b − 1)(b − 2)/2. Right. What (b) proves is that the *exact* spread for *every* q is the cell. The text
then says the boost "is not available to an index". That is a stronger statement, about approximate summaries, and
(b) does not give it; Proposition B (§3) gives the rate at which a description can know a cell's rows, and it is
not zero. In practice the lemma's conclusion survives: no compact spread was found that carries the memory (the
gate's pooled spreads carry nothing), and the true private spread of a cell is worth little (with leave-out keys
μ + ψσ reads 0.79 to 0.89 of μ's rows at every size from 31 to 2,000 on yahoo, by the gate's tables). **Correct;
one inference too strong.** The prediction against S3 is §2, F3.

**Proposition 2.6** (product cells lose nothing in the information bound). The proof is right. (C₁, Q_{S₁}) and
(C₂, Q_{S₂}) are independent because the canonical coordinates are, so the informations add; Proposition W applies
to each block since C_a is a function of X_{S_a}; two allocations make one. What is proved is an inequality between
*upper bounds*: W for the product system is no smaller than the sum of the blocks' W. The text reads it as "a
system of K₁ × K₂ product cells can carry as much about the query as the bound allows K₁K₂ free cells". That is not
proved, and at finite K it is false as worded, since no partition attains W (the entropy power inequality is an
equality only for Gaussian test channels; the static-floor referee measured 0.82 of f(ln 2) for a sign at
ϱ = 0.8 and 2.49 of 2.69 nats for the best product quantiser of 4,096 cells in six coordinates). Three further
limits on the heading "the price of structure in a Gaussian model is nil":

- The proposition is about product cells on disjoint coordinate blocks. The construction recommended is a residual
  codebook shared by parents, which is not of that form. For it the proposal cites successive refinability [cited,
  unchecked], a statement about rates at long block lengths; at one shot the residual of a k-means cell of a
  Gaussian does not have one law (a cell is a polytope with its own orientation, bounded near the centre and
  unbounded at the edge), and the loss of a residual quantiser with a shared second stage against a tree with
  private second stages is classical [cited, unchecked: Juang and Gray 1982; Barnes, Rizvi and Nasrabadi 1996].
- The classical price of product structure for a Gaussian source is bounded and not nil: up to 0.25 bit a
  dimension of space-filling loss at high rate, more at a fixed rate [cited, unchecked: Lookabaugh and Gray 1989].
- The proposal's own Gaussian toy (model G, one spectrum, G = 1) reads 6,109 rows with the composed key at 31 rows
  where free cells read 4,374 with exact means and 5,082 with leave-out means: 1.2 to 1.4 times, at λ = 0.85
  [model, `composed_G.out`].

The proposal's reading in the next paragraph is the right one and should be the heading: Theorem U and Proposition
W cannot price structure. **Correct as an inequality between bounds; the heading is not proved.** Its meeting
with data is §2, F1: the measured price is not in any Gaussian quantity.

**§2.6, the decision on chapter 6's Open item 10.** *"False as a statement about ranking"*: supported. With
independent noise as large as the spread (ρ_e = 1) the gate keeps 0.61 to 0.63 of the log gain on yahoo, and I
find 0.52 to 0.55 on yahoo with the noise scaled per parent and 0.47 to 0.51 on LAION image queries (F2). *"True of that
code at that scale, and only there"*: not shown; the code of item 10 (the index's 20-byte row code applied to a
sub-centre) has not been run on anything (S4 (b) arms (i) and (ii)). *Item 2* [model] (ρ_e falls to 0.2 to 0.3 at
the offset's own scale): untested. *Item 3* (20 to 50 bits give λ of 0.75 to 0.97): refuted by a factor 5 to 10 in
bits (Corollary 2.3 above). *Item 4* (cost is not the constraint): true at 125 rows, not at 31 (Proposition 1.2
above). *Item 5* (a coded sub-centre is dominated by a composed key where λ ≥ 0.6): refuted; on yahoo, at λ = 0.58, the
composed key reads 6,834 rows at 31 rows where a 128-bit code reads 4,857 and a 256-bit code 3,485 [measured by the
gate]. One caution on the restatement proposed for the chapter ("ranks half as well"): "error as
large as the spread" means half the gain only for an error independent of the offset. For a quantiser whose
*distortion* equals the offset's variance the share kept is zero (the code that stores nothing has that
distortion). Item 10's code is in the first case, because its step is set by the row's scale, not the offset's;
the restatement should say so. **The decision stands in its first half; the rest is open or refuted.**

**§3.1, the positional budget.** 8n/b = 132 bits a row at n = 512, b = 31, and log₂(2,000!)/2,000 = 9.5 bits
[recomputed]. That a composed cell spends log₂ F bits a row in position and no byte elsewhere is a description of
the construction and is right. The reading of the leaves' tie is a [model] statement that I did not test.

**Proposition 3.3** (the leaf floor applies to residual-prefix cells). As worded the hypothesis is "the key error
independent of the offsets as in §2.2". In §2.2 the *noise* E_c is independent of the offset S_c, and the key the
reader ranks by is the shrunk λY_c, whose error S_c − λY_c is independent of the *key* and correlated with the
offset. The proof needs the second: it lets q·w_j play λY_c and takes the unexplained variance from Identity 2.4,
which is the regression's. With an error independent of the offset the composed key would be an unshrunk
observation and ϑ_het would be ρ_e·v_s, not (1 − λ)v_s. Repair: "with the cell's offset equal to the composed
offset plus a normal error independent of the keys and of the parents' values, independent across cells". With
that, the proof is Proposition 2.2's, and by remark (i) there the identity of the composed offsets across the
parents of a group does no harm. **Correct with repair, in the model.** As a description of data it is what S1 (c)
tested and refuted.

**§3.4, what the floor allows.** The table reproduces (my quadrature gives 54,729, 26,711, 13,637, 7,296, 4,076,
2,419 for k_q = 22.5 where the proposal prints 54,717 to 2,418, and the k_q = 30.7 column within 0.03%). The
prediction "a composed key that keeps λ of the share keeps λ of the log gain: 3.1 to 5.0 times at 31 rows for
k_q = 22.5" met λ = 0.58 on yahoo and 0.49 to 0.82 on LAION and factors of 2.3 (yahoo), 2.1 (LAION image) and 1.7
(LAION text) over the parents' centre order [measured by the gate]. The "one confirmation" of §7 item 3 (6.7
measured against the model's 6.3 for the centre order) was of a number with memory: with leave-out means the
nested cells give 5.0 and the flat cells 8.0. Both are within 1.3 of 6.3, so the sentence survives at its stated
tolerance, on one corpus. The floor's *level* is not usable on yahoo for a visible reason: the answers' scores sit
7.3 standard deviations above the corpus mean for their query, where a normal score at k/N has 4.18, and 1.4% of
the rows have a standardised key above 3 where a normal key has 0.13% [measured, `r1_structure.py`]. **The
computation stands; the prediction built on it does not.**

## 2. Theory against measurement

### F1. Why a healthy ledger reads twice the rows

*The disagreement.* S1 measures, per query and averaged, the shares of score variance explained by the parents
(ϑ_c), by the cells with their exact means (ϑ_ex) and by the composed key (ϑ_key). At 31 rows and G = G_lim the
composed key keeps λ = 0.58 (yahoo), 0.82 (LAION image) and 0.49 (LAION text) of the free cells' increment, and
reads 2.9, 3.7 and 3.2 times their rows; on LAION image queries the shared cells explain more variance than free
cells and read 2.1 times the rows even with their own exact means.

*What I ran* (`r1_structure.py`; the gate's `add` system refitted at G = G_lim on its recipe, beside the gate's own
free nested cells; seed 0; recall 0.9; μ order). The refit reproduces the gate: 10,281 rows where the gate has
10,254 (yahoo, 125), 6,715 against 6,834 (yahoo, 31), 10,882 against 9,974 (LAION image, 31), 37,139 against 35,959
(LAION text, 31). For each system the script adds what the ledger lacks: the sizes of the cells; the share of a
parent's score variance explained by its cells, for each query's best parents and for the parents that hold its
answers; and, for every answer, whether its cell's key shows as much of the answer's height as a linear regression
inside the parent would.

| corpus, queries, rows a cell | system | cells | size CV | rows in an answer's cell | clairvoyant rows | share within parents: all | best parent | best 5 | answers' parents | rows | cells read |
|---|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item 125 | free cells, exact mean | 5,423 | 0.35 | 143 | 734 | 0.199 | 0.314 | 0.300 | 0.328 | 4,850 | 38 |
| | shared codebook, exact mean | 5,412 | 0.61 | 179 | 963 | 0.164 | 0.200 | 0.203 | 0.207 | 8,206 | 60 |
| | shared codebook, composed key | | | | | 0.120 | 0.135 | 0.141 | 0.144 | 10,281 | 73 |
| yahoo item 31 | free cells, exact mean | 21,852 | 0.60 | 44 | 241 | 0.295 | 0.415 | 0.399 | 0.428 | 2,368 | 70 |
| | shared codebook, exact mean | 21,139 | 1.14 | 84 | 388 | 0.246 | 0.300 | 0.299 | 0.309 | 4,384 | 129 |
| | shared codebook, composed key | | | | | 0.171 | 0.183 | 0.194 | 0.198 | 6,715 | 167 |
| LAION image 125 | free cells, exact mean | 7,992 | 0.47 | 160 | 731 | 0.251 | 0.318 | 0.307 | 0.328 | 5,396 | 37 |
| | shared codebook, exact mean | 6,990 | 0.67 | 226 | 1,149 | 0.309 | 0.264 | 0.270 | 0.270 | 9,695 | 50 |
| | shared codebook, composed key | | | | | 0.264 | 0.201 | 0.206 | 0.211 | 14,459 | 71 |
| LAION image 31 | free cells, exact mean | 32,239 | 0.77 | 54 | 273 | 0.347 | 0.421 | 0.407 | 0.426 | 2,672 | 67 |
| | shared codebook, exact mean | 24,274 | 1.08 | 102 | 497 | 0.355 | 0.351 | 0.352 | 0.355 | 5,962 | 103 |
| | shared codebook, composed key | | | | | 0.282 | 0.241 | 0.249 | 0.252 | 10,882 | 170 |
| LAION text 31 | free cells, exact mean | 32,239 | 0.77 | 49 | 297 | 0.283 | 0.405 | 0.387 | 0.401 | 11,183 | 383 |
| | shared codebook, exact mean | 24,274 | 1.08 | 90 | 529 | 0.209 | 0.235 | 0.229 | 0.231 | 23,881 | 525 |
| | shared codebook, composed key | | | | | 0.135 | 0.121 | 0.126 | 0.128 | 37,139 | 683 |

[measured; "share within parents" is Σ n(μ_cell − μ_c)² over Σ n_c σ_c² for the exact means, and the part of it that
the best linear function of the key's offset explains for the composed key, pooled over the named parents of each
query and averaged over queries; "best" is by μ_c.]

| corpus, queries, rows a cell | ledger over all parents: membership / λ | the same in the best parent | rows over free cells: shared cells with exact means / composed key | free cells' share, best parent over all | composed key's share, best parent over all |
|---|---|---|---|---|---|
| yahoo item 125 | 0.82 / 0.61 | 0.64 / 0.43 | 1.69 / 2.12 | 1.58 | 1.12 |
| yahoo item 31 | 0.83 / 0.58 | 0.72 / 0.44 | 1.85 / 2.84 | 1.41 | 1.07 |
| LAION image 125 | 1.23 / 1.05 | 0.83 / 0.63 | 1.80 / 2.68 | 1.27 | 0.76 |
| LAION image 31 | 1.02 / 0.81 | 0.83 / 0.57 | 2.23 / 4.07 | 1.21 | 0.86 |
| LAION text 31 | 0.74 / 0.48 | 0.58 / 0.30 | 2.14 / 3.32 | 1.43 | 0.90 |

*Which assumption fails.* In model T a level is one number, its share, because of three hypotheses: (a) every cell
of a level has b rows (Proposition 2.2 uses it in E[rows] = b·E[cells]); (b) the increments of a level have one
variance in every parent and are independent of the parent's value (hypotheses H2 and the independence in
Theorem 6.20.2; in Proposition 2.2, that v_s and v_e do not depend on c or on A_c); (c) the increments are normal,
so that the regression of a key on a row's score is linear at every height.

- **(b) fails, and it is the larger part.** For a query, the parents are not exchangeable: in its best parent the
  free cells explain 0.31 to 0.42 of the parent's score variance where over all parents they explain 0.20 to 0.35.
  The shared-codebook cells gain less from the same selection or lose by it (0.85 to 1.22 times), and the
  composed key gains nothing (0.76 to 1.12 times). On LAION image queries the two orders cross: over all parents the shared cells explain more
  (0.355 against 0.347 at 31 rows; 0.309 against 0.251 at 125), in the best parent less (0.351 against 0.421; 0.264
  against 0.318). The ledger of S1 weights each parent by its rows, and a query reads 5 to 13 parents of 339 or
  500, so 97 to 99% of the ledger's weight is on parents that play no part in the read. In every one of the five
  settings the ledger restricted to the best parent puts the three systems in the order of their rows; the ledger
  over all parents does not on LAION image.
- **(a) fails against the shared codebook.** Its cells have a size CV of 1.1 against 0.6 to 0.8 (31 rows) and a
  quarter fewer non-empty cells on LAION. A random row's cell holds 74 to 89 rows against 42 to 49, and an
  answer's cell 84 to 102 against 44 to 54. The clairvoyant order, which needs no key, reads 1.6 to 1.8 times the
  rows at 31 rows and 1.3 to 1.6 at 125. Row-weighted variance counts a large cell in proportion to its rows; the
  reader pays for it in proportion to its rows per answer.
- **(c) is not what separates the systems.** For an answer a in parent c write e_a = s_a − μ_c and c_a = key(cell
  of a) − μ_c, and β_c for the regression coefficient of the key's offset on the score inside c. The ratio
  Σ_a c_a / Σ_a β_c e_a is 1 under a linear regression. It is 0.83 to 1.01 for free cells, 0.68 to 0.90 for the
  shared cells with exact means and 0.65 to 1.08 for the composed key, lowest on LAION image queries (0.65 to
  0.82). So the tail costs the shared cells a further fifth to a third of the answers' key on that corpus, and
  nothing that distinguishes them on yahoo.

*A reading, not measured.* A query's best parent is the one it would belong to, so its offset from that parent's
centre points along that parent's own residual directions, the ones a k-means inside the parent cuts along. A
group's codebook is cut along the directions the group's parents share. The codebook therefore explains well what
a query sees in parents it will not read.

*What this decides.* (1) The statement "the price of structure on data is the ledger's two terms" (§2.5, end) is
wrong: the price is not a function of the ledger. (2) Bar S1 (c) fails for a reason that also defeats the remedy
the proposal names ("the share explained by the best affine function of κ"): the fault is in the averaging, not in
the calibration. (3) Any replacement for the ledger must weight (query, parent) pairs by the chance that the query
reads the parent, and cells by their size. I leave that to the theorist who has it in hand; the table above is
the test set I would hold it to.

### F2. The noisy-key law on data

*The disagreement.* S4 (a): at ρ_e = 0.25, 0.5, 1, 2 the shrunk key keeps 0.87 to 0.88, 0.76 to 0.80, 0.61 to 0.63
and 0.44 to 0.49 of the log gain on yahoo, against 0.80, 0.67, 0.50, 0.33; and the unshrunk key does better than the
shrunk one up to ρ_e = 1, which in model T it never does (§1, the simulation).

*The cause* (`r2_noise.py`) [measured; nested cells of the gate, seed 0]. The test file specifies noise of variance
ρ_e·Var_cells(μ_cell − μ_c), and the gate took the variance over all cells of the corpus, per query. The offsets
are not of one variance:

| | yahoo 31 | yahoo 125 | LAION image 31 | LAION image 125 | LAION text 31 | LAION text 125 |
|---|---|---|---|---|---|---|
| offsets' variance in the query's best parent over the corpus-wide mean | 3.56 | 4.14 | 1.75 | 1.88 | 2.25 | 2.54 |
| the same in the answers' parents (mean; median) | 3.76; 3.08 | 4.41; 3.40 | 2.04; 1.64 | 2.22; 1.71 | 2.63; 2.16 | 2.98; 2.34 |
| an answer's cell offset, in corpus-wide sd / in its parent's sd | 4.39 / 2.35 | 3.59 / 1.75 | 2.70 / 1.97 | 2.27 / 1.58 | 3.04 / 1.95 | 2.51 / 1.49 |

So on yahoo a nominal ρ_e = 1 was a ratio of about 0.27 in the parents the query reads. Share of the log gain
kept, shrunk key, recall 0.9:

| ρ_e | predicted 1/(1 + ρ_e) | yahoo 31: corpus-wide noise / per-parent noise | yahoo 125 | LAION image 31 | LAION image 125 | LAION text 31 | LAION text 125 |
|---|---|---|---|---|---|---|---|
| 0.25 | 0.80 | 0.87 / 0.82 | 0.90 / 0.83 | 0.81 / 0.80 | 0.78 / 0.77 | 0.86 / 0.81 | 0.83 / 0.77 |
| 0.5 | 0.67 | 0.80 / 0.72 | 0.78 / 0.69 | 0.67 / 0.64 | 0.67 / 0.63 | 0.75 / 0.69 | 0.73 / 0.66 |
| 1 | 0.50 | 0.65 / 0.55 | 0.63 / 0.52 | 0.51 / 0.49 | 0.49 / 0.47 | 0.61 / 0.55 | 0.58 / 0.52 |
| 2 | 0.33 | 0.45 / 0.38 | 0.47 / 0.37 | 0.36 / 0.32 | 0.37 / 0.33 | 0.43 / 0.37 | 0.38 / 0.30 |
| 4 | 0.20 | 0.29 / 0.23 | 0.28 / 0.22 | 0.22 / 0.19 | 0.25 / 0.23 | 0.25 / 0.21 | 0.26 / 0.20 |

With the noise scaled to each parent's own offsets the law holds within 0.055 on yahoo, 0.035 on LAION image
queries and 0.045 on LAION text queries. With corpus-wide noise the excess over the law follows the variance ratio
of the first table: 0.07 to 0.16 on yahoo (ratio 3.6 to 4.1), 0.03 to 0.11 on LAION text queries (2.3 to 2.5) and
within 0.05 either way on LAION image queries (1.8 to 1.9). The gate's own S4 (a) on LAION, added while this report
was written, agrees: the law to ±0.02 on image queries and up to 0.12 above it on text queries. With leave-out keys
as base and as reference the figures move by at most 0.02, so memory plays no part. With per-parent noise the
unshrunk key is within 0.04 of the shrunk one at ρ_e ≤ 0.5 and worse beyond, as the model says.

**Judgement: the proposition is neither wrong nor loose; the test mis-applied it,** and the test file's wording
allowed that. The practical content is the opposite of a failure: a code with a fixed absolute error does better
than its corpus-wide ρ_e says, because the offsets are 2 to 4 times larger in variance where the read happens.

### F3. Memory, and whether leaving the answers out over-corrects

*The lemma against the measured shift* (`r2_noise.py`) [measured]. The test file predicts the shift of an answer
cell's standardised key as ζ/(b·√ϑ_F), with ζ = 3 to 4: 0.2 to 0.3 at 31 rows and 0.05 to 0.1 at 125. On yahoo the gate
measures 0.31 and 0.13 (means; medians 0.22 and 0.10) and reads them as "at the top of the predicted range".

| | yahoo 31 | yahoo 125 | LAION image 31 | LAION image 125 | LAION text 31 | LAION text 125 |
|---|---|---|---|---|---|---|
| answers in an answer-holding cell | 1.55 | 1.76 | 1.68 | 1.98 | 1.34 | 1.50 |
| ζ: an answer's height over its cell's other rows, in their sd (median) | 2.76 | 3.00 | 2.31 | 2.45 | 2.89 | 3.05 |
| shift of the mean in corpus-wide sd of the offsets (mean; median) | 0.31; 0.22 | 0.13; 0.10 | 0.17; 0.11 | 0.08; 0.05 | 0.24; 0.16 | 0.10; 0.08 |
| shift of the mean in the sd of the offsets inside the answer's parent | 0.20; 0.14 | 0.08; 0.06 | 0.14; 0.09 | 0.06; 0.05 | 0.18; 0.12 | 0.07; 0.05 |
| boost of μ + 3σ, in the sd of the offsets inside the answer's parent | 0.98 | 0.48 | 0.56 | 0.29 | 0.88 | 0.43 |

The formula's unit is the spread of the keys the answer's cell competes with first, those of its own parent. In
that unit the measured shift is at or below the bottom of the predicted range at 31 rows and inside it at 125. The gate's
figures are in a unit half as large on yahoo (F2's ratio of 3.8, square-rooted). Two errors in the prediction's
inputs go the other way: ζ is 2.3 to 3.05, not 3 to 4, and an answer-holding cell holds 1.3 to 2 of the query's ten,
which the lemma's single answer does not have. The exact key μ + 3σ of an answer's 31-row cell is lifted by a whole standard
deviation of its parent's keys on yahoo, 0.9 on LAION text queries and 0.6 on LAION image queries; the lemma's 0.76 σ_w at ζ = 4 is
0.87 in that unit. **The lemma is right; its numerical prediction was right for mixed reasons.**

*In rows, against a Gaussian model with memory.* Proposition A (§3) makes the sample mean of b leaves a level of
share ϑ_f + (1 − ϑ_f)/b. With yahoo's measured shares the floor's ratio of leave-out to exact rows is 1.16, 1.04
and 1.01 at 31, 125 and 500 rows; the gate measures 1.33, 1.09 and 1.03 [computed, `r4_model.py`, E]. So normal
tails give half of the measured memory of the mean, in logarithm. The rest is what the tables of this section and of F1 show: answers
further out than normal, and several to a cell.

*Does leave-out over-correct?* Three cases.

1. *A description fitted on rows other than the cell's own* (a shared codebook, a pooled spread; or a summary not
   updated since the answer row was inserted). Leave-out is exact. The gate's composed arms are of this kind, and
   the like-for-like comparator for them is the leave-out curve (§6, G7).
2. *A code of the cell's own mean.* The mean it codes has the answers in it, so the code keeps a part of the
   memory, legitimately. Measured (`r3_codedmemory.py`; the gate's measurement 4 repeated, and the same codebooks
   applied to each answer-holding cell's mean without the query's answers; μ order, recall 0.9) [measured]:

   | corpus, queries (31 rows) | code | bits | relative error of q·o | rows: code of the mean | rows: code of the leave-out mean | ratio | memory shift kept |
   |---|---|---|---|---|---|---|---|
   | yahoo item | 256 words a sub-vector | 64 | 0.55 | 6,425 | 6,693 | 1.04 | 0.10 |
   | | | 128 | 0.44 | 5,072 | 5,343 | 1.05 | 0.18 |
   | | | 256 | 0.28 | 3,600 | 3,967 | 1.10 | 0.34 |
   | | 16 words a sub-vector | 128 | 0.53 | 6,119 | 6,639 | 1.08 | 0.27 |
   | | | 256 | 0.33 | 3,884 | 4,551 | 1.17 | 0.50 |
   | LAION image | 256 words a sub-vector | 128 | 0.35 | 7,929 | 8,172 | 1.03 | 0.18 |
   | | | 256 | 0.25 | 5,522 | 6,071 | 1.10 | 0.31 |
   | | 16 words a sub-vector | 256 | 0.30 | 6,181 | 6,967 | 1.13 | 0.44 |
   | LAION text | 256 words a sub-vector | 128 | 0.65 | 31,489 | 33,132 | 1.05 | 0.15 |
   | | | 256 | 0.54 | 24,462 | 27,078 | 1.11 | 0.29 |
   | | 16 words a sub-vector | 256 | 0.60 | 26,553 | 30,091 | 1.13 | 0.42 |

   (References: yahoo parents' centre order 15,621, exact mean 2,368, leave-out exact mean 3,150; LAION image
   21,371, 2,672, 3,349; LAION text 58,208, 11,183, 15,058. At 125 rows on yahoo the ratio is 1.00 to 1.04.) So
   for a code of 128 to 256 bits, leaving the answers out over-corrects by 3 to 17% in rows at 31 rows and by at
   most 4% at 125. The gate's rule, "for any compact cell description the leave-out curve is the one to plan
   with", is right to that tolerance. Its own comparison of the 256-bit code (3,485 rows) with the leave-out exact
   mean (3,150) sets a number with a third of the memory beside one with none; like for like the code reads 1.26
   times the exact mean's rows on yahoo, 1.81 on LAION image and 1.80 on LAION text.
3. *A description that spends bits on the rows themselves.* Then neither curve is a bracket; Proposition B.

**The bracket.** For a B-bit code of a cell's mean: from above in rows, the same code applied to the leave-out
mean; from below, the code as stored; both measured in the table. At infinite precision the bracket is the gate's
pair (exact, leave-out). In the model, Propositions A and B.

## 3. The referee's statements

All three are (referee's) and [proved, unrefereed], in the proposal's model of §2.2: unit total variance; a leaf of
cell c has value U = A_c + S_c + W, with A_c ~ N(0, ϑ_c) the parent's value, S_c ~ N(0, v_s) the cell's offset
shared by its b leaves, W ~ N(0, v_w) the leaf's own part, all independent, ϑ_f = ϑ_c + v_s.

**Proposition A** (a cell's sample mean is a level with the memory's share added). Let M_c = S_c + W̄_c, with W̄_c
the mean of the cell's b own parts, so that A_c + M_c is the exact mean of the cell's rows. Let a reader of whole
cells be given every A_c and every Y_c = M_c + E_c, E_c ~ N(0, v_e) independent of everything, and write
v_m = v_s + v_w/b, ρ_e = v_e/v_m, λ = 1/(1 + ρ_e). With targets and recall as in Theorem 6.20.2, recall r < 1 needs

    E[rows read] ≥ B_leaf(r; ϑ″),        ϑ″ = ϑ_c + λ·(v_s + v_w/b),

and the threshold rule on A_c + λY_c attains it. With E_c = 0 the share is ϑ_f + (1 − ϑ_f)/b.

*Proof.* Cov(M_c, S_c + W_i) = v_s + v_w/b = Var M_c for every leaf i of the cell. So the regression of U_i − A_c on
Y_c has coefficient v_m/(v_m + v_e) = λ, and given the σ-field 𝒢″ of all A's and Y's a leaf of cell c is
N(A_c + λY_c, v_s + v_w − λv_m) = N(Â_c, 1 − ϑ″), with Var Â_c = ϑ_c + λ²(v_m + v_e) = ϑ″ = Cov(Â_c, U_i). The
triples (S_c, W's of c, E_c) are independent across cells and of the A's, so given 𝒢″ the contents of different
cells are independent. The leaves of one cell are not independent given 𝒢″, but the expected number of targets in
cell c given 𝒢″ is b·Φ̄((T − Â_c)/√(1 − ϑ″)) all the same. The rest is the proof of Proposition 2.2. ∎

It says that in a Gaussian world the memory of an exact mean is worth a share (1 − ϑ_f)/b, 0.013 at 31 rows and
ϑ_f = 0.59, and that a noisy code of the mean keeps the same fraction λ of the memory as of the offset. Data have
about twice that memory (F3), and a product-quantiser code keeps less of it than of the offset (0.18 to 0.34 of
the memory at relative errors of 0.44 to 0.28).

**Corollary 2.3, repaired.** In the corollary's setting, for any description T with I(T; o) ≤ B nats the share of
E(Δ·o)² that any key computed from (T, Δ) explains is at most 1 − D(B)/Σᵢγᵢ. Proof in §1.

**Proposition B** (what a B-nat description of a cell can know of its rows, in mean square). Let a cell's rows
have offsets X_i = S + W_i from their parent's centre, i = 1..b, with S ~ N(0, Σ_s) and W_i ~ N(0, Σ_w) independent
in ℝⁿ, and let Δ be independent of them with second moment Σ_Q. Let D be any random variable with
I(D; X₁, …, X_b) ≤ B nats, and X̂_i(D) any estimates. Then

    (1/b) Σ_i E(Δ·(X_i − X̂_i))² ≥ D*(B) = Σ_j min(ν_j, θ),        Σ_j ½ ln⁺(ν_j/θ) = B,

where the ν_j are the eigenvalues of Σ_Q^½(Σ_s + Σ_w/b)Σ_Q^½ once each and those of Σ_Q^½ Σ_w Σ_Q^½ divided by b,
each b − 1 times.

*Proof.* Let h₀ = (1, …, 1)/√b and h₁, …, h_{b−1} complete it to an orthonormal basis of ℝᵇ. Put
Z₀ = Σ_i h₀ᵢ X_i = √b·M with M = S + W̄, and Z_j = Σ_i h_{ji} X_i = Σ_i h_{ji} W_i for j ≥ 1. The Z_j are independent
normal vectors, Z₀/√b with covariance Σ_s + Σ_w/b and each other Z_j with covariance Σ_w. The map is orthogonal in
the row index, so Σ_i (Δ·(X_i − X̂_i))² = Σ_j (Δ·(Z_j − Ẑ_j))² for the transformed estimates, and I(D; Z) = I(D; X).
Dividing by b, the distortion is a quadratic form in independent normal vectors with the covariances stated, each
other Z_j weighted 1/b, and the distortion–rate function of independent normal components under a sum of weighted
squared errors is reverse water-filling over the weighted variances [cited, unchecked]. ∎

*What it brackets.* Take both spectra equal on k coordinates and write v_s, v_w = 1 − v_s for the offset's and the
own parts' shares of the parent's within variance. A description of the population offset alone explains at most
v_s(1 − e^(−2B/k)); a description of the sample mean alone, (v_s + v_w/b)(1 − e^(−2B/k)); any description, 1 − D*(B).
The three agree up to B* = (k/2) ln(b(v_s + v_w/b)/v_w) nats, where the water level reaches the rows' own parts;
beyond it a description that also sketches rows explains more than the exact mean can [computed, `r4_model.py`, F]:

| b, v_s, k | B* (bits) | 32 bits: offset / mean / any | 64 | 128 | 256 |
|---|---|---|---|---|---|
| 31, 0.30, 20 | 38 | 0.267 / 0.287 / 0.287 | 0.296 / 0.319 / 0.339 | 0.300 / 0.323 / 0.427 | 0.300 / 0.323 / 0.570 |
| 31, 0.30, 30 | 58 | 0.232 / 0.249 / 0.249 | 0.284 / 0.306 / 0.307 | 0.299 / 0.322 / 0.370 | 0.300 / 0.323 / 0.479 |
| 125, 0.20, 20 | 50 | 0.178 / 0.184 / 0.184 | 0.198 / 0.204 / 0.206 | 0.200 / 0.206 / 0.234 | 0.200 / 0.206 / 0.286 |
| 125, 0.20, 30 | 75 | 0.154 / 0.159 / 0.159 | 0.190 / 0.196 / 0.196 | 0.199 / 0.206 / 0.215 | 0.200 / 0.206 / 0.252 |

Three cautions. The bound is on a mean square over the cell's rows, and F1 shows that a mean square does not
predict rows. A description that reaches the third figure is a code of the rows, read row by row, and is the
first level of the row by another name; it is not a cell key. And on data the offsets need ten times the bits the
model gives them (§1, Corollary 2.3), so B* on data would be in the hundreds of bits, which is where the measured codes
of the mean still are. What the proposition settles is the logic of Lemma 2.5 (b): memory of an answer is
available to a description at the rate of a row code and not below it.

## 4. What survives

### F4. The negative verdict

*Shared-codebook cells.* Supported. The bar (within 1.25 of exact centres at a tenth of the centre scores) is
missed by 1.9 to 4.0 on three seeds of yahoo and of LAION; against free cells with leave-out means, which is the
like-for-like comparator for a key that has no memory, by 1.8 to 3.1. The refit here reproduces it. More groups do
not rescue it (G = 64 scores a fifth of the flat centres and still reads 2.2 times). F1 says why, and the reason
is not one that a better fit of the same object removes: the object is cut along directions that parents share. Two
variants were not tested and I do not ask for them: a codebook with capped cell sizes would recover at most the
size effect (1.3 to 1.8 by the clairvoyant count) and not the local share; a codebook per parent is the leaves
again. What the composed key does buy, 1.2 to 2.3 times over its parents at no stored byte, is the "factor 2" of
the one published system of the kind [cited: Baranchuk et al.], and the proposal's own prior should have been that
figure and not 2 to 4.
*Multi-index and two-stage cells.* Supported by the gate's tables (3.7 to 9.5 times exact cells for the
multi-index with a learnt rotation; 1.36 to 1.45 times one stage for two stages at 31 rows).

### F5. The positive verdict: a private code per cell

The gate's sentence is: a sub-centre coded at 128 to 256 bits "keeps half to two thirds of the exact sub-centre's
gain … and in a bytes count pays at every size, 2.1 to 2.3 times below the parents", and is "the only description
found to reach a useful part" of the prize. Its evidence is measurement 4 on yahoo, seed 0, μ order.

*What I added* [measured; seed 0; `r3_codedmemory.py`, `r5_bill.py`, `r7_spread.py`]: the same code on LAION image
and text queries; a code with 16-word tables; the lazy reader and the best-P reader run with the coded keys; the
parent's own spread added to the coded key; and the count against flat clusters of every size.

*Rows* [measured; `r7_spread.py`, `r3_codedmemory.py`; μ order for the keys without a spread, best ψ on the
parent's spread otherwise; the 2,000-row parents' and the flat cells' figures are the gate's]. Rows at recall 0.9,
and at 0.95 in brackets where given.

| corpus, queries | parents whole, μ + ψσ | flat cells of 500 / 250 / 125 rows, leave-out μ + ψσ | 31-row cells, leave-out exact sub-centre: alone; with the parent's spread | 31-row cells, 256-bit code: alone; with the parent's spread | 31-row cells, 128-bit code: alone; with the parent's spread | 125-row cells, 256-bit code: alone; with the parent's spread | parents over the 31-row 256-bit code with spread |
|---|---|---|---|---|---|---|---|
| yahoo item | 13,271 (24,898) | 5,830 / 4,136 / 3,246 | 3,150; 3,072 | 3,600; 3,450 (7,974) | 5,072; 4,794 | 6,156; 5,967 (13,199) | 3.85 (3.12) |
| LAION image | 10,616 (19,420) | 4,656 / 3,575 / 2,774 | 3,349; 2,678 | 5,511; 3,216 (6,878) | 7,929; 4,199 | 8,153; 4,919 (10,626) | 3.30 (2.82) |
| LAION text | 26,758 (52,506) | 15,097 / 11,441 / 9,945 | 15,058; 9,554 | 24,478; 13,058 (29,452) | 31,464; 15,816 | 33,404; 17,062 (38,032) | 2.05 (1.78) |

Three readings. (i) The code works on LAION as on yahoo once it has a spread, and the parent's is enough: it is
worth 1.04 on yahoo, 1.7 on LAION image queries and 1.9 on LAION text queries. Without it the 256-bit code on text
queries reads 24,478 rows where the parents read 26,758. The gate's measurement 4 has no spread on the coded key
and none on the parents it compares with. (ii) Coding costs 1.12 (yahoo), 1.20 (LAION image) and 1.37 (LAION text)
in rows against the exact sub-centre without memory, at 256 bits and with the spread; 1.56, 1.57 and 1.66 at 128
bits. (iii) Read across the flat columns: a 31-row cell with a 256-bit code lies between flat cells of 125 and 250
rows in distribution and between 250 and 500 for OOD text; a 125-row cell with the code reads what flat cells of
500 rows read, or up to 13% more. Nesting inside 2,000-row parents costs a factor 3 to 4 in cell size (the exact
sub-centre of a 31-row nested cell is worth a flat cell of about 110 rows), and the code the rest.

*Parents opened* [measured; `r3_codedmemory.py` for the lazy reader, `r5_bill.py` with `R5_SPREAD=1` for the reader
that opens the best P parents by μ_p + 3σ_p; 31-row cells, 256-bit codes, recall 0.9].

| corpus, queries | the flat order of parents reads | lazy reader, no spread: rows, parents opened, keys formed | best P, key with the parent's spread: rows at P = 8 / 12 / 16 / 24 / all |
|---|---|---|---|
| yahoo item | 6.5 | 3,600, 35, 2,247 | 5,019 / 3,913 / 3,716 / 3,540 / 3,450 |
| LAION image | 4.8 | 5,522, 62, 4,374 | 3,555 / 3,355 / 3,277 / 3,223 / 3,212 |
| LAION text | 12.7 | 24,480, 211, 14,068 | – / – / 16,511 / 13,994 / 13,064 |

The lazy policy opens 5 to 17 times the parents of the flat order. It need not: 12 parents on yahoo, 8 on LAION
image queries and 24 on LAION text queries give the rows of all parents open within 13%, 11% and 7%. That is still
1.7 to 1.9 times the flat order's parents, so bar S5 (b) (at most twice) is met at its edge by a reader that
prices an opening and failed by one that does not.

*A count with the reader's costs in it* [model on the measured counts above; `r5_bill.py`, `r8_tables.py`]. Unit:
one candidate row. From the open-cost study: an opening is 1,500 to 2,300 u today and 600 u for its cheap parent,
a cell read inside an opened parent (a run) about 300 u today and 50 u if made lean, a centre scored and ordered 15
to 21 u, a candidate row 3.5 to 5.5 u; so I take an opening at 400 or 130 rows, a run at 65 or 11, a centre at 4. A
key formed is priced at one row. A flat cell read is an opening. The flat side takes its best size from 31 to 2,000
rows with the gate's leave-out μ + ψσ rows; the nested side its best P. The centre scan is treated three ways: left
out on both sides; counted, with a stored level above any partition of more than 2,000 centres so that a quarter of
them are scored (the open-cost study's assumption); counted with no such level. Each entry is the nested total over
the best flat total, in that order of the three treatments.

| corpus, queries | nested design | opening 130, run 0 | opening 130, run 11 | opening 400, run 11 | opening 400, run 65 |
|---|---|---|---|---|---|
| yahoo item | 31 rows, 256-bit code | 1.02 / 0.86 / 0.61 | 1.23 / 1.00 / 0.71 | 1.01 / 0.90 / 0.79 | 1.66 / 1.42 / 1.24 |
| | 31 rows, exact sub-centre (leave-out) at the same price a key | 0.95 / 0.81 / 0.57 | 1.13 / 0.94 / 0.66 | 0.96 / 0.86 / 0.76 | 1.53 / 1.32 / 1.15 |
| | 125 rows, 256-bit code | 1.30 / 1.05 / 0.74 | 1.38 / 1.11 / 0.78 | 1.08 / 0.96 / 0.84 | 1.38 / 1.20 / 1.05 |
| LAION image | 31 rows, 256-bit code | 1.04 / 0.79 / 0.58 | 1.23 / 0.89 / 0.65 | 1.06 / 0.84 / 0.72 | 1.65 / 1.22 / 1.05 |
| | 31 rows, exact sub-centre (leave-out) at the same price a key | 0.93 / 0.73 / 0.53 | 1.08 / 0.81 / 0.60 | 0.96 / 0.78 / 0.67 | 1.45 / 1.10 / 0.94 |
| | 125 rows, 256-bit code | 1.32 / 0.94 / 0.69 | 1.41 / 0.99 / 0.73 | 1.17 / 0.91 / 0.79 | 1.43 / 1.08 / 0.93 |
| LAION text | 31 rows, 256-bit code | 1.08 / 0.97 / 0.77 | 1.35 / 1.19 / 0.94 | 1.09 / 0.94 / 0.94 | 1.94 / 1.63 / 1.63 |
| | 31 rows, exact sub-centre (leave-out) at the same price a key | 0.85 / 0.79 / 0.62 | 1.04 / 0.94 / 0.75 | 0.91 / 0.80 / 0.80 | 1.52 / 1.28 / 1.28 |

(The best flat size in these counts is 125 to 500 rows with the scan left out and 250 to 1,000 with it. With
16-word tables the coded entries rise by 0.01 to 0.06. A key priced at two rows, which is nearer the open-cost
study's 8 u to enter the order plus the key's own look-ups, adds 5 to 12% to the 31-row entries. The 5,511 and 5,522 rows for
LAION image queries are one code with and without a tie-break by cell index.)

What the count says. With the scan left out, a coded sub-cell never beats the best flat size: the first figure of
every coded entry is 1.01 or more. Whatever the nested design gains, it gains from scanning 339 or 500 centres where a
flat partition of 250-row cells scans 2,700 to 4,000, and a stored level above plain clusters buys the same thing
(chapter 6, §6.19: 3.6 to 10 times fewer centres scored at up to 5% more rows). With that level granted to the
flat side and a lean run, the 31-row coded cells are at 0.84 to 1.19 of the best flat size: a tie to within a
fifth. With today's run they lose in every treatment (1.05 to 1.94). With no stored level and a lean run they win
by 1.3 to 1.5 on in-distribution queries and by 1.06 on OOD text. The exact sub-centre at the price of a coded one
is 0.05 to 0.3 better, which is all the room a better code has. **So the code does not decide
anything; the cost of a run and the treatment of the scan do**, and this is the open-cost study's Part 3 with the
gate's missing counts put in. It is one seed, an idealised reader and assumed unit costs: a count to design the
next measurement with, not a result.


*The weakest links, in order.*

1. **The comparator.** Measurement 4 compares with the parents' centre order. The index orders parents with a
   spread, and plain smaller clusters are the alternative the leaves study already timed. Against the first the
   factor at 31 rows is 3.9, 3.3 and 2.1 with the parent's spread on the key (1.1 on OOD text without it); against
   the second the coded cell is a flat cell four to eleven times its size.
2. **The costs of opening a parent and of a run inside it**, and the numbers of each. The gate has neither for
   coded keys; the tables above give the counts on one seed. At today's costs the design loses in every treatment
   of the scan; at the open-cost study's targets it ties a flat partition under a stored level.
3. **One corpus, one seed, in-distribution queries only** in the gate's measurement 4. On OOD text queries the
   code's error is twice as large (0.54 against 0.25 to 0.28 at 256 bits), the code alone buys nothing over the
   parents' own order, and with the parent's spread it buys 2.05 at recall 0.9 and 1.78 at 0.95 with 24 parents
   opened where the flat order reads 13. On glove the gate has no coded arm, and a prize of 2.3 at most.
4. **The code.** A product quantiser with 256 words a sub-vector needs a per-query table of 256·n multiply-adds, 256
   centre scores, before any key is formed, and the gate's rotation a further n². Neither is in its count. With
   16-word tables (16 centre scores) the 256-bit code reads 8 to 12% more rows on the three query sets and the
   128-bit code 12 to 21% more. The index's own coder (S4 (b) arms (i) and (ii)) was not run by anyone.
5. **The reference with memory** in measurement 4's shares. It moves the shares (0.60 and 0.78 of the log gain
   against exact keys become 0.67 and 0.86 against leave-out keys, like for like) and the rows by 5 to 10% (F3).
   It is the least of the five.

### What I would ask for

The two measurements that would most change the decision:

1. **The coded sub-cell reader against flat clusters under one stored level of centres, in one count, with the
   opening priced.** Designs: flat clusters of 250, 500 and 1,000 rows under a stored level; 125-row and 31-row
   sub-cells in 2,000-row parents with stored int8 sub-centres and with 32 B codes, each with the parent's spread
   and the best-P policy. Corpora: LAION image and text, yahoo, glove; three seeds; leave-out keys. Counts first
   (rows, cells or parents opened, keys formed, centres scored), then time with the opening at today's cost and at
   600 u. F5's count is a first version on one seed with assumed unit costs. If the coded sub-cells do not
   beat the best flat size under a stored level by 1.3 in that count on LAION image and text, the direction closes
   for the approximate mode whatever a parent costs.
2. **The opening and the run, in place, after the open-cost study's cheap parent** (its §5.4: an opening of at most
   600 u and a further run of an opened parent of at most 50 u). F5's count turns on the run more than on anything
   else: at 65 rows a run the 31-row coded cells lose in every treatment of the scan, at 11 they tie or win. This is test S10 with a second
   line; the gate lists S10 as not run, and the open-cost study has since run it for today's reader.

Then, in order of worth: the index's own 16 B and 32 B levels as the sub-centre's code (S4 (b), arms (i) and (ii)),
on in-distribution and OOD queries, which decides chapter 6's item 10 for the code it names; the gate's
measurement 4 and S4 on LAION and glove with seeds (queued by the gate); and, for the theory, the ledger
restricted to the parents a query opens, held to F1's table. I do not ask for S7 (the leaf floor's level is not a
floor on yahoo for the reason given under §3.4) or S8.

## 5. Known against new

| Statement of §6 of the proposal | The proposal says | This referee |
|---|---|---|
| Composed sub-centres with no stored description, contiguous rows, sub-cells pruned by a key from precomputed products | known: Baranchuk, Babenko and Malkov 2018 | **Known** [cited: the formula c + α(s_l − c), L = 64, "up to half of the subregions without accuracy loss", seen as described above]. Their system keeps one byte a point for the query-independent term, which the proposal's does not need |
| K₁ × K₂ cells from K₁ + K₂ codewords; best-first enumeration | known: the inverted multi-index, NO-IMI and GNO-IMI, Faiss's residual coarse quantiser | **Known** [cited, unchecked]. The DEEP1B figures 0.321 against 0.315 are in Baranchuk et al., Table 2 [cited] |
| Tens of rows a cell with routing that does scale (SPANN) | known, the opposite design | **Known** [cited, unchecked] |
| Tree-structured and residual quantisation; successive refinability | classical | **Known** [cited, unchecked]. The proposal uses successive refinability for more than it gives at one shot (§1, Proposition 2.6) |
| Propositions 1.2, 1.3; the calibration ROW ≈ 50 | 1.2 is Corollary 6.21.3 with costs; 1.3 is proposal 02's; the calibration new | Agreed. 1.3 is the textbook balance of an inverted file's two costs. The calibration is a computation; not checked here |
| Proposition 2.1 | a corollary of Theorem U; new as an observation | **A restatement** of Theorem U on a coarser partition; the observation is fair and is weaker than it reads (§1) |
| Proposition 2.2 | new in these notes; routine | **A restatement**: the normal–normal posterior mean (rank by the shrunk estimate; the regression lemma of every text on Bayes estimates) inside Theorem 6.20.2's knapsack. New here only as that combination. Routine, and the proposal says so |
| Corollary 2.3; its identity with chapter 2's water level | rate–distortion; the identity new and elementary | The bound is textbook [cited, unchecked]. The identity with Theorem 2.3.6's water level and the ratio ‖a‖₂/‖a‖₁ = ρ_{g,ℓ} checks against chapter 2's statement and (6.6); **new here, an observation** |
| Identity 2.4 | analysis of variance | **Known** (one-way analysis of variance) |
| Lemma 2.5 | arithmetic; new as a caution | (a) is the leverage 1/b of a group mean and the influence of one point on a sample variance: **textbook**. (b) is linear algebra. As a caution on the prize curve it is **new to the program and it mattered**: S3 is the most consequential test of the gate |
| Proposition 2.6 | a corollary of Proposition W; new here | **A restatement**: the Gaussian bottleneck's optimal description is already a product over canonical coordinates (Chechik et al. 2005, as the static-floor referee read it), so that its bound adds over blocks is its form, not a consequence |
| Model 2.7 | a guess with a formula | The exponent K^(−2/k) is Zador's [cited, unchecked]; the ratio is a guess, untested |
| The decision on item 10 | new | An application of 2.2; **the measured half is the gate's** |
| Definition 3.2 as a level of LIMINAL; Proposition 3.3; §3.4 | a placement; new computations | Agreed |
| Proposition 4.1 | calculus; new here | Agreed |

The referee's Propositions A and B are of the same kind: A is the normal regression lemma once more; B is reverse
water-filling for a source with a common component, which I did not search for and expect to be known. **Nothing in
the proposal or in this report is a publishable theorem.** What could be written up is empirical: S3 (the
exact-spread prize of small cells is memory, 1.8 to 3.8 times in rows at 31 rows), and F1 (a group-shared residual
codebook explains as much score variance as free cells and reads twice the rows, because the share that matters is
the one in the query's own parents). The second would need glove and a second OOD pair before it is a finding and
not an observation on two corpora.

## 6. Is the gate sound?

**Method.** The idealised reader is stated at the head of every table and is the right instrument for a prize
curve. Its known optimisms are stated or small: the best ψ is chosen per recall on the test queries themselves, on
a grid of 11 values, for every arm alike; the fixed count has no stop; scores inside a read cell are exact. The
bars were fixed before the measurements and the gate reports its failures against them without moving them. Three
seeds agree to 0.05 on the ratios that carry the verdicts. S3 was run first when the theorist asked, and the gate
then rebuilt its prize curve without memory, which is the most valuable thing it did. Its negative verdicts follow
from its tables.

*What leave-out does not remove* (`r9_partition_memory.py`) [measured; seed 0; recall 0.9 and 0.95]. The leave-out
key takes the query's answers out of a cell's mean. The cell itself was fitted with those rows among its 31, and a
shared codebook was not, so the like-for-like comparison of free and composed cells could still favour the free
ones (the static-floor referee's R2). I refitted the nested cells twice from one initialisation per parent, on all
of a parent's rows and on its rows less every test query's answers (9,800 rows held out, then assigned to their
nearest sub-centre), with the same leave-out keys in both:

| corpus, queries, rows a cell | rows, cells fitted with the answers: 0.9 / 0.95 | fitted without them | ratio |
|---|---|---|---|
| yahoo item 31 | 3,354 / 8,266 | 3,513 / 8,641 | 1.05 / 1.05 |
| yahoo item 125 | 5,501 / 12,541 | 5,788 / 12,860 | 1.05 / 1.03 |
| LAION image 31 | 3,504 / 9,291 | 3,632 / 9,449 | 1.04 / 1.02 |
| LAION image 125 | 5,903 / 14,438 | 5,948 / 14,806 | 1.01 / 1.03 |

The partition remembers the answers by 1 to 5% in rows, about what one refit differs from another (my fit with the
answers reads 4 to 6% more than the gate's own). So the leave-out curve is honest to about 5%, and the factors of 2
between free and shared cells are not touched.

**Figures and comparisons in its summary that its tables do not support as written.**

- G1. *"Flat 31-row cells read 8.1, 6.5 and 4.3 times fewer rows than 2,000-row clusters on yahoo."* The leave-out
  table gives 7.9, 6.2, 4.3 for μ + ψσ and 8.0, 6.5, 4.7 for μ (`out/lo_all.csv`): the sentence mixes the two
  orders, and 8.1 is in neither. One seed (flat cells below 1,000 rows were fitted for seed 0 only).
- G2. *"The inverted multi-index is 4 to 16 times worse than exact cells."* The tables of `RESULTS.md` show 3.7 to
  9.5, for the learnt rotation. The 16 is the PCA rotation on LAION image queries, in the CSV only, and is not the
  arm to quote.
- G3. *"Keeps half to two thirds of the exact sub-centre's gain (S4: 0.5 to 0.63 of the log gain at ρ_e 0.4 to
  1)."* The 0.50 is a scalar quantiser on 32 principal coordinates at a distortion ratio of 0.38; the 0.63 is
  independent noise at ρ_e = 1. Neither is the code of the sentence. Measurement 4's own table gives 0.62 (128
  bits) and 0.80 (256 bits) on yahoo; on LAION I find 0.48 and 0.65 (image) and 0.37 and 0.53 (text).
- G4. *"In a bytes count pays at every size, 2.1 to 2.3 times below the parents."* (i) That range is the 31-row
  size; the same count gives 1.9 to 2.1 at 125 rows and 1.4 to 1.5 at 500. (ii) The count charges b/8 bytes a key
  and nothing for the quantiser's tables, 256·n bytes of products a query, 5,300 row-equivalents at its own 18.5 B
  a row on yahoo. (iii) The keys formed (2,214) are the exact-key reader's. (iv) The parents it divides by are in
  centre order (15,600 rows); with their spread they read 13,271 to 13,833. With the tables in, the best 12
  parents opened and the parents' own order as comparator, the 256-bit code is 1.3 times below the parents on
  yahoo (3,955 + 777 × 32/18.5 + 5,314 against 13,833); with 16-word tables it is 2.3 (4,346 + 1,344 + 332), and
  1.6 if the scan of the 339 parents is counted on both sides [computed from the gate's and my counts].
- G5. *"Coded error is worth less than independent noise of the same ρ_e (0.50 kept against 0.75 to 0.8 for noise
  at ρ_e ≈ 0.4): its error is shared across cells."* The ρ_e of S4 (b) is a distortion ratio, and the "predicted"
  column beside it, 1/(1 + ρ_e), is the law for independent noise (§1, Corollary 2.3). A distortion ratio of 0.38
  corresponds to a noise ratio of 0.61, where the noise test keeps about 0.76; so the gap stands at 0.50 against
  0.76. The explanation offered does not: a product quantiser after a random rotation, whose error is as much
  shared across cells, keeps 0.60 at a larger distortion (0.44). What the scalar arm does is drop every coordinate
  outside the pooled offsets' 32 principal ones, and by F1 the directions that matter are the ones private to the
  query's parents. The gate's S4 (b) on LAION image queries, added at 10:22, is the starkest case: that code leaves
  a distortion ratio of 0.11 over all cells, that is, it explains 89% of the offsets' score variance, and keeps
  0.49 to 0.56 of the log gain; the gate now writes that the error "falls on the cells that matter".
- G6. *"Data keep more than Proposition 2.2 says."* An artefact of the noise's scaling (F2). The gate's later
  S4 (a) on LAION holds the law to ±0.02 on image queries and reads the 0.12 on text queries the same way.
- G7. *"Composed keys read 2 to 4.7 times the rows of exact cells."* Against exact means, which carry memory that
  a composed key cannot have. The gate gives the like-for-like ratios in brackets (1.8 to 3.1 against leave-out
  means, three seeds, both corpora) and the summary quotes the larger. The verdict is the same.
- G8. *Verdict table, S1 (b): "membership ratio the smaller: holds (0.71 to 0.87 against key 0.92 to 0.97)".* The
  two ratios are in different units, by the test file's own definition: membership is a ratio of increments over
  the parents' share, the key ratio a ratio of total shares, which the parents' share pulls towards 1. As
  increments the key ratio is 0.70 (yahoo, 31), 0.74 (yahoo, 125), 0.80 (LAION image, 31) and 0.65 (LAION text,
  31) against memberships of 0.83, 0.83, 1.03 and 0.75: **in variance the key loses more than the membership in
  every setting**, and S1 (b) fails [computed from `out/s1_all.csv`]. In rows it is the other way, and the two
  losses are of the same order (membership 1.7 to 2.2, key 1.25 to 1.8 by F1's table).
- G9. *"Whose cost (S10) is unmeasured"; "the parent-opening cost that S10 must measure".* The open-cost study has
  measured an opening in place (§1). The gate's time model of measurement 2 is tagged provisional and nothing in
  its verdict rests on it.

**Smaller points.** The flat cells at 31 and 62 rows are fitted on 20·K rows with 8 iterations and the nested ones
on all their parent's rows with 12, so "flat beats nested by 1.6" compares two fits; the under-fitted one wins, so
the direction is safe. The quantiser of measurement 4 is fitted on the offsets it codes; at 500 rows a cell that is
5 offsets a codeword, and the 500-row column of that table should not be used. The control "one codebook a parent"
is a k-means inside each parent by another route, with one stored word a cell: it shows that the pipeline is not
broken, as the gate says, and nothing about cheap routing. Measurement 4's column with the exact spread (in the
CSV, not in `RESULTS.md`) reads 4,438 rows at b = 0, that is with no sub-centre at all and the cell's exact spread
alone: the purest display of S3's memory in the gate's files.

## 7. The state of the gate when this report was closed

Read again at 10:05, 10:35 and 10:45 UTC on 25 November; at the last the status was "complete for this round". Since the first reading (08:29) the gate has added
LAION seeds 1 and 2 for the nested cells (S3) and for `add` at G_lim, which confirm seed 0 to 0.05 on S3's ratios and
to 8% on the composed ratios, and glove, seed 0, flat and nested cells with leave-out keys: S3 fails there too
(leave-out over exact μ at 31 rows 1.34 flat and 1.37 nested; 2.8 and 3.4 with the spread), and flat 31-row cells
read 2.3, 2.0 and 1.4 times fewer rows than 2,000-row clusters at recall 0.9, 0.95 and 0.99, where exact keys said
6.1, 6.4 and 5.3. At 10:22 it added S4 on LAION seed 0:
the noise law to ±0.02 on image queries and up to 0.12 above on text queries, which is F2's finding by another
hand, and a scalar code on 32 pooled principal coordinates that keeps half the log gain at a distortion ratio of
0.11 (§6, G5). Measurement 5 on LAION is in. **Measurement 4 on LAION was not done** (stopped
after more than two hours), so F3 and F5 here are the only figures for coded sub-centres on LAION (256-bit code at 31
rows, no spread: 5,511 to 5,522 rows for image queries and 24,462 to 24,478 for text queries), on one seed and by the
referee's fit of the gate's recipe. They should be repeated with the gate's own script before anyone plans with
them. The verdict table and the summary of `RESULTS.md` were otherwise as quoted in §6.

## 8. What the track should stop believing, and what it may keep

*Stop believing.*

1. That a share of variance predicts rows below the cluster level. It did not across systems (F1), and it will not
   across cell sizes either, for the same reason.
2. That a key is good because its error is uncorrelated with it. The error's size depends on the parent's rank for
   the query.
3. "3 to 6 bytes describe a sub-centre's offset." At 32 bytes the measured relative error is 0.25 to 0.54.
4. That an opening costs 16 or 300 row reads.
5. That §6.11's exponent u holds at tens of rows a cell. It is 0.36 to 0.50 without memory where the chapter has
   0.62 to 0.69.
6. That the coded sub-centre "pays 2.1 to 2.3 times" (G4), and that it beats plain smaller clusters; the second
   has not been measured, and F5's count says it ties them at best once they have a stored level above their
   centres.

*Keep.*

1. Proposition 2.2 as the law of a noisy key, applied per parent (F2), and with it the first half of the decision
   on item 10.
2. Lemma 2.5 and the leave-out curve as the prize to plan with; for a private code of up to 256 bits it is right
   within 3 to 17% at 31 rows.
3. Proposition 1.2 as the arithmetic of a key's cost, with the measured keys per row.
4. The negative on shared codebooks, with its mechanism.
5. The open-cost study's order of work.

## 9. Computations

All under `theory/program/less-work/referee/small-cells/`, run as
`taskset -c 1 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 <script> …`; outputs (logs and JSON) are in the
scratch directory `/home/user/liminal-data/work/referee-small-cells/` and are not kept in the repository. numpy and
scipy; under 3 GB.

| Script | What it does | Used in |
|---|---|---|
| `rcommon.py` | the gate's `curves`, `at`, k-means and leave-out mean, copied | all |
| `r1_structure.py <corpus> <kind> <size>` | refits the gate's `add` system at G_lim; sizes, local ledger, tail slope, clairvoyant rows, beside the gate's free cells | F1 |
| `r2_noise.py <corpus> <kind>` | the offsets' variance by parent rank; S4 (a) with corpus-wide and per-parent noise, with and without memory; the quantities of Lemma 2.5 | F2, F3 |
| `r3_codedmemory.py <corpus> <kind> [sizes]` | measurement 4's codes of the mean and of the leave-out mean; 16-word tables; the lazy reader with coded keys | F3, F5 |
| `r4_model.py` | B_leaf by quadrature; Proposition 2.2 by simulation; Lemma 2.5 (a); Corollary 2.3; Proposition A's prediction; Proposition B's bracket; Proposition 2.1 on discrete laws | §1, §3 |
| `r5_bill.py <corpus> <kind> <size>` (and with `R5_SPREAD=1`) | rows, cells read and keys formed against parents opened, for exact and coded keys; the flat sizes beside them | F5 |
| `r6_tables.py` | F1's tables from the JSON outputs | F1 |
| `r7_spread.py <corpus> <kind> <size>` | coded keys with the parent's spread, against the parents' own orders | F5 |
| `r8_tables.py` | F5's tables and the count with an opening, a run and the scan priced, from the JSON outputs | F5 |
| `r9_partition_memory.py <corpus> <kind>` | nested cells refitted with and without the test queries' answers | §6 |

Not done: glove; any seed but 0; the gate's `rvq`, `tree` and `imi` arms (not refitted); measurements 5 and 6;
`cost.py` and the proposal's bill; anything in the library.

## 10. Symbols (local to this report)

| Symbol | Meaning |
|---|---|
| F1 to F5 | this report's findings; G1 to G9 its remarks on the gate's summary |
| β_c | the regression coefficient, inside parent c, of a key's offset from μ_c on a row's score (F1) |
| e_a, c_a | an answer's height s_a − μ_c over its parent's mean, and its cell's key less μ_c (F1) |
| M_c, W̄_c, v_m | a cell's sample-mean offset S_c + W̄_c, the mean of its leaves' own parts, and v_s + v_w/b (Proposition A) |
| ϑ″ | the share of the level that a (noisy) sample mean makes, ϑ_c + λ(v_s + v_w/b) |
| D*(B), ν_j, B* | the distortion–rate function of Proposition B, its weighted variances, and the bits at which the water reaches the rows' own parts |
| P | the number of parents opened by the best-P policy (F5) |
| u (unit) | one first-level row read, the open-cost study's unit; not chapter 6's exponent u, which is named where used |
