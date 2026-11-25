# LIMINAL research notes

One set of notes for the mathematics of LIMINAL: what is proved, what is measured, what is open. The studies in
[`../research/`](../research/) stay as the record of how each result was reached; these notes are the place to read the
result.

## Chapters

| File | Subject |
|---|---|
| `00-notation.md` | The problem, the two kinds of query, an outline of the index, and the symbols every chapter uses |
| `01-certificates.md` | Deterministic certificates. Part I: the per-row certificate, the dual basis, the codes and the integer kernel. Part II: deciding rows from cluster data and the key, and what that can buy. Then the open defects of the build |
| `02-floors.md` | Lower bounds on certified width per bit: the volume floor, the water-filling and head-and-tail floors, the earlier floors they supersede; then floors for readers and instance-optimality of prefix reading |
| `03-randomised.md` | The randomised levels. Part I: the guarantee as built (the error law, a rounded rotation on the query side, the constants). Part II: what any rule must pay (the seed's width, the lower bound in a restricted class, the union over N) |
| `04-cost-laws.md` | What a query must read: shells, exponents, hardness, scaling with N |
| `05-bytes.md` | How a row's bytes are spent: the hand-over from deterministic to randomised levels, the rate–margin law, the price of a stored scalar |
| `06-approximate.md` | Approximate k-NN: the cluster order, the stop and the law of the read; statistical widths and the measured level width; hierarchies and the tree model; visible sets |
| `07-open-problems.md` | Conjectures, named gaps, the Editor's queries, and the work in progress or owed |
| `08-ruled-out.md` | What the program tried and did not adopt, with the bar each proposal was held to |
| `LEDGER.md` | Every claim in one table: status, chapter, original source |
| `program/STATE.md` | The program's current state: what entered the chapters, what is owed, what needs the machine |
| `program/LOG-2026-11-21.md` | The program's running log of 21 November 2026, frozen; the chapters cite its measurements |
| `program/<track>/` | Each track's notebook, claims and referee reports; not part of the notes until refereed |

## Status tags

Every statement carries one tag and its source (file and section).

- **[proved, refereed]**: a proof that an independent referee has checked.
- **[proved, unrefereed]**: a complete proof nobody else has checked.
- **[sketch: gap named]**: an argument with a stated hole.
- **[conjecture]**, **[refuted]**.
- **[measured]**: counted or timed on real data; say the dataset, the size and the script.
- **[computed]**: a number from floating-point evaluation of a proved inequality.
- **[model]**: derived under a stated model of the data.
- **[cited]**: a published result, source read; **[cited, unchecked]**: quoted from memory or a summary.

A tag is never upgraded in transcription. A result enters a chapter as [proved, refereed] only after a falsification
attempt and a referee's report, both kept under `program/`. A statement or proof that a referee writes itself, as a
restatement or a repair, is [proved, unrefereed] until someone other than its writer has read it, even though the
referee read the text it replaces.

## Rules for writing here

The reader is someone with university mathematics who is not a researcher in this area. They should be able to follow
each chapter without its sources.

**Content and status.**

- Use the symbols of `00-notation.md`. A chapter that adds a symbol defines it where it is first used and lists it
  in a symbol table at the end of the chapter.
- A proved result is given with its full proof.
- Where two sources disagree, or a proof looks wrong, keep the source's status and record the point under
  "Editor's queries" at the end of the chapter. Do not repair a proof silently. Rewording for clarity never changes
  what a statement says or the tag it carries.

**Exposition.**

- A chapter opens with the question it answers, how its parts fit together, and a map of its results.
- A section opens with a short paragraph saying what problem it solves and how.
- Define every object before a statement uses it. Describe what is stored or computed before bounding it.
- State a result exactly, then say in a sentence or two why it matters. Do not describe a result only by its purpose.
- Call things what they are. A model, a remark, a design description or a measurement is not a proposition.
- When a result from another chapter or the literature is used, state it in one line at the point of use.
- Where a picture carries the idea, draw it (see Figures). Where a sentence of geometry does, use that instead of a
  paragraph of algebra.
- Be concise. Say each thing once, and keep the history of a statement out of the main text.
- Speak of **in-distribution** and **out-of-distribution (OOD)** queries in arguments. In measurements, name the
  query set used, e.g. "OOD (text prompts against image embeddings)".
- British spelling. Short sentences, with the relation between them stated.

**Layout of a section.**

1. The main text: setting, definitions, results with proofs, and what each result buys.
2. *Status and sources*: one block per section, holding each result's source files, the referees' verdicts and the
   history of restatements.
3. *As built*: where the code departs from the statements, its floating-point allowances, and file and line
   references.
4. *Measured* [measured]: a one-sentence summary first, then the figures, each with its dataset, size and script.
   A figure from a model or a computation carries its own tag.

Blocks 2–4 are omitted when a section has nothing for them.

**Figures.** Figures are SVG files in `fig/`, named `<chapter>-<topic>.svg`. Each is drawn on a white background so that
it reads in dark mode, and is referenced from the text as `![caption](fig/<file>.svg)`. Everything other than figures
is plain Unicode in Markdown.

## The program (started 21 November 2026)

The tracks and checks below ran in the first pass, each in its own directory under `program/`. Each line says where its
outcome now stands in the chapters; `program/STATE.md` gives the statuses and what is owed.

1. **Floors** (`floors/`): one floor for the head and the tail together. The water-filling floor settles Conjecture 2.9.1 and is in chapter 2, §2.3. The extensions and the transport claims have a referee's report and have not
   entered the chapters.
2. **Confidence, lower bounds** (`confidence/CLAIMS.md`): what the confidence constant must cost. R9 corrected and the
   union over N items is in chapter 3, §3.17; the lower bound in a restricted class and the confidence tax are in
   §§3.12–3.16; the withdrawn statements are in chapter 8, §8.7.
3. **Confidence, design** (`confidence/DESIGN-CLAIMS.md`): the hand-over from deterministic to randomised levels, the
   rate–margin law and the price of a stored scalar. These are in chapter 5, and coding every block at 56 B,
   which was withdrawn, is in chapter 8, §8.7.
4. **Codes** (`codes/`): table-decodable codes for the randomised levels. The track closed them as a drop-in, and its
   result, the nesting loss, is in chapter 8, §8.2.
5. **Approximate** (`approximate/`): the stop on expected misses, the per-query spread, the level width and the tree
   model. They are in chapter 6, §6.9, §6.13 to §6.18 and §6.20, and the dropped stop is in chapter 8, §8.3.
6. **Partition** (`partition/`): whether k-means is the right way to group rows. No alternative cleared its bar
   (chapter 8, §8.4), and the defect it found in the grouping is chapter 1, §1.9, defect 8.
7. **Rotations** (`rotations/`): structured rotations, a shared dither, and a rounded rotation on the query side. The
   rounded rotation and what a seed promises are in chapter 3, §3.3 and §3.11; the structured rotations and
   the dither are in chapter 8, §8.5 and §8.6.
8. **Referees of the kernel and of the sorted range** (`kernel/`): the cluster cut, the sorted range and the integer
   kernel read against the code. Their restatements are in chapter 1, §1.7 and §1.6, and the defects they found are in
   §1.9.
9. **Stage 0 checks** (`stage0-floor-check/`, `stage0-block-norms/`): a numerical attack on the floor, which refuted
   nothing (chapter 8, §8.8), and block norms on out-of-distribution queries, which were dropped (chapter 8, §8.1).
10. **Library** (`library/`): prior art, and every citation given from memory. Its corrections are in chapter 7, §7.4,
    and in the chapters' sections on prior work.
11. **Less work** (`less-work/`, 24 to 25 November 2026): reading fewer clusters and rows in approximate k-NN.
    Proposals, four referee reports and eight gates on real data; index and outcomes in `less-work/README.md`, the
    implementation list in `less-work/HANDOVER-implementation.md`. Nothing has entered the chapters; what is owed is in
    `program/STATE.md`.
