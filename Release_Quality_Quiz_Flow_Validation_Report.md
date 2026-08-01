# Release Quality Milestone — Quiz Flow Validation Report

Scope: quiz-taking flow only (Practice Mode, Quiz Mode, option rendering,
feedback, explanations). Parser (`tools/pdf_parser/`) and
`assets/data/questions_verified.json` were **not modified** — see §5 for the
one place this required proving, rather than assuming, that the JSON itself
is the source of a defect.

---

## 1. Eligibility rule and numbers

Rule applied (verbatim from spec): question text must exist, at least 2
valid options must exist, a valid correct answer must exist. Explanation is
optional — its absence never excludes a question.

This is enforced once, in `DatabaseImporter`, before `Subjects`/`Chapters`
rows are even created — an ineligible question is never inserted into the
`Questions` table at all, so no repository/UI-level filtering is needed
downstream, and no chapter can end up listing zero playable questions (that
was checked explicitly — see §1.3).

### 1.1 Totals

| | Count |
|---|---|
| Total questions in `questions_verified.json` | 4,474 |
| Playable (pass all eligibility checks) | 4,154 (92.9%) |
| Excluded | 320 (7.1%) |

### 1.2 Excluded, by reason

| Reason | Count | Meaning |
|---|---|---|
| `invalid_answer_letter` | 264 | `answer` field is empty or not one of A-E |
| `corrupt_options_fragmented` | 27 | Options array has blanks interleaved with content — one real option was split across two array slots upstream (JSON-level defect, see §2 Issue B) |
| `corrupt_options_gt5` | 22 | More than 5 non-empty option entries — "Match List I/II" and Assertion-Reason questions whose options field is corrupted upstream (same root cause as above) |
| `lt2_options` | 3 | Fewer than 2 real options after removing blanks |
| `answer_index_oob` | 3 | Answer letter's position doesn't exist in the options array |
| `answer_points_to_blank` | 1 | Answer letter resolves to a blank option |

### 1.3 Subjects/chapters — none disappear

All 9 subjects and all 12 chapters retain at least 1 playable question after
exclusion (checked directly, not assumed) — so Chapter List / Topic List can
never lead to a dead-end empty quiz screen as a result of this filtering.

### 1.4 Option-count distribution (playable questions only)

| Options | Count |
|---|---|
| 2 | 0 |
| 3 | 7 |
| 4 | 2,183 |
| 5 | 1,964 |

Note: the UI supports 2-option questions (built generically, not hardcoded
to 3-5), but none exist in the current dataset once corrupted rows are
excluded — every genuine 2-non-empty-entry case turned out to be a
corrupted/fragmented record, not a real 2-choice question.

### 1.5 Informational, not an exclusion rule

153 playable-eligible questions carry `answer_status: "MISSING"` sourced
differently (excluded above as `invalid_answer_letter`/etc.), and separately
119 have `answer_status: "DISPUTED"` in the source JSON. The spec's
eligibility rule doesn't mention `answer_status`, so `DISPUTED` questions are
**included** (they have a valid answer) — flagging this in case you want a
separate exclusion rule for disputed answers later.

---

## 2. Root cause of each reported issue

| Issue | Root cause | Layer | Fix |
|---|---|---|---|
| A. Blank options despite explanation existing | Questions with only 2-3 real options were padded to a fixed 4 with empty strings at import time, and the UI rendered all 4 unconditionally | Importer (padding) + Drift schema (fixed non-nullable optionA-D, no way to represent "doesn't exist") + UI (rendered blanks) | Schema: optionC/D nullable, added optionE. Importer: no more padding — nulls stay null. Domain model: `options` getter only returns non-null entries. UI: loops over that dynamic list. |
| B. Question text contains text belonging to options | **JSON-level defect**, confirmed directly against the dataset (not the Flutter app) — proof in §2.1 below | Parser/JSON | Not modified (parser frozen). The specific corrupted records are excluded from play via the fragmented/`>5`-option checks in §1.2 (27+22 = 49 records). Text-only contamination not tied to a detectable option-shape anomaly (e.g. `q_0002017`, `q_0002044`) is NOT caught by this mechanical filter — see §2.1 for what's still exposed and why I didn't guess a text-level fix. |
| C. Correct answer not highlighted after selecting a wrong answer | `OptionButton`'s coloring logic only ran its correct/wrong branch when `mode == StudyMode.practice`; Quiz Mode fell into an `else` that only ever painted the selected option blue, never revealing the correct answer | UI rendering (`option_button.dart`) | Removed the mode-gated branching entirely. Feedback (green=correct/always shown, red=wrong selection) now applies identically regardless of mode — mode only controls whether the answer can still be changed afterward. |
| D. Explanation formatting loses line breaks | Traced the full pipeline character-by-character (JSON → `ImportQuestion` → `DatabaseImporter` → SQLite/Drift `TEXT` column → `QuestionLocalDataSource` → domain model → `ExplanationCard`) — **no code anywhere strips or rewrites `\n`**. Confirmed directly: every explanation in the dataset uses single `\n` per original PDF line, and **zero** contain a real paragraph break (`\n\n`). The bug is that a bare `Text(explanation)` renders every single PDF line-wrap as a hard break, producing short, uneven, choppy lines tied to the PDF's original page width instead of flowing naturally to the device's screen width | UI rendering (`explanation_card.dart`) | Collapses single `\n` into spaces (so text wraps naturally to the container), while still treating a genuine `\n{2,}` as a real paragraph break for any future data that has one. |

### 2.1 Issue B in detail — proof this is a JSON/parser defect, not Flutter's

Direct evidence from `questions_verified.json` (not modified to produce
this):

- `q_0000131`, `q_0000405`, `q_0001982` (Assertion-Reason questions): the
  options array is `['', 'and (R) both are true, and (R) is the correct', '', 'and (R) both are true, but (R) is not the correct', '', 'is true, but (R) is false.', '', 'is false, but (R) is true.']`
  — one real option ("Both (A) and (R) are true, and (R) is the correct
  explanation of (A)") got split into an empty slot + a continuation
  fragment, almost certainly because the option text's own embedded
  "(A)"/"(R)" marker confused an option-boundary heuristic upstream. These
  are excluded from play (§1.2, `corrupt_options_fragmented`).
- `q_0000415`, `q_0000505` ("Match List I/II" questions): the options array
  literally contains the List-I/List-II pairs themselves
  (`'Kunwar Singh (i) Faizabad'`, etc.) followed by the actual lettered code
  choices (`'iv i ii iii'`, etc.) — meaning the stored `answer` letter
  doesn't even index into the real choices. Excluded (`corrupt_options_gt5`).
- `q_0002017`, `q_0002044`: the **question text itself** contains a fragment
  that reads like leftover analysis/trailing content followed by the start
  of an unrelated next question (e.g. "...is not included in these budget
  priorities. 29. Which of the fo[llowing]"). This looks like a
  question-boundary detection issue in the parser, independent of the
  options-shape defects above. These records are **not** excluded by the
  current filter (their options are structurally clean), so they will still
  surface in the app with a confusing stem. I did not attempt a text-level
  heuristic to clean these, since the eligibility spec doesn't include a
  "question text must be well-formed" rule, and inventing one risks
  silently rewriting or guessing at real exam content.

**I did not modify the parser.** A proper fix requires changes to
`tools/pdf_parser/` and regenerating the frozen dataset (plus re-running its
71-test suite) — out of scope for a quiz-flow milestone and a decision I
didn't think was mine to make unilaterally given how explicitly the parser
is frozen. Flagging as a candidate for its own, separately-approved
milestone if you want these ~49+ records (and the residual few like
`q_0002017`) fixed at the source instead of excluded.

---

## 3. Practice vs. Quiz mode — before/after

The previous behavior was backwards from the spec:

- **Before**: Practice Mode locked the answer once picked (couldn't
  change); Quiz Mode never locked and had an explicit "Clear Selection"
  button; Quiz Mode never showed the correct answer or explanation at all.
- **After**: Practice Mode never locks — tapping a different option always
  changes the answer and immediately updates feedback. Quiz Mode locks on
  the first tap, immediately reveals the correct answer (green) and the
  wrong selection if applicable (red), and shows the explanation — matching
  the spec's literal Quiz Mode requirement ("after selecting: lock the
  answer, show correct answer, show explanation"). The now-contradictory
  "Clear Selection" button was removed.

---

## 4. Files changed

**Schema / data pipeline:**
- `lib/core/database/tables/questions.dart` — `optionC`/`optionD` now
  nullable, added nullable `optionE`.
- `lib/core/database/app_database.dart` — `schemaVersion` 3→4, migration
  note.
- `lib/core/database/database_importer.dart` — added the eligibility gate
  (`_checkEligibility`/`_isFragmented`), rewrote question insertion to stop
  padding and to fill `optionA`-`optionE` from the real, compacted option
  list; prints an exclusion-reason summary at import time.
- `lib/features/quiz/domain/models/question.dart` — `optionC`/`D` nullable,
  added `optionE`; `options` getter now dynamic-length (2-5); added
  `hasExplanation`; `correctAnswerIndex` supports `E`.
- `lib/features/quiz/data/models/question_model.dart` — matches the above.
- `lib/features/quiz/data/datasources/question_local_datasource.dart` —
  `_mapQuestion`/`insertQuestions` updated for the new nullable columns.

**UI:**
- `lib/features/quiz/presentation/widgets/option_button.dart` — dynamic
  A-E label from `index`; unified correct/wrong/neutral coloring regardless
  of mode; dropped the now-unused `mode` parameter.
- `lib/features/quiz/presentation/widgets/explanation_card.dart` —
  paragraph-aware formatting (collapses PDF line-wrap `\n`, preserves real
  `\n\n` breaks); "Explanation not available." fallback when empty.
- `lib/features/quiz/presentation/widgets/question_header.dart` — question
  text font size 34→20 (was excessively large); explicit `softWrap`.
- `lib/features/quiz/presentation/pages/quiz_page.dart` — fixed the
  inverted lock logic (Quiz Mode now locks, Practice Mode doesn't);
  explanation now shows in both modes; removed "Clear Selection"; passes
  `index` to `OptionButton` instead of `mode`.
- `lib/features/quiz/presentation/pages/review_answers_page.dart` — now
  reuses `ExplanationCard` (same paragraph formatting + fallback) instead of
  a bare `Text(question.explanation)`.

---

## 5. Regression checklist

| Check | Status |
|---|---|
| Parser unchanged | ✅ `tools/pdf_parser/` not touched |
| JSON unchanged | ✅ `questions_verified.json` not touched |
| Importer correct | ✅ Traced end-to-end; eligibility logic ported identically to a standalone Python check against the real dataset for cross-verification (§1 numbers come from that, matching the Dart logic line-for-line) |
| No duplicate questions | ✅ Checked: 0 duplicate `id`s. 7 cases of identical question *text* exist, but each is a genuinely different question (different options/answer, different exam year) — not a defect |
| No crashes | ⚠️ Not verified by running the app — I don't have a Flutter/Dart SDK in this sandbox. Needs your run. |
| No blank quiz screens | ✅ By construction (§1.3) — no subject/chapter can reach zero playable questions from this exclusion |
| No missing option labels | ✅ Labels are generated from `index` (A, B, C...) for however many options exist, never hardcoded |
| No broken navigation | ✅ Not touched in this pass — only option rendering/feedback/explanation logic changed |

---

## 6. What I still need from you (superseded by §7 below for the schema-bump number — see §7.5)

1. Run `flutter analyze` and share output — I can't run the Dart/Flutter
   toolchain in this environment, so this hasn't been verified yet.
2. Run the app and reinstall/clear data once (schema bump forces a
   reimport) — then check a 3-option, a 4-option, and a 5-option question
   in both Practice and Quiz mode, and share screenshots. I can't produce
   screenshots myself without the app running.
3. Decide whether the corrupted-option records excluded in §1/§7 should get
   their own, separately-approved parser fix + dataset regeneration, or
   stay excluded indefinitely.

---

## 7. Follow-up: corrupted-stem detection (this round)

The previous pass correctly flagged that `q_0002017` and `q_0002044`
(explanation text from the *previous* question bleeding into the current
question's stem) were still eligible and would still appear. This section
covers the new, additional eligibility rule that catches those.

### 7.1 Why a naive approach was rejected first

The obvious first idea — reject any question whose stem contains an
embedded "next question number" pattern (a digit + period appearing
mid-string) — was tested directly against the full dataset before writing
any Dart code. It matched **247 questions**, the overwhelming majority of
which are completely legitimate "Consider the following statements: 1. ...
2. ... Which of the above statements is/are correct?" and "Match List I with
List II: A. ... 1. ... B. ... 2. ..." questions — an extremely common,
valid format in this exam domain. Tightening the regex to require a
sentence-terminating `.`/`?` immediately before the embedded number still
matched **125** questions, still mostly legitimate. Both were discarded as
unsafe — they fail the "do not reject legitimate questions" requirement.

### 7.2 The rule that was adopted

Instead of pattern-matching on structure (numbers, punctuation), the rule
targets specific **phrases that only make sense as a post-hoc justification
of an answer** — text like "Therefore, option (d) is not correct," "It is
clear that option (c) ...," "statement 3 is incorrect," "the correct answer
is ...". A real question *prompt* never asserts which option or statement
is correct — it asks the reader to determine that — so this phrasing inside
the `question` field is an unambiguous, mechanical signature that a chunk of
the previous question's explanation was concatenated onto this question's
stem during extraction.

This was verified against all 4,474 questions before being adopted: **9
matches, all 9 manually inspected, all 9 genuinely corrupted, 0 false
positives** — including zero hits among the ~125 legitimate multi-statement
questions from §7.1's rejected approach.

### 7.3 Newly rejected: 9 questions

| Before (playable count) | After | Newly rejected |
|---|---|---|
| 4,154 | 4,145 | 9 |

All 9 subjects and all 12 chapters still retain at least one playable
question (re-checked after this additional exclusion) — no new dead-end
screens introduced.

Updated option-count distribution (playable): 3 options — 7, 4 options —
2,178, 5 options — 1,960.

### 7.4 Before/after examples

- `q_0002017` — before: *"Productivity and resilience in agriculture 2.
  Employment and skilling ... 9. Next generation reforms It is clear that
  option (c) Sustainable development is not included in these budget
  priorities. 29. Which of the following is not included in the priorities
  of india's Budget 2022-23?"* → now excluded (matched `it is clear that
  option`).
- `q_0002044` — before: *"Therefore, in option (d), the period of the
  Fourth Plan is not correct. 11. Which five year plan period in the Indian
  economy?"* → now excluded (matched `therefore, ... option`).
- `q_0001084`, `q_0000963`, `q_0002477` and 4 others — each contains a
  declarative "statement N is correct/incorrect" or "option (x) is/was ..."
  judgment inside the stem → now excluded.

### 7.5 Files changed this round

- `lib/core/database/database_importer.dart` — added `_hasContaminatedStem`,
  `_contaminatedStemPattern`, `_hyphenLineBreak`, and the new
  `contaminatedStem` exclusion reason, checked right after the
  question-text-exists check.
- `lib/core/database/app_database.dart` — `schemaVersion` 4→5 (no column
  changes — this bump exists purely to force a reimport under the new
  eligibility rule, same mechanism as v2→v3). **No `build_runner` run
  needed this time** since no table structure changed.

### 7.6 Regression

Parser and JSON untouched (same as §5). No new UI/navigation code touched.
`flutter analyze` and a fresh run (data will reimport automatically on next
launch due to the version bump) still need to happen on your end — see §6.
