# Flutter App — Architecture Audit, Gap Analysis & Milestone Roadmap

Scope of this document: read-only audit of `lib/` against the stated target
architecture (Flutter + Riverpod + Drift + GoRouter + Material 3). No code was
changed to produce this. Parser (`tools/pdf_parser/`) and the frozen dataset
(`assets/data/questions_verified.json`) were not touched or re-examined beyond
confirming what fields the importer currently reads from them.

Every finding below is sourced directly from the current codebase (file path
cited), not inferred or assumed.

---

## 1. Architecture Audit

### 1.1 Folder structure & dependency flow

```
lib/
  app/            → app shell, GoRouter config, theme
  core/
    database/     → Drift tables, AppDatabase, importer, one repo's models
    providers/     → a second, separate location for provider files
  features/
    home/          → orphaned parallel implementation (see 2.3)
    subject/       → the actually-used subject data layer
    quiz/          → chapters, questions, quiz-taking, results
    splash/        → splash screen
```

This is a recognizable feature-first layout (`domain` / `data` / `presentation`
per feature), which is the right shape. In practice, three problems undercut
it:

- **Two competing "core" locations for the same concern.** `core/database/database_provider.dart`
  and `core/providers/database_provider.dart` both define a top-level
  `appDatabaseProvider`. Only the second is actually imported anywhere
  (`features/subject/presentation/providers/subject_provider.dart`); the first
  is unreferenced. If anything ever imports both unprefixed in the same file,
  this is a compile error waiting to happen.
- **Three parallel "subject"/"chapter" implementations that don't talk to each
  other.** `features/home` (own `Subject` model, own repository, dummy data —
  entirely unused; `HomePage` actually pulls from `features/subject`'s
  provider instead), `features/subject` (the real, Drift-backed one), and
  `features/quiz` (its own `Chapter` model — byte-for-byte identical to
  `features/subject`'s — backed by dummy data). Dependency flow between
  `quiz` and `subject` only happens through `core/database/models/subject_model.dart`,
  which both features import; there's no shared domain layer.
- **Presentation-layer files reaching directly into `data/` implementations**
  instead of going through a provider: e.g. `chapter_list_page.dart` does
  `final repository = ChapterRepositoryImpl();` inline, and `quiz_page.dart`
  does `QuestionRepositoryImpl().getQuestionsByChapter(...)` inline. This
  bypasses Riverpod's DI entirely for the two screens that matter most
  (chapter list, quiz-taking).

### 1.2 Database layer (Drift)

Eight tables are declared (`Subjects`, `Chapters`, `Questions`,
`QuestionProgress`, `Bookmarks`, `PracticeSessions`, `PracticeSessionQuestions`,
`DatasetMetadata`) — the schema shape (content tables + separate user-data
tables) matches the two-tier design described in the original architecture
docs. Specific issues found:

- **`topic` is dropped on import.** The frozen dataset's own report calls
  `topic` "the most reliable, fully-granular field for in-app navigation" (391
  distinct values; ~2,662 records have an empty `chapter` but a real `topic`).
  `Questions` (`lib/core/database/tables/questions.dart`) has no `topic`
  column, and `ImportQuestion.fromJson` (`lib/core/database/models/import_question.dart`)
  never reads `json['topic']` at all. Right now, ~60% of the dataset's finest
  navigational granularity is silently discarded at import time, and every
  record with an empty `chapter` becomes a chapter row literally named `""`.
- **No foreign-key constraints.** `Chapters.subjectId`, `Questions.subjectId`/`chapterId`,
  `QuestionProgress.questionId`, `Bookmarks.questionId`, `PracticeSessionQuestions.sessionId`/`questionId`
  are all plain `IntColumn`s with no `.references(...)` — some tables even
  import the table they conceptually reference (`bookmarks.dart`,
  `question_progress.dart` both `import 'questions.dart'`) without using it
  for anything. Referential integrity is enforced nowhere.
- **`DatasetMetadata` table is completely dead.** It exists specifically to
  track import version/status, but is never read from or written to anywhere
  (`grep` confirms zero usage beyond its own declaration and registration in
  `AppDatabase`). The importer instead re-derives "already imported?" by
  counting rows in `Subjects` — functionally similar, but it means the table
  was built and then abandoned.
- **Import is fire-and-forget, never awaited.** `AppDatabase`'s constructor
  calls `_initialize()` (which calls `DatabaseImporter(this).importDatabase()`)
  without awaiting it and without exposing any way for callers to know when
  it's done. Combined with `SplashPage`'s fixed `Future.delayed(seconds: 2)`
  before navigating to `/home`, there is no guaranteed ordering between "import
  finished" and "home page queries subjects" — it currently likely works by
  coincidence (small dataset, fast device), not by design.
- **Import is row-by-row inside one transaction**, not batched
  (`db.into(db.questions).insert(...)` in a `for` loop for all 4,474 rows, same
  pattern for subjects/chapters). Functionally correct, but slower than
  necessary and the kind of thing that becomes a visible startup stall as the
  dataset or device pool grows.
- **`database_constants.dart`** (`lib/core/database/database_constants.dart`)
  defines a full parallel schema-as-strings (`user_progress` table,
  `correct_answer_index`, `exam_year`/`exam_name` as separate fields,
  `databaseVersion = 4`) that matches neither the actual Drift tables nor
  `AppDatabase.schemaVersion => 1`. This is a leftover from an earlier,
  pre-Drift design iteration and is unused by anything.
- **Two `Question`-shaped models with two different answer representations**:
  the Drift row exposes `correctAnswer` as a letter (`"A"`–`"D"`, matching the
  dataset), while `features/quiz/domain/models/question.dart`'s `Question`
  also stores it as a letter and derives `correctAnswerIndex` — consistent
  with each other, but note the **5th option is silently dropped everywhere**
  (Drift table only has `optionA`–`optionD`; ~2,036 records, 45% of the
  dataset, have 5 options per the frozen validation report). This was an
  accepted trade-off in the original schema design, not a new bug, but it's a
  real, sizeable data-fidelity gap worth having on record as this app becomes
  the actual product.

### 1.3 Repositories & models

- `features/subject` has the only fully-implemented, DB-backed
  repository (`SubjectRepositoryImpl`) with a working provider chain
  (`subjectRepositoryProvider` → `subjectsProvider`, `FutureProvider`-based,
  correctly used by `HomePage` via `.when(loading/error/data)`).
- `features/quiz`'s `ChapterRepositoryImpl` and `QuestionRepositoryImpl` both
  return hardcoded dummy lists (`dummy/dummy_chapters.dart`,
  `dummy/dummy_questions.dart`), completely disconnected from the real
  database — meaning **every screen past subject selection (chapter list,
  study mode, quiz-taking, results) currently shows fabricated content, not
  the real 4,474-question dataset**, regardless of which real subject was
  tapped.
- A real, correct, DB-backed `QuestionLocalDataSource`
  (`lib/features/quiz/data/datasources/question_local_datasource.dart`) exists
  and correctly queries `Questions` by `chapterId` — but it is never
  instantiated or referenced by anything else in the app. It's a complete,
  working, orphaned piece.
- `features/subject/data/repositories/chapter_repository_impl.dart` exists as
  a file but is empty (0 bytes) — the "real" chapter repository was started
  and never implemented, while the dummy one in `features/quiz` is what's
  actually wired up.
- Repository interfaces are inconsistent in shape: `SubjectRepository`
  exposes full CRUD (`insert`/`update`/`delete`) for what is really static,
  import-once reference content; `ChapterRepository`/`QuestionRepository`
  (`features/quiz/domain/repositories/*`) are single read-only methods. Not
  wrong on its own, but there's no shared convention across features.
- `freezed`/`freezed_annotation`/`json_annotation`/`json_serializable` are all
  declared dependencies (`pubspec.yaml`) but have zero usage anywhere in the
  codebase (no `@freezed`, no `.freezed.dart` files, no `@JsonSerializable`).
  Every model in the app is hand-rolled (manual `copyWith`/`==`/`hashCode` on
  `SubjectModel`, nothing at all on most others). Similarly, `drift_flutter`
  is declared but unused — `app_database.dart` wires its own `NativeDatabase`
  connection manually instead.

### 1.4 Riverpod providers

Actual Riverpod usage is confined to two providers: `appDatabaseProvider`
(duplicated, see 1.1) and `subjectRepositoryProvider`/`subjectsProvider`. That
is the entire extent of state management via Riverpod in the app today.
Everything past the home page — chapter list, study mode selection, quiz
settings, quiz-taking, timer, results — is `StatefulWidget` + manual
`setState`, with data fetched via directly-instantiated repository classes
rather than providers. `quiz_controller.dart` exists as a file
(`features/quiz/presentation/controllers/quiz_controller.dart`) — 0 bytes,
never written — strongly suggesting a Riverpod-based quiz controller was
planned but never built, and the `StatefulWidget` version is what shipped
instead.

### 1.5 Navigation

`GoRouter` (`app/router/app_router.dart`) defines exactly 6 routes: `/`,
`/home`, `/subject`, `/chapters`, `/study-mode`, `/quiz`. All complex data
(`SubjectModel`, `Chapter`, even a raw `Map<String, dynamic>` for `/quiz`) is
passed via `state.extra`, which only works for in-process navigation (no deep
linking, no URL restoration, no type safety at the route boundary).

Past `/quiz`, navigation silently switches to raw `Navigator.push` /
`MaterialPageRoute` — `study_mode_page.dart`, `quiz_page.dart`,
`quiz_settings_page.dart`, `quiz_result_page.dart`, and
`practice_completed_page.dart` all do this. Concretely: **`QuizSettingsPage`,
`QuizResultPage`, `ReviewAnswersPage`, and `PracticeCompletedPage` are not
part of the GoRouter route tree at all** — they exist entirely inside the
`Navigator` push-stack GoRouter itself creates for `/quiz`. Two navigation
systems are mixed in one app, which is the opposite of the "GoRouter" target
architecture.

### 1.6 Theme / Material 3

This is the most complete layer in the app. `AppTheme` (`app/theme/app_theme.dart`)
correctly sets `useMaterial3: true`, defines both `lightTheme`/`darkTheme` via
`ColorScheme.fromSeed`, and covers app bar, card, buttons, chips, dividers,
snackbars, and input decoration consistently. Minor inconsistency: `app_theme.dart`
itself uses the modern `.withValues(alpha: ...)`, while
`study_mode_page.dart`'s local `_ModeCard` still uses the deprecated
`.withOpacity(...)` — a sign of a mid-modernization codebase rather than a
functional problem.

---

## 2. Gap Analysis

### 2.1 Completed / working components

- Drift schema for content + user-data tables (shape is right; see 2.2/2.4 for
  what's missing inside it).
- `Subjects` read path end-to-end: `AppDatabase` → `SubjectRepositoryImpl` →
  `subjectsProvider` → `HomePage` — the **only** fully-wired, real,
  Riverpod-driven, DB-backed vertical slice in the app.
- `AppTheme` (light + dark, Material 3).
- `GoRouter` skeleton for the first 5 screens of the main flow.
- `QuestionLocalDataSource` — correct, but disconnected (see 2.3).

### 2.2 Incomplete components

- **Database import**: not awaited/observable, not batched, doesn't use the
  `DatasetMetadata` table built for it, splash screen's delay is a guess, not
  a signal.
- **`topic` is not persisted anywhere** in the Drift schema or importer.
- **No foreign keys** anywhere in the schema.
- **Quiz-taking, results, review, practice-completed**: built as UI, but
  entirely on dummy data, entirely off GoRouter, entirely off Riverpod.
- **`SubjectDetailsPage`**: 4 of its 5 practice-mode entry points
  ("Previous Year Questions", "Mixed Practice", "Bookmarked Questions", "Weak
  Questions") have empty `onTap: () {}` — visible, tappable, do-nothing UI.
- **`QuestionProgress`, `Bookmarks`, `PracticeSessions`, `PracticeSessionQuestions`**
  tables: schema exists, nothing in the app ever reads or writes them. No
  progress tracking, no bookmarking, no session history currently function,
  despite the schema being designed for exactly that.
- **Testing**: `test/` is empty. Zero unit, widget, or repository tests exist
  anywhere in the Flutter app.

### 2.3 Redundant code (duplicated logic/definitions)

- `appDatabaseProvider` defined twice (`core/database/database_provider.dart`
  vs `core/providers/database_provider.dart`) — only the latter is used.
- `Chapter` domain model defined twice, byte-for-byte identical
  (`features/subject/domain/models/chapter.dart` vs
  `features/quiz/domain/models/chapter.dart`).
- `features/home`'s entire domain/data layer (`Subject` model,
  `HomeRepository`/`HomeRepositoryImpl`, `dummy_subjects.dart`) duplicates what
  `features/subject` + `core/database/models/subject_model.dart` already do
  for real — and is completely unused (`HomePage` uses `features/subject`'s
  provider instead).
- `dummyChapters` is defined in two different files with two different
  shapes: `features/subject/data/dummy_chapters.dart` (untyped `const
  dummyChapters = [...]`) and `features/quiz/data/dummy/dummy_chapters.dart`
  (typed `const List<Chapter> dummyChapters`) — the former appears to be
  another abandoned parallel attempt.

### 2.4 Temporary / placeholder code

- `quiz_settings_page.dart:42` — `// TODO: Fetch this from repository later. final int totalQuestions = 53;` (hardcoded, not connected to the actual chapter's question count).
- `quiz_result_page.dart:149` — `// TODO: Retry Quiz`.
- `database_importer.dart:160` — `// Step 2 will go here.` (trailing comment, importer explicitly incomplete by its own author's admission).
- `print()`/`debugPrint()` calls left in production code paths:
  `database_importer.dart` (4 instances), `home_page.dart` (3), and
  `subject_repository_impl.dart` (4, including a large block of dead
  commented-out code directly below the active, unsorted version of the same
  query — the ordered-by-`displayOrder` version is commented out, so subjects
  currently return in insertion order, not display order).
- 5-second splash delay + 2-second time's-up dialog delay in `quiz_page.dart`
  are the kind of magic numbers that suggest UX-in-progress rather than final
  tuning.

### 2.5 Dead code (unreachable / unused)

Confirmed empty files (0 bytes each): `core/database/mappers/subject_mapper.dart`,
`features/quiz/data/dummy/dummy_subjects.dart`,
`features/quiz/data/repositories/quiz_repository_impl.dart`,
`features/quiz/domain/models/answer.dart`, `features/quiz/domain/models/quiz.dart`,
`features/quiz/domain/repositories/quiz_repository.dart`,
`features/quiz/presentation/controllers/quiz_controller.dart`,
`features/quiz/presentation/pages/result_page.dart`,
`features/quiz/presentation/pages/review_page.dart`,
`features/quiz/presentation/widgets/question_text.dart`,
`features/subject/data/repositories/chapter_repository_impl.dart`.

Confirmed unused (defined, never referenced elsewhere): `core/database/database_provider.dart`
(shadowed duplicate), `core/database/database_constants.dart` (entire file),
`core/database/tables/dataset_metadata.dart` (table registered, never
queried), `QuestionLocalDataSource` (orphaned, see 2.3), `QuizResult` model,
`QuizConfig` model, `features/home`'s entire domain/data layer.

### 2.6 Missing layers

- **No use-case / interactor layer** — repositories are called directly from
  widgets or providers; fine at current size, worth deciding deliberately
  before the quiz/progress logic grows.
- **No error/failure type** — repository methods return bare `Future<T>`
  with no typed failure channel; `HomePage`'s `.when(error: ...)` just prints
  `error.toString()`.
- **No DI-time distinction between "content" and "user data"** — the original
  architecture docs describe these as separate concerns; in code today
  they're just tables in the same `AppDatabase`, which is fine structurally,
  but nothing (repositories, providers) reflects that separation.
- **No persistence/session layer for spaced repetition or progress**, despite
  tables existing for it (§2.2).
- **No tests of any kind.**

---

## 3. Milestone Roadmap

Ordered foundation-first. Each milestone is scoped to compile and run on its
own; each targets roughly one coding session; no milestone mixes unrelated
feature work.

**Reordered per approval (2024 update): schema stabilizes first, then the
importer that depends on it, then cleanup — with `QuestionLocalDataSource`
explicitly preserved rather than removed, since it's slated to become the
database access layer repositories call into later (M6).**

**M1 — Drift schema stabilization.**
Add `topic` support (new column on `Questions`), add `.references(...)`
foreign-key constraints for every FK-shaped column across all eight tables,
bump `schemaVersion` and add the corresponding migration, regenerate
`app_database.g.dart`. Repositories and UI are untouched — this milestone is
schema-only, and the app must compile and run exactly as it does today (still
against dummy data everywhere except `Subjects`) once it's done.

**M2 — Database importer + real chapter/topic/question flow. (done, redefined
mid-roadmap — see note below)**
What actually shipped under this name, per explicit re-scoping at
implementation time: `ImportQuestion`/`DatabaseImporter` now read and insert
`topic` (schema bump v2→v3 forces a one-time reimport so already-imported
devices actually get topic values, since the importer only ever imports
once). `QuestionLocalDataSource` gained `getChaptersBySubject`,
`getTopicsByChapter`, `getQuestionsByTopic` and is now the sole DB-access
class behind new real `ChapterRepositoryImpl`/`QuestionRepositoryImpl`/
`TopicRepositoryImpl` (this absorbs what M4 below had planned — done here
instead, on explicit instruction). New Riverpod providers
(`quiz_providers.dart`) replace inline repository instantiation in
`ChapterListPage`/`QuizSettingsPage`/`QuizPage`. New `TopicListPage` inserted
into navigation: Chapter List → Topic List (only when a chapter has
topics) → Study Mode (unchanged) → Quiz Settings/Quiz. `dummy_questions.dart`/
`dummy_chapters.dart` (quiz feature) are no longer referenced by anything
(file deletion itself was declined when requested; they're orphaned on disk,
candidates for M3).
**Deferred, not done in this M2:** batch-insert (still row-by-row per
transaction), `DatasetMetadata` as the "already imported" source of truth,
and Riverpod-based startup gating (`SplashPage`'s fixed delay is unchanged).
These were in the original M2 scope below this note but were explicitly
excluded from the redefined scope — worth a follow-up milestone if still
wanted.

**M3 — Cleanup.**
Delete confirmed-dead files (§2.5) — now also including the two orphaned quiz
dummy-data files above, delete `features/home`'s unused domain/data layer,
collapse the duplicate `appDatabaseProvider` into one location, collapse the
duplicate `Chapter` model into one shared location (`features/subject`'s copy
is unused — confirmed again during M2's audit), remove
`database_constants.dart`, remove the now-fully-unimplemented
`features/subject/data/repositories/chapter_repository_impl.dart` (0 bytes,
still orphaned). Goal: identical runtime behavior otherwise, smaller and
unambiguous codebase to build the remaining milestones on.

**M4 — Real, DB-backed chapter and question repositories.**
Superseded — this work was pulled forward and completed inside the redefined
M2 above (explicit instruction: "Implement repositories using
QuestionLocalDataSource where appropriate" was part of M2's scope, not
deferred to this milestone as originally planned). Nothing left to do here;
skip straight to M5.

**M5 — Riverpod-based quiz controller.**
Introduce a real controller (where the empty `quiz_controller.dart` stub
already anticipated one) managing quiz-taking state — current question index,
selected answers, timer — as a Riverpod `Notifier`/`AsyncNotifier`, sourced
from M4's real question repository. `QuizPage` converts from
`StatefulWidget`/`setState` to `ConsumerWidget` watching this controller.
Behavior should be equivalent to today's (same practice/quiz mode logic,
same timer), just correctly state-managed and backed by real data.

**M6 — Full GoRouter migration.**
Bring `QuizSettingsPage`, `QuizResultPage`, `ReviewAnswersPage`, and
`PracticeCompletedPage` into the `GoRouter` route tree as real routes,
replacing every remaining `Navigator.push`/`MaterialPageRoute` call. Decide
and apply one consistent way of passing typed data through routes (e.g.
route-level extra objects or ids resolved via provider) instead of
`state.extra` casts scattered per-route. Delete the now-fully-dead
`result_page.dart`/`review_page.dart` stubs if not already removed in M3.

**M7 — Progress & bookmark persistence.**
Wire `QuestionProgress` (attempted/correct/attempt counts) and `Bookmarks`
into the quiz-taking and results flow, so answering a question and finishing a
quiz actually persists. Add `PracticeSessions`/`PracticeSessionQuestions`
writes when a quiz/practice session completes. This is the milestone that
makes the existing (currently fully dead) user-data tables real.

**M8 — Wire the four stubbed practice modes.**
Implement "Previous Year Questions," "Mixed Practice," "Bookmarked
Questions," and "Weak Questions" on `SubjectDetailsPage` against the
repositories/progress data from M4/M7. If any one of these turns out to need
substantial new query logic (e.g. "weak questions" needs an accuracy
threshold query), split it into its own follow-up milestone rather than
letting this one grow past a session.

**M9 — Test coverage pass.**
Add widget tests for the now-stable core flow (home → subject → chapter list
→ topic list → quiz → result) and unit tests for the importer/repositories/
controller introduced in M2 and M5 (M4 was absorbed into M2). `test/` is
currently empty; this is the first pass, not exhaustive coverage.

**M10 — Lint/deprecation/polish pass.**
Replace remaining deprecated API usage (`.withOpacity` in `study_mode_page.dart`),
resolve any `flutter analyze` warnings surfaced by the cleanup (e.g.
`avoid_print` is enabled by default via `flutter_lints` and was previously
being silently violated), reconcile formatting inconsistencies left over from
iterative edits, remove magic numbers identified in §2.4 in favor of named
constants or actual data.

Each milestone above is independently approvable — happy to start at M1
whenever you give the go-ahead, or reorder/split further if you'd rather
tackle things in a different sequence.
