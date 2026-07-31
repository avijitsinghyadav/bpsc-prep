# Production Question Model & Dataset Generation Report

Scope: dataset generation and validation only. No parser code was touched —
`StructureParser`, `QuestionParser`, `HEADER_PATTERNS`, `back_reference_resolver`,
answer parsing, and heading detection are all exactly as left after F2.

## 1. Final Question model

Reverse-engineered from the real, already-built Flutter import path (not designed
from scratch), because the model must match what the app actually reads:

- `lib/core/database/database_importer.dart` → `ImportQuestion.fromJson`
- `lib/core/database/tables/questions.dart`, `subjects.dart`, `chapters.dart`

The importer reads exactly these fields per record: `subject`, `chapter`, `question`,
`options` (list, first 4 kept, 5th+ silently dropped), `answer` (uppercased on import),
`explanation`, `exam` (list). It does **not** read `id`, `topic`, `question_number`, or
`answer_status` — those are assigned/derived at import time or not stored at all.

The export JSON uses a **superset** schema — every field the importer needs, plus
extra fields kept for QA/traceability that the importer currently ignores:

```json
{
  "id": "q_0000001",
  "subject": "string, one of the 9 SUBJECTS constants",
  "chapter": "string",
  "topic": "string",
  "question_number": 1,
  "question": "string",
  "options": ["string", "..."],
  "answer": "a|b|c|d|e (lowercase letter)",
  "answer_status": "VALID | DISPUTED | MISSING",
  "explanation": "string, may be empty",
  "exam": ["string", "..."],
  "image_path": null
}
```

Rationale: `id`/`topic`/`question_number`/`answer_status` cost nothing (importer
ignores unknown keys) and preserve full traceability back to source order and QA
status for anyone auditing the dataset later, without requiring any importer change.

## 2. Dataset generation

Produced by running the real, frozen pipeline (`StructureParser` → `QuestionParser`
→ `back_reference_resolver`) over the full 680-page PDF, via the same pdfplumber
Stage-1 substitute used throughout this project (documented limitation: the real
`fitz`-based `layout_analyzer.py` cannot execute in this sandbox). Output: **4,474**
question records.

Draft artifacts (not yet in the repo):
- `questions_verified.json` — full dataset, superset schema above.
- `production_dataset_qa.sqlite` — reference/QA database only. **Not** the Flutter
  runtime DB — the app's live SQLite file is created and populated by
  `AppDatabase`/`DatabaseImporter` from the JSON asset at first launch; this file
  exists purely so the dataset can be queried/audited with SQL during validation.

## 3. Validation results

| Check | Result |
|---|---|
| Total questions | 4,474 |
| Duplicate IDs | 0 |
| Exact duplicate records (identical subject+question+options+answer+exam) | 2 (1 group of 2) |
| Cross-exam legitimate repeats (same Q, different exam year) | 0 |
| Missing answers (`answer_status = MISSING`) | 153 |
| Disputed answers (`answer_status = DISPUTED`) | 119 |
| Invalid option records (empty option text / degenerate split) | 43 |
| Orphan explanations (no explanation, not flagged missing/back-ref) | 11 |
| Explanations still back-reference-shaped (unresolved) | 0 |
| Records with no subject (see §4a) | 172 |
| Records skipped | 0 |

**Exact duplicates (2 records, 1 group)** — `q_0000064`/`q_0000269`,
"Nathpanthis, Siddhas and Yogis...", identical question/options/answer/exam
(`69th B.P.S.C. (Pre) 2023`) and identical subject — the source book genuinely
prints it twice. Left in as-is; de-duplication would be a new heuristic
decision, out of scope for this task. (A second pair, the "Barabar caves"
question, appears twice with the *same* exam tag but two *different*, both
individually correct, subjects — `q_0000155` under "Indian History",
`q_0004348` under "Bihar : State Based Questions" — a legitimate cross-subject
re-listing now that subject detection works, not a duplicate in the
navigational sense, so this exact-match check (which keys on subject too)
correctly no longer flags it.)

**Zero cross-exam repeat groups** is a real but conservative result: duplicate
detection here is exact-match on lowercased question+options+answer. A PYQ
compilation spanning decades typically does have the same question re-asked in
different years, but if option wording/order differs even slightly between
printings, exact-match won't catch it. This is a stated limitation, not a claim
that no semantic repeats exist — a fuzzy-match pass would find more but wasn't
implemented here (new heuristic, out of scope).

**43 invalid option records** are a real, previously-undocumented extraction
defect distinct from F1/F2/F5/F8: Assertion–Reason and "Consider the following"
questions whose 4-way answer-choice text (e.g. "(A) and (R) both are true, and (R)
is the correct explanation of (A)") gets fragmented across multiple short, broken
option strings instead of 4 clean ones. Example (`q_0000140`): options list is
`['Urvara-fertile', 'Maru-desert', 'Shadvala-grassy', 'Devamatrika-watered by
rain', '', 'and', 'both', '', 'and', 'both', ...]`. This is a genuine
gap in the frozen parser's option-line detection for this question sub-type —
flagged here as found during validation, **not fixed**, since option parsing
falls under frozen scope.

**11 orphan explanations** — records with `answer_status = VALID` but an empty
`explanation` (e.g. `q_0000232` "Who started the Public Distribution System in
the Sultanate...", `q_0000362` "Who declared 'Sati Pratha' illegal?"). Traced to
questions immediately followed by a new question/heading with no explanation
prose in between in the source — a genuine content gap in the source book itself
for these specific items, not a resolver failure (none are back-reference-shaped).

## 4. Subject/chapter categorization defect — found, root-caused, and fixed

Validation originally surfaced a critical defect: all 4,474 records shared one
`subject` ("Bihar : State Based Questions") and one `chapter` ("l Energy
Resources\x01", containing a literal control character), while `topic` varied
correctly (392 distinct values). Root cause, confirmed by running the real
`StructureParser().is_subject()` against every one of the 65,547 extracted
lines: it matched successfully only 7 times, all within the document's
front-matter INDEX (table of contents), never again in the 675-page body — so
`context.subject`/`context.chapter` locked onto whatever INDEX fragment the
heading detection happened to land on first, and never changed again.

You approved lifting the freeze specifically for `StructureParser`'s
subject/chapter detection to fix this (all other frozen modules — question
parsing, answer parsing, back-reference resolution, option parsing — remain
untouched; question count is still exactly 4,474, back-references still
477 found / 472 resolved / 5 unresolved, identical to before this fix).

**The fix — Stage-0 INDEX harvesting (`parsers/index_harvester.py`, new file):**
the INDEX itself extracts far more reliably in bulk than any single body
banner, so it's now harvested once into an ordered list of (subject, chapter,
topic) entries, and excluded from ever being walked as body content (closing
the original "INDEX mistaken for body" bug directly). As real body headings
are encountered, they're matched against this harvested list — tolerant of the
specific corruption patterns confirmed against the real PDF (truncation, e.g.
"PHY" for "Physics"; partial survival, e.g. "POlITy ERnAnCE" for "Indian
Polity and Governance") — to correctly advance `subject`/`chapter`/`topic`.
Two of the nine subjects ("Environment & Ecology", "General Science") don't
even exact-match `is_subject()` *within the INDEX* because the printed line
has a page range or control character glued onto the same physical line; a
normalized-equality fallback recovers both. A second, related bug was fixed
alongside this: the old code let any heading-shaped fallback line (a loose
shape check — title-case, ≤8 words, no trailing period) become the permanent
`chapter` value for everything until the next heading, occasionally locking
onto ordinary explanation prose that coincidentally looked heading-shaped;
unmatched headings now only ever update `topic`, never invent a `chapter`.

Initial result of this fix: 8 of the 9 subjects came back correctly, distinctly
populated. **"Environment & Ecology" could not be recovered by text-matching at
all** — you confirmed directly against the source PDF's own TOC page that it
prints as a bare one-line placeholder ("Environment & Ecology 282-291") with no
chapter/topic breakdown underneath it, unlike every other subject — so there's
no reference text to match its ~10 pages of body content against.

### 4a. Environment & Ecology — page-range activation (second round)

You asked whether the architecture could use the TOC's own page numbers as an
authoritative activation signal instead, since a subject with zero children is
a real, TOC-verifiable condition, not a guess. It can, with one necessary
addition: page identity did not previously survive anywhere past `Document-
Builder` — pages were joined into one string with no markers, and even bare
page-number lines were being actively stripped as noise before that join. So
`DocumentBuilder` now emits one plain sentinel line per page (after cleaning,
so `HEADER_PATTERNS` can never touch it), and `StructureParser` tracks the
current page as it walks lines, purely to activate a zero-children subject by
page number and clear it again past its declared end page.

Per your explicit design: a subject activated this way is a **terminal node**
— `chapter` and `topic` are forced to `""` for its entire page range, even
when a real heading-shaped line appears inside that range (confirmed case:
"ENVIRONMENT" is genuine heading text on page 282, immediately before the
first real question — it does not get to populate `topic`).

Verification surfaced one more thing worth knowing before this shipped: relying
on "the next subject's own text will eventually match" to end the boundary
turned out to be unsafe — traced directly, "Economic Development" (the topic
immediately following Environment & Ecology in the TOC, pages 292–319) has no
clean, matchable divider anywhere in its own 27-page span in this extraction
(its real divider text exists but was swallowed into the still-open previous
question's block before ever being tested against the INDEX — a separate,
pre-existing gap, same class of issue as the already-documented unresolved
back-references). Left alone, this would have let "Environment & Ecology"
silently absorb 27 pages of banking/finance content that isn't environment
content at all. Fixed by using the TOC's own declared `end_page` (291) as a
hard cutoff: once the parser passes it with no real match having taken over,
subject/chapter/topic are cleared to empty rather than either over-running
into the wrong subject or falling back to whatever was active before.

**Final result:**

| Metric | Before either fix | After subject/chapter fix | After page-range fix |
|---|---|---|---|
| Distinct subjects | 1 | 8 of 9 | **9 of 9** |
| Distinct chapters | 1 | 11 | 13 |
| Distinct topics | 392 | 390 | 384 |
| Empty chapter records | 0 (always wrong instead) | 2,427 | 2,662 |
| Empty subject records | 0 (always wrong instead) | 0 | **172** |
| Total questions / back-refs / zero-option blocks / missing answers | — | unchanged | unchanged |

All 9 subjects are now correctly, distinctly populated: Indian History 836,
General Geography 674, General Mental Ability 613, Bihar : State Based
Questions 602, General Science 510, Current Events 506, Indian Polity and
Governance 356, Economic and Social Development 142, **Environment & Ecology
63** (verified: composite of environment, habitat, carnivore diet, NEERI
institute location, Gharial breeding centre, Earth Day — all genuinely
environment/ecology content, chapter="" / topic="" for every one of them, and
General Geography's count dropped by exactly 235 = 63 + 172, confirming clean
reallocation with no duplication and no loss).

**The 172 empty-subject records were, at this point, a disclosed but
unresolved gap** — closed in full in §4b below; kept here for the historical
record of how the investigation proceeded.

### 4b. Closing the 172-record gap — swallowed-heading recovery (final round, parser-v1.0)

Before closing this gap, page-range activation was first **generalized** to
chapter/topic-level INDEX entries too (not just whole subjects), reusing the
same page-marker mechanism as §4a. Direct tracing against the real corpus
showed this was the wrong mechanism for anything below subject level: because
`DocumentBuilder` emits each page's marker *before* that page's own text, a
chapter/topic page marker always fires before any of that page's real
content — including trailing questions that still legitimately belong to the
*previous* chapter/topic. This reclassified roughly 1,390 records across every
subject a few questions too early, and broke 5 previously-correct
back-reference chains (the resolver requires two adjacent questions to share
the exact same subject/chapter/topic to chain an explanation). **This
approach was reverted.** Page-range activation is now restricted to
zero-children "subject"-kind entries only (Environment & Ecology's exact,
original, already-validated use case) — chapter/topic entries never use page
numbers.

The actual, root-caused fix targets the real gap directly: `process_line()`'s
heading-detection branch only ever ran when `self.current_block is None`, so
a real (if OCR-mangled) divider like "EConomiC DEvEloPmEnt" arriving while the
previous question was still open got silently absorbed as body noise —
`try_advance_index()` was never even given the chance to test it. Fixed with
no page numbers involved: every heading-shaped line appended while a block is
still open is now also recorded (`StructureParser.pending_heading_candidates`);
when that block finally closes, each recorded line is re-tested against the
harvested INDEX. A confirmed match means it genuinely was a divider — it's
pulled back out of the block (so it no longer pollutes the explanation
either) and used to advance `subject`/`chapter`/`topic` for what follows. No
match leaves the line exactly where it already was: a pure opportunity, never
a behavior change, for the overwhelming majority of heading-shaped lines that
are just ordinary title-cased prose.

Two false-positive shapes were found and closed during direct verification of
this mechanism, both a consequence of testing a much broader, positionally-
unconstrained set of candidate lines than before (previously only a line
sitting immediately before a real question was ever tested):
- **Loose word-overlap false match** — an ordinary explanation sentence
  ("...Economic Affairs approved Bharatmala Pariyojana Phase-I...", title-
  cased only because of its proper nouns) matched "Economic Development"
  purely on the shared word "economic", incorrectly jumping subject 40+ pages
  early.
- **Prefix-rule false match** — a bare "India?" (an extremely common
  sentence-ending fragment) is a valid length-≥3 prefix of "Indian
  Geography", incorrectly firing a subject change and, combined with a
  terminal-subject-vs-stale-block ordering interaction, briefly caused
  Environment & Ecology's entire 63-record subject to disappear during
  development.
- Fixed by requiring **exact normalized-text equality** for this specific,
  broader-reaching call path only (`try_advance_index(..., allow_loose_match=
  False, allow_prefix_match=False)`) — the two existing, narrower call sites
  (both heading lookaheads in `process_lines()`, which only ever test a line
  immediately preceding a real question) are completely unaffected and keep
  their original, looser matching.

**Final, fully independent-verified result:**

| Metric | After page-range fix (§4a) | Final (parser-v1.0) |
|---|---|---|
| Distinct subjects | 9 of 9 | 9 of 9 |
| Empty subject records | 172 | **0** |
| Total questions | 4,474 | 4,474 (unchanged) |
| Duplicate IDs | 0 | 0 |
| Exact duplicate records | 2 (1 group, pre-existing, unrelated) | 2 (same group, unchanged) |
| Orphan explanations | 11 | 11 (unchanged — the 3 explanations that *did* change lost a swallowed garbled-heading fragment, e.g. "EConomiC DEvEloPmEnt", "Decimal and Fraction", becoming cleaner, not emptier) |
| Explanations still back-reference-shaped (unresolved) | 0 | 0 |
| Environment & Ecology | 63, terminal (chapter="" / topic="") | 63, unchanged, same 63 record IDs |
| Economic And Social Development | 142 (missing the 172-gap questions) | **314** (gap closed; includes "Economic Development" and its other real topics) |
| Same-subject chapter/topic corrections (net) | — | 13 records, all genuine improvements (e.g. a chemistry question correctly moved from "Acid, Base and Salt" to "Organic Chemistry") |

All 172 previously-empty-subject records are confirmed reclassified to
"Economic And Social Development" and only that subject — zero leaked
elsewhere, zero duplicated. Full before/after diffing of every one of the
4,474 records confirmed: no question/options/answer/exam/question_number
field changed anywhere in the dataset; only `subject`/`chapter`/`topic`
(172 + 13 records) and 3 explanations (cleaned, not corrupted) changed at all.

Regression coverage: `tests/test_index_harvester.py` now carries 71 tests
total (up from 66), including a dedicated class proving a heading-shaped line
that does **not** match any harvested INDEX entry is left completely
untouched — both in the block's own content and in parser context for every
subsequent question.

## 5. Flutter integration readiness — parser frozen as v1.0

Schema matches `ImportQuestion.fromJson` exactly; the importer will accept this
file without code changes. All 9 subjects are correctly, distinctly populated
with **zero empty subjects**; `chapter` is correct-or-honestly-empty; `topic`
remains the most reliable, fully-granular field for in-app navigation
regardless. The dataset ships as `assets/data/questions_verified.json`
(4,474 records), mirrored to `questions_verified_DRAFT.json` and
`production_dataset_qa.sqlite` for QA.

**Subject / chapter / question count (final):**

| Subject | Chapter | Questions |
|---|---|---|
| Indian History | Modern History of India | 628 |
| Indian History | *(none)* | 208 |
| General Geography | Indian Geography | 674 |
| General Mental Ability | *(none)* | 613 |
| Bihar : State Based Questions | *(none)* | 602 |
| General Science | Physics | 230 |
| General Science | Chemistry | 227 |
| General Science | Biology | 53 |
| Current Events | *(none)* | 506 |
| Indian Polity And Governance | *(none)* | 356 |
| Economic And Social Development | *(none)* | 314 |
| Environment & Ecology | *(none, terminal node)* | 63 |
| **Total** | | **4,474** |

Per the explicit go-ahead: with total question count unchanged, zero
duplicates beyond the one pre-existing, disclosed source-level repeat, zero
empty subjects, Economic Development correctly classified, Environment &
Ecology unchanged, no back-reference regression, no increase in explanation
corruption, and all 71 tests passing — **this is parser-v1.0.** Parser
development is frozen; work moves entirely to the Flutter app.
