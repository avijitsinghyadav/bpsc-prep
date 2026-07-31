# Implementation Audit — `tools/pdf_parser`

**Type:** Audit only. Nothing in this repository was modified while producing this document —
no files created/deleted/edited, no git operations beyond read-only `status`/`diff`/`log`, per
your explicit instruction.
**Scope:** Compare the real, already-existing `tools/pdf_parser` codebase against
`Extraction_Pipeline_Architecture.md` (frozen), `Extraction_Pipeline_Testing_Strategy.md`, and
`Implementation_Milestones.md`.
**Supersedes:** an earlier audit I produced against the wrong codebase (a separate
`bpsc_extraction_pipeline/` project I'd built from scratch in a prior session, before this
repository was connected). That document no longer applies — everything below is against the
real thing.

---

## Headline

This is not a small-gaps situation. `tools/pdf_parser` is a real, substantially-built,
already-executed parser (its output already exists on disk and has already been wired into real
Flutter code) that was evidently built **before** — or in parallel with, on its own branch —
the frozen architecture existed. It does not follow that architecture's stage design, uses a
different PDF library than the one the architecture specifies, has no working test suite, has
git-hygiene problems (a virtualenv and generated artifacts already committed), and — most
importantly for your stated boundary rule — the Flutter app's `lib/` directory and `pubspec.yaml`
currently have substantial **uncommitted** changes already integrating this parser's output.
None of this looks like an accident or a violation of a plan that existed at the time — the git
history (see §7) shows an iterative, checkpoint-by-checkpoint build that simply predates the
architecture documents. But it does mean a real decision is needed before any more code gets
written, in either codebase.

---

## 1 & 2. Module-by-Module Gap Analysis

72 files are tracked in git under `tools/pdf_parser` (excluding the `venv/` and `__pycache__`
noise addressed in §5). Grouped by responsibility:

### Core pipeline (`core/`)

| File | Responsibility | Frozen stage | Status |
|---|---|---|---|
| `config.py` | Path constants, `DEBUG`/`START_PAGE`/`DEBUG_PAGES` flags | Configuration | **Misplaced** — sits at the package root rather than in a `configuration`-equivalent module; mixes path config with debug/dev toggles |
| `core/pdf_reader.py` | Prints sample page text via PyMuPDF for manual inspection | Pre-Stage-1 debug tool | **Redundant** — not imported by `main.py` at all; a standalone exploration script, not part of the real pipeline |
| `core/layout_analyzer.py` | Splits each page into left/right column blocks and orders them | Stage 1 (calibration + reconstruction) | **Misaligned** — see "Major Drift" below: uses a fixed `page_width / 2` split, not a measured/calibrated gutter, and has no single-column fallback. Also contains a leftover unconditional debug-print block (lines 43–60) matching specific hardcoded section-heading keywords |
| `core/text_cleaner.py` | Strips lines matching `HEADER_PATTERNS` | Stage 1 (Failure Mode F1) | **Misaligned approach** — string-pattern matching per line, not the geometric rotation-based filtering the frozen architecture specifies. Works for header/footer text; does not address the diagonal watermark's scattered-fragment behavior the same way |
| `core/rules.py` | Regex/constant definitions: header patterns, `SUBJECTS` (9, hardcoded), `HISTORY_CHAPTERS` (3, hardcoded), question/option/answer/exam patterns | Stage 0 (subject/chapter tagging) + Stage 2 (line classification) | **Major gap** — no INDEX-harvesting exists anywhere; subjects/chapters are hardcoded string sets rather than derived from the printed INDEX's page-range mapping. `HISTORY_CHAPTERS` only covers 3 chapters for one of nine subjects and is not used by the current `structure_parser.py` (see below) — likely vestigial, left over from an earlier version |
| `core/document_builder.py` | Iterates pages, calls layout + cleaning, joins into one document string | Stage 1 (reconstruction) | **Partially correct structurally** (does build a continuous multi-page stream) but inherits every gap from `layout_analyzer.py`; also prints unconditional progress/debug output |

### Extraction (`extractors/`)

| File | Responsibility | Frozen stage | Status |
|---|---|---|---|
| `extractors/image_extractor.py` | — | Stage 1 (would-be image handling) | **Obsolete** — completely empty file, not imported anywhere. Also worth noting: my original PDF analysis (from the architecture-design phase) found no content-relevant diagrams/figures anywhere in the 680-page source — only decorative header/watermark images — so this module's premise may not even be necessary |

### Structure & question parsing (`parsers/`)

| File | Responsibility | Frozen stage | Status |
|---|---|---|---|
| `parsers/structure_parser.py` | Segments the document stream into per-question blocks with subject/chapter/topic context (imported by `main.py` — this is the active one) | Stage 2/3 | **Partially aligned, significant gaps** — recognizably state-machine-like, handles some real edge cases (e.g. a heading wrapping across two physical lines before a question). But: no Assertion-Reason detection, no Match-List detection, no sequence-order detection, no per-heading local-numbering validation (Failure Mode F6), heading detection is a statistical guess (line length, capitalization ratio, word count) rather than cross-referenced against an authoritative INDEX. Contains a leftover unconditional debug-print block keyed to hardcoded literals (`startswith("2.")`, `"3."`, `"2019."`) — clearly ad hoc debugging residue, not production logic |
| `parsers/structure_parser_v1.py` | An earlier version of the same responsibility | — | **Duplicated / obsolete** — not imported anywhere (confirmed: `main.py` only imports from `structure_parser`, not `structure_parser_v1`). Should be deleted or archived, not left in the active source tree |
| `parsers/exam_parser.py` | — | Stage 5 (exam-tag normalization) | **Obsolete** — completely empty; exam-tag parsing actually happens inline inside `QuestionParser.parse_exam()` instead. The responsibility moved without the placeholder being cleaned up |
| `parsers/question_parser.py` | Extracts question number/stem/options/exam-tag/answer/explanation from a block | Stage 3 (assembly) / Stage 5 (field extraction) | **Partially correct for the common case, several real gaps**: (1) does **not** handle the "`Ans.-` on one line, letter on the next" split-line variant (Failure Mode F5) — this silently leaves `answer_status = MISSING` *and* leaks the answer line into the `explanation` field; (2) has **no back-reference resolution** for "See the explanation of the above question." (Failure Mode F8) — the literal placeholder sentence is stored as the explanation, unresolved, for what my original PDF analysis found was **~22% of the entire corpus**; (3) multi-correct answers like "(a & d)" (Failure Mode F10) are not extracted — silently becomes `MISSING`; (4) no Assertion-Reason or Match-List field extraction at all. Also contains two separate leftover unconditional debug-print blocks keyed to hardcoded literals (`startswith("5.")`, and a `subject == "Indian History" and startswith("5.")` combination) |

### Validation (`validators/` and root-level `validator.py`)

| File | Responsibility | Frozen stage | Status |
|---|---|---|---|
| `validators/question_validator.py` | Per-question checks: non-empty stem, ≥4 options, answer not missing, non-empty explanation | Stage 4 / §8 | **Partially aligned, insufficient** — a non-empty explanation string of literally *"See the explanation of the above question."* passes this check, so it cannot catch the F8 gap above. No local-numbering check (F6). No distinct handling for 5-option/Assertion-Reason/Match-List shapes. The choice to treat `DISPUTED` answers as valid is reasonable and worth keeping |
| `validator.py` (repo root, standalone script) | An entirely separate, disconnected validation pass that re-reads `output/questions.json` from disk and checks duplicates/empty questions/invalid option counts/invalid answers/missing explanations | Stage 4 / §8 | **Duplicated** — overlaps with `question_validator.py`'s responsibility but is a different implementation, not wired into `main.py`, and uses a hardcoded relative path (`"output/questions.json"`, breaks if run from a different working directory) |

### Export (`exporters/`)

| File | Responsibility | Frozen stage | Status |
|---|---|---|---|
| `exporters/exporter.py` | — | Stage 6 / §10 | **Obsolete** — completely empty, apparently meant as a base/interface class; `json_exporter.py` does not inherit from it |
| `exporters/json_exporter.py` | Serializes `Question` objects to `questions.json` (all) and `questions_verified.json` (a filtered subset) | Stage 6 / §10 | **Schema mismatch** — exports the flat `Question` dataclass as-is: no synthetic `id` distinct from the printed local number (Failure Mode F6's exact concern), no `type` discriminator for Assertion-Reason/Match-List/sequence-order, no `provenance`/`sourcePage`/confidence fields, no separately-normalized `Subject`/`Topic`/`Chapter` entities (they're flat repeated strings per question), no content-pack version envelope. Also defines a **third, separate** notion of "verified" (options count in 4–5, non-empty question, answer in a–e) that disagrees with both validators above — a `DISPUTED` question can be `is_valid=True` per `QuestionValidator` but will never appear in `questions_verified.json` |

### Reporting (`report/`)

| File | Responsibility | Frozen stage | Status |
|---|---|---|---|
| `report/parser_report.py` | Prints pass/fail counts and per-question error lists | Testing Strategy §7 (accuracy metrics), loosely | **Reasonable start, far short of the target** — a simple accuracy percentage and error dump, not the measurable metrics framework (question/option/answer/explanation accuracy, false positive/negative rates, confidence calibration) the frozen testing strategy defines |
| `report/parser_statistics.py` | Prints subject/chapter/topic/option-count/image/disputed counts | Testing Strategy §7 | Same assessment as above — a good instinct, not the specified framework |

### Utilities (`utils/`)

| File | Responsibility | Status |
|---|---|---|
| `utils/file_utils.py` | Trivial `save_text()` helper | **Correct**, underused (some code writes files inline instead) |
| `utils/logger.py` | — | **Obsolete** — completely empty. There is **no structured logging anywhere in this codebase** — every module uses raw `print()`, including the leftover debug blocks noted above |
| `utils/regex_utils.py` | — | **Obsolete** — completely empty; all regexes actually live in `core/rules.py` |

### Tests (`tests/`)

| File | Status |
|---|---|
| `tests/test_parser.py`, `test_layout.py`, `test_splitter.py` | **Missing, in effect** — all three files are **0 bytes**. There is also no `__init__.py` in `tests/`, so `python -m unittest discover` fails immediately with `ImportError: Start directory is not importable` (verified directly, see §7) — the test infrastructure itself does not function, separate from the fact that no tests exist to run |

### Entry point, dependencies, data

| Item | Status |
|---|---|
| `main.py` | Reasonable orchestration shape, but: writes debug `document.txt` to the current working directory rather than consistently to `OUTPUT_DIR`; no CLI argument parsing at all (no page-range option — always processes the full 680-page document) |
| `requirements.txt` | Lists **both** `pdfplumber==0.11.7` (declared, never imported anywhere) **and** `pymupdf==1.26.3` (the library actually used, via `fitz`) — a dead dependency alongside the real one, and a real divergence from the frozen architecture's chosen library (see "Major Drift" below) |
| `input/BPSC_PYQ_2026.pdf` | The 30MB source PDF, **already committed to git** |
| `output/*.json`, `output/document.txt`, `output/invalid_question.txt`, root-level `document.txt`/`output.txt` | Generated artifacts, **already committed to git** (see §5) |
| `venv/` | A Python virtual environment, **partially already committed to git** — its `bin/` scripts and `pyvenv.cfg` (20 files) are tracked; its `lib/`/site-packages tree is not, which limits the damage but doesn't make this correct |

**No files were found to be simply "correct with nothing to say"** in the sense of fully matching
the frozen architecture — even the better-aligned modules (`document_builder.py`,
`question_parser.py`, `question_validator.py`) have real, specific gaps documented above. The
closest to "correct as designed" is `utils/file_utils.py`, a four-line helper.

---

## 3. Architectural Drift

### Is it intentional?

The evidence points to this being **organic, pre-architecture development, not a deliberate
departure from an agreed plan**. The git log shows a coherent build-up (`feat: implement document
builder pipeline` → `Checkpoint before StructureParser V2 refactor` → `Checkpoint before parser
M1`) on a dedicated `parser-v2` branch, with a superseded `_v1` file left behind rather than
deleted — this reads like iterative, in-progress work, most likely predating (or developed in
parallel with, disconnected from) the `Extraction_Pipeline_Architecture.md` /
`Implementation_Milestones.md` design sessions. I don't have evidence this was a knowing violation
of an already-approved plan; the more likely story is that the plan and this code simply haven't
been reconciled yet.

### The major drift points

1. **PDF library**: PyMuPDF (`fitz`) is used throughout, not `pdfplumber`. The frozen architecture
   chose `pdfplumber` specifically and documented why (character-level rotation metadata for
   watermark filtering, word-level bounding boxes for column reconstruction) — no equivalent
   reasoning is recorded for the PyMuPDF choice, and it isn't a drop-in equivalent for the
   rotation-based filtering approach the architecture relies on for Failure Mode F1.
2. **No calibration stage**: column splitting uses a hardcoded `page_width / 2`, not a measured,
   per-page gutter with a single-column fallback. This is the frozen architecture's Stage 1
   requirement, stated explicitly because a fixed split was shown (during the original PDF
   analysis) to be unsafe for pages that don't cleanly bisect.
3. **No Stage 0 (INDEX harvesting)**: subject/chapter tagging is hardcoded constants plus
   statistical heading-guessing, not derived from the printed INDEX's authoritative page-range
   mapping. A direct consequence: there is no way to validate local question-numbering sequences
   per heading block (Failure Mode F6), because nothing tracks where a heading's page range
   starts and ends.
4. **No handling for Assertion-Reason, Match-List, or sequence-order question types** — the
   frozen schema treats these as first-class types; this implementation has one flat shape for
   every question.
5. **No multi-correct-answer support** (Failure Mode F10).
6. **No split-line answer handling** (`Ans.-` / letter on next line — Failure Mode F5) — a real,
   silent bug, not just a missing feature: it corrupts both the answer *and* the explanation for
   affected questions.
7. **No back-reference resolution** ("See the explanation of the above question" — Failure Mode
   F8) — likely the single highest-impact gap, given this affects roughly a fifth of the entire
   corpus per the original analysis.
8. **No confidence scoring, no schema-shaped export** — output is a flat per-question dump, not
   the frozen §10 content-pack JSON (no synthetic IDs, no type discriminator, no provenance, no
   version envelope, no normalized Subject/Topic/Chapter entities).
9. **No structured logging** — `utils/logger.py` is empty; every module uses `print()`, including
   several leftover, unconditional debug-print blocks keyed to hardcoded literals that were
   clearly left over from interactive debugging sessions.
10. **No functioning test suite** — three empty test files, no `__init__.py`, test discovery
    fails outright.
11. **Git hygiene**: a virtualenv (partially) and multiple generated artifacts, including the
    30MB source PDF, are already committed (see §5).
12. **Three inconsistent definitions of "valid"** spread across `QuestionValidator`,
    `JsonExporter`'s inline filter, and the standalone `validator.py` script.
13. Several fully-empty placeholder files left in the tree with no implementation and no
    callers: `exam_parser.py`, `image_extractor.py`, `exporter.py`, `utils/logger.py`,
    `utils/regex_utils.py`.

### Should this be kept or changed?

This is genuinely your call, not mine to presume, and I've laid out the real trade-off at the end
of this document rather than pick a side. Two honest observations to weigh, though: first, a real
amount of working logic exists here that has already run against the real 680-page PDF and
produced real output — that's not nothing, even with the gaps above. Second, several of the gaps
(no back-reference resolution, no split-line answer handling, no Assertion-Reason/Match-List
handling) are not stylistic — they are the specific failure modes the frozen architecture was
written to prevent, discovered by directly analyzing this exact source document. Continuing to
build on top of this code without addressing them means the ~10,000-question output will contain
the exact classes of silent error the architecture work was meant to rule out.

---

## 4. Project Structure Review

**No automatic changes made or proposed as final** — per your instruction, this is a menu of
options for your decision, not a recommendation to execute:

**If `tools/pdf_parser` continues as the canonical codebase**, its internals could eventually be
reorganized to mirror the frozen architecture's stage-named packages
(`calibration/extraction/reconstruction/classification/validation/export/models/utils/
configuration/reports/logging` — the same structure already built out in the
`bpsc_extraction_pipeline/` scaffold from the prior session). Concretely, that would mean:
`core/layout_analyzer.py` splitting into a real `calibration/` (gutter measurement) and
`reconstruction/` (line/column assembly); `core/rules.py`'s subject/chapter constants being
replaced by a real `Stage 0` INDEX-parsing module; `parsers/` gaining the missing sub-parsers;
`validators/` and the root `validator.py` consolidating into one, single-source-of-truth
validation pipeline; `exporters/` producing the actual frozen §10 schema; a real `logging/`
package replacing the scattered `print()` calls; and a real, populated `tests/` mirroring each of
those.

**If `bpsc_extraction_pipeline/` (the from-scratch scaffold) continues instead**, the working
logic in `tools/pdf_parser` — which has real, battle-tested handling for things like two-line
wrapped headings — is still worth mining for ideas even if the code itself isn't reused directly.

**Either way**, I'd recommend against a silent third option: continuing to add to
`tools/pdf_parser` piecemeal *without* reconciling it against the frozen architecture, which is
exactly the "mixture of existing parser code and newly generated parser modules" situation you
opened this audit to resolve.

---

## 5. Generated Files / `.gitignore` Recommendation

**Root `.gitignore`** (the repo-wide one, standard Flutter boilerplate) has **zero Python-specific
entries** — no `__pycache__/`, no `venv/`, no `.pytest_cache/`, nothing scoped to `tools/`.

**What's already committed to git that should not be** (confirmed via `git ls-files`, not
assumed):

| Path | Size (approx.) | Currently in git? |
|---|---|---|
| `tools/pdf_parser/venv/bin/*`, `venv/pyvenv.cfg` | small (scripts only; `venv/lib` site-packages is *not* tracked) | **Yes — already committed** |
| `tools/pdf_parser/input/BPSC_PYQ_2026.pdf` | ~30MB | **Yes — already committed** |
| `tools/pdf_parser/output/questions.json`, `exams.json`, `chapters.json`, `document.txt`, `invalid_question.txt` | several MB combined | **Yes — already committed** |
| `tools/pdf_parser/document.txt`, `tools/pdf_parser/output.txt` (repo-root-level dumps) | `document.txt` ~2.3MB | **Yes — already committed** |
| `tools/pdf_parser/output.log` | ~2.4MB | Present on disk, **not tracked** (already effectively ignored by happenstance, not by rule) |
| `tools/pdf_parser/__pycache__/`, `core/__pycache__/`, etc. | small | Not tracked |

Because several of these are **already in git history**, adding a `.gitignore` rule alone won't
remove them from past commits — that needs a deliberate decision (stop tracking going forward via
`git rm --cached`, and separately, decide whether to rewrite history to shrink the repo, which is
a bigger, riskier operation I would not do without you explicitly asking for it).

**Recommended `.gitignore` additions** (proposal only, not applied — could go in a new
`tools/pdf_parser/.gitignore` scoped locally, or as path-prefixed rules in the root one):

```gitignore
# tools/pdf_parser — Python parser artifacts (proposed, not applied)
tools/pdf_parser/venv/
tools/pdf_parser/__pycache__/
tools/pdf_parser/**/__pycache__/
tools/pdf_parser/*.pyc
tools/pdf_parser/.pytest_cache/
tools/pdf_parser/.mypy_cache/
tools/pdf_parser/.ruff_cache/

# Generated output — not source
tools/pdf_parser/output/
tools/pdf_parser/logs/
tools/pdf_parser/document.txt
tools/pdf_parser/output.txt
tools/pdf_parser/output.log
```

**Open question, genuinely yours**: should `input/BPSC_PYQ_2026.pdf` stay version-controlled?
There's a real argument for keeping the exact source PDF alongside the parser that reads it
(reproducibility — anyone checking out the repo can re-run the pipeline without hunting down the
right PDF edition), and a real argument against (30MB binary in every clone/fetch, better handled
via Git LFS or a documented external-download step). I'm flagging this as a decision, not
defaulting to "remove it."

---

## 6. Project Boundary Verification

**This is the most important finding in this audit relative to your explicit rule.**

Your rule: the parser must not modify `lib/`, `android/`, `ios/`, `macos/`, `linux/`, `windows/`,
`assets/`, or `pubspec.yaml` unless you explicitly request Flutter integration.

**Current reality** (from `git status`, run just now, not assumed):

- `lib/core/database/app_database.dart` — **modified**
- `lib/core/database/dao/subject_dao.dart` — **deleted**
- `lib/core/database/database_seeder.dart` — **deleted**
- `lib/core/database/migrations.dart` — **deleted**
- `lib/core/database/models/subject_model.dart` — **modified**
- `lib/features/home/presentation/pages/home_page.dart` — **modified**
- `lib/features/quiz/data/datasources/question_local_datasource.dart` — **modified**
- `lib/features/quiz/data/dummy/dummy_questions.dart` — **modified**
- `lib/features/quiz/data/models/question_model.dart` — **modified**
- `lib/features/quiz/domain/models/question.dart` — **modified**
- `lib/features/subject/data/repositories/subject_repository_impl.dart` — **modified** (+111/-0-ish, the largest single change)
- `lib/features/subject/presentation/providers/subject_provider.dart` — **modified**
- `lib/main.dart` — **modified**
- `pubspec.yaml`, `pubspec.lock` — **modified**
- `linux/flutter/generated_plugin_registrant.cc`, `generated_plugins.cmake` — **modified**
- `macos/Flutter/GeneratedPluginRegistrant.swift` — **modified**
- `windows/flutter/generated_plugin_registrant.cc`, `generated_plugins.cmake` — **modified**
- **New, untracked**: `assets/data/questions_verified.json` (this is literally the parser's own
  output filename), `lib/core/database/app_database.g.dart` (generated Drift code),
  `lib/core/database/database_importer.dart`, `lib/core/database/database_provider.dart`,
  `lib/core/database/mappers/subject_mapper.dart`, `lib/core/database/models/import_question.dart`,
  `lib/core/database/tables/{bookmarks,chapters,dataset_metadata,practice_session_questions,
  practice_sessions,question_progress,questions,subjects}.dart`,
  `lib/core/providers/database_provider.dart`

**20 files changed, 544 insertions(+), 452 deletions(-)** per `git diff --stat` (§7), entirely
inside the directories your rule protects, plus a full new set of untracked Drift table
definitions clearly built to receive the parser's question/subject/chapter output.

**Important nuance**: none of this is committed. It's all sitting as uncommitted working-tree
changes right now, which means it's fully reversible (`git restore`/`git clean`) if you don't want
it, or committable if you do. I have no visibility into who made these changes or when relative to
this conversation — a Python script cannot edit Dart files on its own, so this was either done by
you directly, or in a separate session I have no record of. I'm not assigning cause; I'm reporting
what `git status` actually shows right now, which is that the boundary your rule describes is
**currently crossed** in the working tree, whatever the reason.

---

## 7. Verification Run

**`git status`** (full output):

```
On branch parser-v2
Changes not staged for commit:
	modified:   lib/core/database/app_database.dart
	deleted:    lib/core/database/dao/subject_dao.dart
	deleted:    lib/core/database/database_seeder.dart
	deleted:    lib/core/database/migrations.dart
	modified:   lib/core/database/models/subject_model.dart
	modified:   lib/features/home/presentation/pages/home_page.dart
	modified:   lib/features/quiz/data/datasources/question_local_datasource.dart
	modified:   lib/features/quiz/data/dummy/dummy_questions.dart
	modified:   lib/features/quiz/data/models/question_model.dart
	modified:   lib/features/quiz/domain/models/question.dart
	modified:   lib/features/subject/data/repositories/subject_repository_impl.dart
	modified:   lib/features/subject/presentation/providers/subject_provider.dart
	modified:   lib/main.dart
	modified:   linux/flutter/generated_plugin_registrant.cc
	modified:   linux/flutter/generated_plugins.cmake
	modified:   macos/Flutter/GeneratedPluginRegistrant.swift
	modified:   pubspec.lock
	modified:   pubspec.yaml
	modified:   windows/flutter/generated_plugin_registrant.cc
	modified:   windows/flutter/generated_plugins.cmake

Untracked files:
	assets/
	ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/
	ios/Runner.xcworkspace/xcshareddata/swiftpm/
	lib/core/database/app_database.g.dart
	lib/core/database/database_importer.dart
	lib/core/database/database_provider.dart
	lib/core/database/mappers/
	lib/core/database/models/import_question.dart
	lib/core/database/tables/
	lib/core/providers/
	macos/Runner.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/
	macos/Runner.xcworkspace/xcshareddata/swiftpm/
```

Note: a stale, zero-byte `.git/index.lock` was encountered while running these commands
(`warning: unable to unlink '.git/index.lock': Operation not permitted`). This looks like an
artifact of running git through this session's mounted filesystem rather than evidence of a
genuinely interrupted git process — git still returned correct, complete `status`/`diff`/`log`
output despite the warning — but worth clearing on your actual machine before your next git
operation there, just in case.

**`git diff --stat`:**

```
 lib/core/database/app_database.dart                |  86 ++++----
 lib/core/database/dao/subject_dao.dart             |  66 ------
 lib/core/database/database_seeder.dart             |  54 -----
 lib/core/database/migrations.dart                  | 107 ---------
 lib/core/database/models/subject_model.dart        |  37 +---
 lib/features/home/presentation/pages/home_page.dart|  18 +-
 .../datasources/question_local_datasource.dart     |  81 ++++---
 lib/features/quiz/data/dummy/dummy_questions.dart  |  54 ++---
 lib/features/quiz/data/models/question_model.dart  |  45 ++--
 lib/features/quiz/domain/models/question.dart      |  48 +++-
 .../data/repositories/subject_repository_impl.dart | 111 +++++++++-
 .../presentation/providers/subject_provider.dart   |   5 +-
 lib/main.dart                                      |   7 +-
 linux/flutter/generated_plugin_registrant.cc       |   4 +
 linux/flutter/generated_plugins.cmake              |   1 +
 macos/Flutter/GeneratedPluginRegistrant.swift      |   4 +-
 pubspec.lock                                       | 244 +++++++++++++++++----
 pubspec.yaml                                       |  20 +-
 windows/flutter/generated_plugin_registrant.cc     |   3 +
 windows/flutter/generated_plugins.cmake            |   1 +
 20 files changed, 544 insertions(+), 452 deletions(-)
```

**Git log context** (recent history, oldest relevant entries last):

```
a589d6b Checkpoint before parser M1
7a8ced1 Checkpoint before StructureParser V2 refactor
26c579c feat: implement document builder pipeline
8d1492e feat: load subjects from SQLite using Riverpod
f4b4e9c feat: setup production-ready SQLite schema
...
744cb9c chore: initialize Flutter project
```

Branches: `main`, `feature/home-dashboard`, `feature/sqlite-integration`, and the current
`parser-v2` (plus their `origin/*` remotes). `tools/pdf_parser` is tracked as of the
"`feat: implement document builder pipeline`" commit onward — this is real, committed history,
not just working-tree scratch.

**Parser test suite:**

```
$ python -m unittest discover -s tests -t . -v
ImportError: Start directory is not importable: '.../tools/pdf_parser/tests'
```

All three test files are confirmed 0 bytes. There is no `__init__.py` in `tests/`, so discovery
fails before anything can even be collected. **Effective result: 0 tests exist, 0 tests can be
run, using either `pytest` or the standard library's `unittest`.**

---

## 8. Direct Answers

**A. Is the current implementation aligned with the frozen architecture?**
No, not currently — and I want to be precise about what that does and doesn't mean. It does not
mean the existing work is bad or wasted: it runs, it has produced real output, and some of its
heuristics (e.g. the two-line wrapped-heading handling) reflect real attention to the source
document. But measured against `Extraction_Pipeline_Architecture.md` specifically, the gaps are
substantive and concentrated in exactly the areas that document exists to get right: no
calibration stage, no Stage 0 INDEX harvesting, no handling for three of the five question types
in the frozen schema, no multi-correct or split-line-answer handling, no back-reference
resolution for roughly a fifth of the corpus, no schema-conformant export, and no working tests.

**B. Can we safely continue to M1?**
Not as things stand, and not in either direction without a decision first. Continuing to build
`bpsc_extraction_pipeline/`'s M1 while `tools/pdf_parser` also exists — already checkpointed
"before parser M1" on its own branch, already producing output, already wired into real Flutter
Drift tables — would create two live, half-finished parser implementations simultaneously, which
is the exact problem this audit was meant to resolve, not a step past it.

**C. If not, what exactly should be corrected first?**
In order:
1. **Decide which codebase is canonical** — continue evolving `tools/pdf_parser` toward the
   frozen architecture, restart clean in `bpsc_extraction_pipeline/`, or an explicit reconciliation
   (port `tools/pdf_parser`'s working logic into the frozen structure stage by stage). This is
   the one decision everything else depends on.
2. **Resolve the `lib/`/`pubspec.yaml` boundary situation** — decide whether the currently
   uncommitted Flutter-side integration work should be kept (and committed) or reverted, before
   any further parser work adds more surface area on top of it.
3. **Git hygiene** — stop tracking `venv/`, the input PDF (pending your call), and generated
   output; decide whether to rewrite history to remove what's already committed, or accept it as
   sunk cost going forward.
4. **Dead-code cleanup** — remove `structure_parser_v1.py`, the empty placeholder modules, the
   duplicate root-level `validator.py`, and the leftover debug-print blocks — all independent of
   which codebase you choose in (1).
5. Only then resume milestone-based implementation against one, single, agreed,
   architecture-compliant codebase.

None of this has been acted on. Waiting for your direction on each.
