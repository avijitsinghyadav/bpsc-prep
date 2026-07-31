# Migration Plan — `tools/pdf_parser` → Frozen Architecture Compliance

**Status:** Plan only. No code written, no files moved/renamed/deleted, no Flutter code touched,
per your decision. Scope is entirely inside `tools/pdf_parser`.

**Governing decision (yours, recorded here for reference):** `tools/pdf_parser` is canonical.
Evolve it incrementally in place. No package renames, no file moves, no folder redesign, no
deletion of older implementations without explicit approval, no Flutter changes.

**How this plan reads:** §1 is the requirement-by-requirement map (frozen architecture → current
code, one row per requirement, status = Already / Partial / Missing). §2 is the priority-ordered
work list — ordered by how much each item affects the correctness of the actual output dataset,
not by how far it is from the architecture's stage diagram. §3 flags a few things worth verifying
empirically before committing engineering time to them.

---

## 1. Requirement Map

### Stage 0 — Index harvesting

| Requirement | Current implementation | Status |
|---|---|---|
| Parse printed INDEX (pages 3–4) into a structured page-range → Subject/Topic lookup, as its own reviewable artifact | Nothing parses the INDEX. `core/rules.py` hardcodes `SUBJECTS` (9 names) and `HISTORY_CHAPTERS` (3 names, incomplete, and not actually referenced by the active `structure_parser.py`) | **Missing** |
| All later stages assign Subject/Topic from this lookup, never from re-guessed heading heuristics | `structure_parser.py`'s `is_heading()` guesses headings from line length/capitalization/word-count statistics | **Missing** (current approach is the thing this stage exists to replace) |
| Local-numbering validation per heading's page range depends on this lookup existing | No local-numbering validation exists at all (see Stage 4) | **Missing** |

### Stage 1 — Geometric page reconstruction

| Requirement | Current implementation | Status |
|---|---|---|
| Use `pdfplumber` for character-level position + rotation metadata | Uses PyMuPDF (`fitz`) throughout | **Missing** (different library — see §3 for why this needs a decision, not just a swap) |
| Drop non-upright characters (F1: rotated watermark filtering) | `text_cleaner.py` strips lines matching fixed `HEADER_PATTERNS` strings — this catches the fixed header/footer text but not the rotated diagonal watermark's scattered fragments, which interleave *inside* real lines rather than appearing as their own line | **Missing** for the F1 case specifically; header/footer line-stripping itself is **Already** implemented |
| Drop fixed header/footer text | `core/rules.py` `HEADER_PATTERNS` + `text_cleaner.py` | **Already implemented** |
| Compute column split per page from actual x0-coordinate distribution; single-column fallback for non-two-column pages | `core/layout_analyzer.py` splits at a hardcoded `page_width / 2` unconditionally, no fallback | **Partially implemented** — produces a usable split for ordinary two-column body pages (297.5pt midpoint happens to sit inside the real ~292–302pt gutter), but has no defense against chapter-banner/full-width/front-matter pages, which a fixed split will corrupt silently (see §3) |
| Cluster words into lines by vertical proximity per column; sort top-to-bottom, left-to-right | `layout_analyzer.py` does perform column-then-line ordering | **Already implemented** (mechanism differs from the pdfplumber-based approach described in the architecture, but the output ordering requirement is met) |
| Reassemble split ordinal suffixes (F4: `"48"` / `"th"` merge) | No handling found anywhere in `layout_analyzer.py`, `document_builder.py`, or `text_cleaner.py` | **Missing** |
| Continuous document-wide token stream, no state reset at page boundaries | `document_builder.py` does iterate and join pages into one stream | **Already implemented** |

### Stage 2 — Line classification

| Requirement | Current implementation | Status |
|---|---|---|
| Recognized heading, cross-checked against Stage-0 index | Heading detection is statistical guessing (see Stage 0) | **Missing** (blocked on Stage 0) |
| Question-start marker: regex **and** parser state = ready | `structure_parser.py` uses a state-machine-like approach with `pending_question` handling for split "N.\n\<text\>" headings — a real, working piece of state-aware logic | **Partially implemented** — handles one specific split-line case correctly, but does not implement the full `READY_FOR_NEXT_QUESTION` gating described for F2 (see Stage 3) |
| Option line split by bounding-box position, not newline count (F13: shared-line options) | `core/rules.py` has `OPTION_PATTERN`/`OPTION_SPLIT_PATTERN`/`OPTION_PREFIX_PATTERN` — regex-based splitting exists and appears to target this exact case | **Partially implemented** — regex-based rather than geometry-based; likely handles the common cases but has no bounding-box fallback for ambiguous option-text containing something that looks like a marker |
| Answer line: regex family covering every `Ans` variant (F5) | `core/rules.py` `ANSWER_PATTERN = r"^Ans\.?"` matches `Ans.`/`Ans` on one line; `question_parser.py` `parse_answer()` also correctly special-cases `"(*)"` → `DISPUTED` | **Partially implemented** — single-line variants and F9 (`*`) are handled correctly; the `"Ans.-"` -then-letter-on-next-line split variant is **not** handled and silently corrupts both the answer and the explanation field for affected questions |
| Explanation back-reference line, detected as its own line type | No distinct detection — `parse_explanation()` joins all remaining lines as explanation text regardless of content, so a back-reference sentence is stored as literal prose, not recognized as a signal | **Missing** |
| Exam-source tag line | `core/rules.py` `EXAM_PATTERN`, parsed inline in `question_parser.py`'s `parse_exam()` | **Partially implemented** — a single pattern family exists; unclear from static reading alone whether it covers the full range of variants documented in F5 (see §3, worth testing against real samples before judging further) |

### Stage 3 — Finite-state question assembly

| Requirement | Current implementation | Status |
|---|---|---|
| Full state machine: `READY → ACCUMULATING_STEM → ACCUMULATING_OPTIONS → AWAITING_TAG_OR_ANSWER → ACCUMULATING_EXPLANATION → READY` | `structure_parser.py` has partial state awareness (the `pending_question` mechanism) but not this explicit state set; `question_parser.py` instead does a fixed sequential parse (`parse_number` → `parse_question` → `parse_options` → `parse_exam` → `parse_answer` → `parse_explanation`) over an already-segmented block | **Partially implemented** — the sequential-field-parse approach works for a cleanly-segmented standard MCQ block, but doesn't have the internal state needed to disambiguate F2 robustly within the stem itself |
| F2: numbered lines inside `ACCUMULATING_STEM` never treated as new questions | Not explicitly guarded against at the state level; depends on however the block was already segmented upstream | **Missing** / unverified — needs a real statement-based-question sample tested end-to-end to confirm actual current behavior (see §3) |
| Assertion-Reason sub-flow: structured `assertion`/`reason` fields | No detection or field extraction anywhere — Assertion-Reason questions are parsed as if they were standard MCQs | **Missing** |
| Match-List sub-flow: paired-column extraction via geometry | No detection — Match-List tables are parsed as if they were standard MCQs, which per the architecture's own finding (F11) means the interleaved-row content is likely already garbled at the Stage 1 layout-analysis step | **Missing** |
| Sequence-ordering sub-flow, modeled as its own subtype | No detection | **Missing** |

### Stage 4 — Local numbering & back-reference resolution

| Requirement | Current implementation | Status |
|---|---|---|
| Validate local numbers form contiguous `1..N` per heading (F6) | No such check anywhere in `validators/question_validator.py`, `validator.py`, or elsewhere | **Missing** (blocked on Stage 0 providing heading boundaries) |
| Transitive back-reference resolution, walking backward until a real explanation is found (F8) | None — `"See the explanation of the above question."` is stored verbatim as the explanation text, unresolved, for every affected question (~22% of the corpus per the original document analysis) | **Missing** — highest-volume correctness gap in the whole codebase |

### Stage 5 — Field normalization

| Requirement | Current implementation | Status |
|---|---|---|
| Synthetic globally-unique id, never the printed local number | `models/question.py`'s `Question` dataclass has a `question_number` field but no separate synthetic `id`; `question_number` appears to be the printed local number, which is explicitly not unique (F6) | **Missing** |
| Exam tag parsed via regex family with guaranteed verbatim fallback | `parse_exam()` produces a single `exam: str` field (with a code comment noting a planned future `list[Exam]` conversion); no evidence of a distinct "verbatim raw fallback always retained" guarantee | **Partially implemented** |
| Subject/Topic assigned from Stage-0 lookup; Chapter from nearest sub-heading | Subject/Chapter/Topic come from the heuristic heading-guessing path (`ParserContext`), not an INDEX lookup | **Missing** (blocked on Stage 0) |
| Whitespace-normalized line joining preserving intentional structure | `parse_question()`/`parse_explanation()` do join wrapped lines | **Already implemented** for the general case; not verified against match-table row structure since Match-List isn't handled distinctly yet |

### Stage 6 — Confidence scoring

| Requirement | Current implementation | Status |
|---|---|---|
| Numeric confidence score per question from the documented signal set (answer resolution, option count, exam-tag match quality, local-sequence contiguity, explanation resolution state) | No confidence field anywhere in `Question`/`ValidationResult` | **Missing** |
| Automatic penalty for Mental Ability/Math/Reasoning-sourced questions (F7, §11) | No subject-aware scoring of any kind; Math questions are treated identically to every other subject with no flag | **Missing** |

### §8 — Automated validation pipeline

| Requirement | Current implementation | Status |
|---|---|---|
| 1. Schema validation against §10 JSON Schema | No JSON Schema exists; `json_exporter.py` writes whatever shape `Question` happens to be | **Missing** |
| 2. Referential validation (`correctOptionIndex(es)` in bounds, type/shape match) | Not checked | **Missing** |
| 3. Local sequence validation (F6) | Not checked | **Missing** |
| 4. Near-duplicate detection | Not checked | **Missing** |
| 5. Answer-resolution validation (force-flag `(*)`/missing) | `QuestionValidator` does check `answer_status != MISSING`, and `parse_answer` does correctly detect `(*)` as `DISPUTED` rather than guessing | **Partially implemented** — the detection exists; the formal flagging/`reviewReason` metadata described in the schema does not |
| 6. Back-reference chain validation (F8) | Not checked (no chain resolution exists to validate) | **Missing** |
| 7. Content-plausibility heuristics (length sanity, no empty options) | `QuestionValidator` checks non-empty stem, ≥4 options, non-empty explanation — a real but partial version of this | **Partially implemented** |
| 8. Aggregate/statistical checks against corpus-size and per-subject expectations | `report/parser_statistics.py` prints counts but does not gate/fail on deviation | **Partially implemented** (reporting exists, enforcement doesn't) |
| 9. Confidence-threshold gating | Not possible yet (no confidence score exists) | **Missing** |

### §9 — Manual review workflow

| Requirement | Current implementation | Status |
|---|---|---|
| Review workbook export (`questionId`, `flagReasons`, `confidenceScore`, `sourcePageNumber`, `headingPath`, verbatim fields, correction/decision columns) | Nothing produces this; `output/invalid_question.txt` exists but is a plain text dump from `question_validator.py`'s failures, not a structured review-ready export | **Missing** |
| Priority ordering of review queue (unresolved answers → structural types → Math → everything else under threshold) | N/A, no queue exists | **Missing** |
| Merge step re-ingesting reviewer decisions by question id, re-validated | N/A | **Missing** |
| Release gate (empty flag queue or explicitly accepted known issues) | N/A | **Missing** |

### §10 — Final JSON schema

| Requirement | Current implementation | Status |
|---|---|---|
| `packVersion`, `generatedAt`, `sourceDocument` (with checksum) envelope | `json_exporter.py` writes a flat list of questions with no envelope | **Missing** |
| Normalized `subjects[].topics[].chapters[]` entities | Subject/Chapter/Topic are repeated flat strings per question, not a normalized entity tree | **Missing** |
| `type` discriminator (`single_correct`/`multi_correct`/`assertion_reason`/`match_list`/`sequence_order`) | No `type` field; every question is shaped identically | **Missing** |
| `correctOptionIndex` / `correctOptionIndexes` as an array-capable pair | `answer: str` single field | **Missing** |
| `assertion`/`reason`/`matchPairs` type-specific fields | Not present | **Missing** (blocked on Stage 3 sub-flows) |
| `translations[]` (language-scoped question/options/explanation) | Flat `question`/`options`/`explanation` strings, no language wrapper (acceptable for now — bilingual content is explicitly a later-edition concern per SRS, not urgent) | **Missing**, low urgency |
| `provenance` block (`sourcePage`, `localPrintedNumber`, `headingPath`, `extractionConfidence`, `needsManualReview`, `reviewFlags`) | Not present — no page-number tracking through the pipeline at all currently, which also means the manual-review workflow above has nothing to link a flagged question back to its exact PDF page | **Missing** |

### §11 — Math/Mental Ability handling

| Requirement | Current implementation | Status |
|---|---|---|
| Single unified pipeline, no separate Math code path | Correct by omission — there is in fact only one code path today, so this requirement is trivially satisfied, though not for the intended reason (no scoring exists to *not* branch on) | **Already implemented**, coincidentally |
| Confidence penalty specifically for Math/Mental Ability page range | No confidence scoring exists at all | **Missing** |

---

## 2. Priority-Ordered Work Plan

Ordering principle, per your instruction: rank by how much each item currently corrupts or omits
real output data, not by distance from the architecture's diagram. An elegant Stage-0 INDEX
parser that nobody needs yet ranks below a one-line bug that is silently destroying data right
now.

**Tier 0 — Prerequisite for doing any of this safely.**
1. **Stand up a working test runner using the fixtures that already exist.** Right now
   `tests/discover` fails outright (empty files, no `__init__.py`) — every fix below needs a
   before/after check, and there is currently no way to run one. This isn't architecture
   compliance, it's the ability to know whether the next 10 items actually worked. Cheapest
   possible version: a few real-PDF-page regression tests (question count, specific known answer
   values, specific known back-reference chains) against the existing `input/BPSC_PYQ_2026.pdf`.

**Tier 1 — Silent data corruption affecting the largest share of the corpus.**
2. **Fix F8: transitive back-reference resolution.** ~22% of the entire corpus currently ships
   with the literal placeholder sentence as its "explanation." This is the single highest-volume
   correctness gap that exists. Needs Stage-0-equivalent heading-block boundaries to know how far
   back to walk, but does *not* need the full INDEX parser — the existing heuristic heading
   detection is very likely sufficient for "how far back within this block" purposes as an interim
   measure, and can be upgraded later once Stage 0 lands without changing this fix's logic.
3. **Fix F5: `"Ans.-"` split-line variant.** Currently silently produces a wrong/missing answer
   *and* leaks the answer line into the explanation field — a double corruption from one bug.
   Volume is smaller than F8 but the failure mode is worse per-instance (wrong answer, not just
   missing explanation).
4. **Fix F10: multi-correct answers (`"a & d"` style).** Only 2 confirmed instances, but each one
   currently silently reports `MISSING` rather than the two correct letters — trivial fix, doing
   it now while touching `parse_answer()` for F5 is efficient.

**Tier 2 — Structurally distinct question types currently forced into the wrong shape.**
5. **Match-List extraction (F11).** ~48 instances (41+7). Per the architecture's own analysis,
   these are almost certainly extracting as garbled interleaved text today, not just
   under-classified — this is a "the record is wrong," not "the record is incomplete," problem.
6. **Assertion-Reason extraction.** ~9–11 instances. Lower volume than Match-List, same class of
   problem — likely parsed today as if the Assertion/Reason lines were a normal stem, losing the
   structured fields.
7. **Sequence-ordering extraction.** 3 instances. Included for completeness at this tier since
   it's the same class of fix, but genuinely low-impact given the volume.

**Tier 3 — Foundational correctness infrastructure (unblocks systematic detection of what's still wrong).**
8. **Stage-0 INDEX harvesting.** This is ranked below Tier 1/2, not because it's unimportant, but
   because it's an enabler rather than a direct data-correctness fix — its main payoff is
   replacing heading-guessing with ground truth, which improves Subject/Topic/Chapter accuracy and
   unlocks F6 local-numbering validation. Doing this before Tier 1 would have meant fixing F8/F5
   twice (once against guessed headings, once against real ones); doing it after means F8's
   heading-block boundaries can be upgraded from heuristic to authoritative in one pass.
9. **F6 local-numbering validation**, once Stage 0 exists — cheap to add immediately after, and
   is a pure detector (flags problems) rather than a data mutator, so it's low-risk to add.
10. **Column-split calibration + single-column fallback.** Ranked here rather than higher because
    the current fixed midpoint happens to sit inside the real gutter range for ordinary two-column
    pages (595pt page, midpoint 297.5pt, real gutter ≈292–302pt) — so the likely actual blast
    radius is narrower than it looks on paper: probably front-matter/chapter-banner/full-width
    pages, not the bulk of ordinary question pages. Worth confirming the actual blast radius (see
    §3) before deciding how much engineering time this deserves.
11. **F1 watermark-fragment filtering**, if the empirical check in §3 confirms it's actually
    leaking into real text under the current PyMuPDF-based extraction (rather than the header/
    footer-string approach already handling the visible symptom well enough in practice).

**Tier 4 — Systematic error detection (confidence scoring + automated validation).**
12. **Confidence scoring (Stage 6, including the F7 Math penalty).** Deliberately placed after the
    Tier 1–3 fixes rather than before them: scoring output that's already known to be wrong (F5/F8/
    Match-List/Assertion-Reason) mostly just re-discovers problems already fixed above. Once those
    land, scoring earns its keep by catching what's *left*.
13. **§8 automated validation pipeline items 1–4, 6, 8–9** (schema/referential/near-dup/back-ref-
    chain/aggregate/confidence-gate checks) — most of these are net-new detectors, cheap to add
    once the data they're checking is no longer known-broken in the ways above.

**Tier 5 — Schema and export alignment.**
14. **Migrate `json_exporter.py` to the §10 schema shape** (envelope, normalized subject/topic/
    chapter tree, `type` discriminator, `correctOptionIndexes`, `assertion`/`reason`/`matchPairs`,
    `provenance` with page/confidence/review-flag tracking). This is where a synthetic `id`
    (replacing the printed `question_number` as a key) gets introduced, and where the three
    currently-inconsistent "is this question valid" definitions (`QuestionValidator`, the inline
    `questions_verified.json` filter, and the standalone root `validator.py`) should collapse into
    one, since the new schema's `needsManualReview`/`reviewFlags` fields make the ad hoc "verified"
    filter's job obsolete rather than something to reconcile by hand.

**Tier 6 — Manual review workflow.**
15. **§9 review-workbook export + merge-back step.** Deliberately last: it depends on confidence
    scores and review flags existing (Tier 4) and on `provenance.sourcePage` existing in the export
    (Tier 5) to be usable at all — building it earlier would mean building it twice.

**Tier 7 — Housekeeping (explicitly not correctness-blocking, sequenced last on purpose).**
16. Remove or archive dead code once you approve it: `structure_parser_v1.py` (confirmed unused),
    the five empty placeholder files (`exam_parser.py`, `image_extractor.py`, `exporter.py`,
    `utils/logger.py`, `utils/regex_utils.py`), the duplicate `models/chapter.py`/
    `chapter_block.py`, the leftover unconditional debug-print blocks in `layout_analyzer.py` and
    `question_parser.py`. None of this changes output correctness; it's here so it doesn't get
    forgotten, not because it's urgent.
17. Replace scattered `print()` calls with structured logging — same rationale, sequenced last.
18. Git hygiene (`.gitignore`, stop tracking `venv/`/generated output going forward, history
    question for the already-committed PDF/JSON) — independent of all of the above, no urgency
    tied to parser correctness, your call on timing.

---

## 3. Verify Before Building (cheap checks that should happen before, not instead of, the plan above)

- **Does the current PyMuPDF-based extraction already exclude rotated watermark text by default?**
  `fitz`'s text-extraction modes behave differently from `pdfplumber`'s character-level rotation
  flag, and it's possible the watermark fragments already aren't reaching the output the same way
  the original `pdfplumber`-based analysis observed. Worth testing on a known-affected page before
  spending time on Tier 3 item 11 — it may already be a non-issue, or it may need exactly the
  fix described.
- **What is the actual blast radius of the fixed-midpoint column split?** A quick pass counting how
  many pages in the source PDF are *not* ordinary two-column body text (front matter, chapter
  banners, Match-List tables) gives a real number to weigh Tier 3 item 10 against, instead of
  reasoning from the page-geometry numbers alone.
- **Does `EXAM_PATTERN` actually cover the full F5 exam-tag variant list** (`64th B.P.S.C. (Pre)
  2018`, `53rd to 55th B.P.S.C. (Pre) 2011`, `B.P.S.C. Teacher (11-12th) 26.08.2023`, etc.)? Static
  reading of the regex wasn't conclusive either way — this is a five-minute check against real
  samples once Tier 0's test scaffolding exists, and changes whether Stage 5's exam-tag work is
  Tier 3 or can be skipped.

None of the three items above require any code changes to check — they're read/inspect/test
operations against the existing PDF and codebase, consistent with "plan only, no code yet."

---

Waiting for your go-ahead on which tier to start implementing, and whether Tier 0's test scaffolding
should be the literal first commit before any fix lands.
