# F8 Back-Reference Verification Report

**Type:** Verification only. No code was modified to produce this report — `core/rules.py`,
`parsers/back_reference_resolver.py`, `parsers/structure_parser.py`, `parsers/question_parser.py`
are all used exactly as approved. Full data: `f8_back_reference_report.csv` (476 rows) alongside
this file.

## Method and an important environment caveat

The real Stage-1 extraction (`core/layout_analyzer.py`) imports `fitz` (PyMuPDF), which in this
project's `venv` is compiled for macOS. It cannot execute in this sandbox (Linux) — attempting to
import it fails with `invalid ELF header`, and there is no network access here to install a Linux
build. `pdfplumber` is available in this sandbox instead, so Stage-1 extraction was reproduced
using the **same strategy** the real code uses — a fixed page-width/2 column split, left column
before right, each column's text run through the real `TextCleaner`/`HEADER_PATTERNS` — via
`pdfplumber` crop + `extract_text()` instead of `fitz`'s `get_text("blocks")`. Everything
downstream of that one substitution is the real, unmodified project code: `StructureParser`,
`QuestionParser`, `is_back_reference()`, and `resolve_back_references()`.

This was run against the actual `input/BPSC_PYQ_2026.pdf`, all 680 pages, no sampling.

**This substitution is a real limitation worth being upfront about**: pdfplumber's crop-based
extraction and fitz's block-based extraction can split text differently right at the column
boundary, and one concrete artifact of this showed up directly in the results (see "topic
contamination" below) — a page header fragment ("...JOIN @APNAPDFS") sometimes lands as its own
line in a way that gets misclassified as a heading. This is a genuine, pre-existing gap in
`HEADER_PATTERNS` (it doesn't only show up because of my substitution — see below), but the exact
frequency of where it lands could differ slightly from a real fitz-based run.

## Headline numbers

- 4,941 blocks were parsed by the current `StructureParser`. This is roughly **2.2× the ~2,217
  questions** the original PDF analysis counted via `Ans.` pattern frequency — a large share of
  these blocks are not real, distinct questions. 467 of the 4,941 (9.5%) have **zero options**,
  which is a direct, quantifiable symptom of Failure Mode F2 (internal numbered/bulleted statement
  lines inside "Consider the following statements" questions being mis-detected as new question
  starts) — a gap already documented in the migration plan, not something new introduced here.
  This matters directly for this task: it means "the previous entry in the parsed list" is
  sometimes not a real previous *question* at all, just a fragment.
- 476 explanations were classified as back-references by the real `is_back_reference()` — close
  to the ~498 estimated in the original architecture document, a reasonable sanity check that
  detection is working at the right order of magnitude despite the segmentation noise above.
- Of those 476: **356 resolved, 120 did not** (25%).

## Does every back-reference refer to the immediately preceding question?

**Where resolution succeeded, yes, consistently.** I read the full raw block text (not just the
parsed fields) for 8 resolved sample cases spanning single-hop and multi-hop chains (a 4-deep
chain: Buddhist Councils, index 36→39→40, each correctly inheriting the real explanation from
index 35). In every one, the immediately preceding parsed question was unambiguously the correct,
on-topic source — Harappan ploughed fields, the Ninth Mandala of the Rigveda, Buddha's birthplace
and first sermon, the four Buddhist councils. I did not find a single case, in resolved samples or
in the 12 unresolved samples read in full, where the *correct* referent was something other than
the immediately preceding question. **The premise itself holds up.**

**Where resolution failed, it is essentially never because the premise is wrong** — it's almost
always because a *different*, pre-existing bug (heading/topic misclassification, unrelated to F8)
incorrectly blocks a resolution that would otherwise be correct. Breaking down all 120 unresolved
cases by root cause (computed over the full set, not just the sample):

| Root cause | Count | Share |
|---|---|---|
| Previous question has a real explanation, but is classified as a **different heading** (subject/chapter/topic mismatch) purely due to noise in the topic string (see below) — resolution incorrectly blocked | 48 | 40% |
| Same heading, but the previous question is *itself* an unresolved back-reference — a cascade from one of the other rows in this table, not a new root cause | 55 | 46% |
| Different heading, and the previous question genuinely has nothing usable either (plausible legitimate heading-boundary case, matches architecture's expected behavior) | 12 | 10% |
| Same heading, but the previous entry's raw explanation is literally empty — a segmentation fragment (F2), not a real question | 5 | 4% |
| Start of the entire document (no previous question at all) | 0 | 0% |

**The 48 "blocked by a different heading" cases are the important finding, and all 48 of them
share the exact same signature**: the topic string for one side of the pair contains a leaked
watermark or footer fragment — either the literal string `OIN @APNAPDFS` (the tail end of "...JOIN
@APNAPDFS" that `HEADER_PATTERNS` failed to strip because the regex requires the line to *start*
with "Join @Apnapdfs", not contain it) or a footer fragment shaped like `"<number>) General
Studies"` (e.g. `"47) General Studies"`, `"78) General Studies"`) — the running footer is `General
Studies` alone, but `HEADER_PATTERNS`' page-number rule only matches a bare `"(47)"`, not `"47)
General Studies"` glued onto the same line, so it survives cleaning and gets misread by
`is_heading()` as a real chapter/topic line. Once that happens, the next question inherits a
garbage "topic," it no longer matches the previous question's real topic, and my (approved) F8
resolver's same-heading scoping — which is doing exactly what it was designed to do — correctly
refuses to cross what it believes is a heading boundary. **The resolver is behaving correctly
given its inputs; the inputs are the problem.**

### Concrete counter-example: Q2 / Q1 (Bihar section, "Jahangir")

This is the clearest single illustration, read directly from `raw_block_lines` (not the cleaned
fields):

- **Previous question** (parsed index 304): *"During the time of which Mughal Emperor did Sir
  Thomas Roe come to India?"* → Ans. (c) Jahangir. Real explanation present:
  > William Hawkins (1608-1611 A.D.) was the first English ambassador sent by the East India
  > Company to Jahangir's court... He conferred on Hawkin**psd th f e** s title of
  > **a n** 'English Khan' and arranged his marri**Aage p**with an Armenian **@** woman. Sir
  > Thomas Roe wa **o** s ith**n**e first ambassador sent by **J** King James I, who came to
  > Jahangir's court.
- **Current question** (index 305): *"Whom of the following Englishmen did Jahangir honour with
  the title 'English Khan'?"* → Ans. (a) Hawkins → explanation: `"See the explanation of the
  above question."`

These two questions are unmistakably a matched pair — the second is *directly answered* by the
first's explanation. Yet resolution fails, because the current question's topic field is
`"47) General Studies"` (the footer-leak artifact above) while the previous question's topic is
`"Jahangir"` — a spurious mismatch, not a real heading change. This also directly confirms
Failure Mode F1 in the wild, not just as a theoretical risk: the bolded fragments above
(`psd th f e`, `Aage p`, `@`, `o`, `n`, `J`) are exactly the scattered rotated-watermark
characters the frozen architecture predicted would interleave into real prose.

## Representative sample (full 476 rows in `f8_back_reference_report.csv`)

| Q# | Raw explanation | Prev Q# | Previous explanation (truncated) | Resolved explanation | Status |
|---|---|---|---|---|---|
| 10 | See the explanation of the question above. | 9 | A terracotta replica/model of a plough has been found from Banawali... | *(same as previous)* | RESOLVED |
| 4 | See the explanation of the above question. | 3 | There are a total of 10 Mandalas in the Rigveda... | *(same as previous)* | RESOLVED |
| 3 | See the explanation of the above question. | 2 | Gautama Buddha was born in 563 B.C. in the Lumbini grove... | *(same as previous)* | RESOLVED |
| 9 | See the explanation of the above question. | 8 | See the explanation of the above question. | Resolved transitively (2 hops) to the First Buddhist Council explanation | RESOLVED |
| 10 | See the explanation of the above question. | 9 | See the explanation of the above question. | Resolved transitively (3 hops), same source | RESOLVED |
| 6 (Vikramashila) | See the explanation of the above question. | 5 | See the explanation of the above question. | *(none — blocked)* | UNRESOLVED — chain cascade, root cause is further back |
| 2 (Jahangir/Hawkins) | See the explanation of the above question. | 1 | William Hawkins (1608-1611 A.D.)... [see full example above] | *(none — blocked)* | UNRESOLVED — false heading-boundary (topic noise) |
| 10 (Sati Pratha) | See the explanation of the above question. | 4 (mismatched local numbering — a separate, already-known gap) | Lord William Bentinck became the Governor-General in 1828... | *(none — blocked)* | UNRESOLVED — false heading-boundary (topic noise) |
| 18 (Arya Samaj founded when) | See the explanation of the above question. | 17 | Dayanand Saraswati (Mool Shankar) founded the Arya Samaj in Bombay in 1875... | *(none — blocked)* | UNRESOLVED — false heading-boundary (topic noise) |
| 3 (Indian Association led by) | See the explanation of the above question. | 2 | On 26 July, 1876, Surendranath Banerjee... founded the Indian Association... | *(none — blocked)* | UNRESOLVED — false heading-boundary (topic noise) |

(Every row above was read from the actual PDF content via the real pipeline; full raw text for
all 476 is in the CSV, not truncated there.)

## Answer, directly

**Yes** — every back-reference sampled, and every resolved case in the full run, points to the
immediately preceding question. I found no counter-example to that specific premise. The 120
unresolved cases are not counter-examples to "back-references point to the immediately preceding
question" — they're near-entirely (86%, 103/120) a **different** bug: topic/heading
misclassification (driven by a `HEADER_PATTERNS` gap that lets footer/watermark fragments survive
into the topic field) causing the resolver's heading-scoping to incorrectly treat an adjacent,
on-topic question as belonging to a different section. A further 4% (5/120) trace to
over-segmentation (F2) producing content-less fragment "questions." Only 10% (12/120) look like
genuine, expected heading-boundary cases with nothing to inherit.

No code was changed to produce this report.
