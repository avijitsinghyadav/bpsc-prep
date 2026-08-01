import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:drift/drift.dart';

import 'app_database.dart';
import 'models/import_question.dart';

/// Why a question was left out of the playable set. Mirrors the eligibility
/// rule from the Release Quality milestone: question text must exist, at
/// least 2 valid options must exist, and a valid correct answer must exist.
enum _ExclusionReason {
  noQuestionText,
  contaminatedStem,
  tooManyRawOptions,
  fragmentedOptions,
  fewerThanTwoOptions,
  invalidAnswerLetter,
  answerIndexOutOfRange,
  answerPointsToBlankOption,
}

/// Result of running one [ImportQuestion] through eligibility. Either
/// [realOptions] is a 2-5 entry, front-compacted list of the question's
/// genuine options (safe to assign directly to optionA..E in that order),
/// or [reason] explains why it was excluded.
class _EligibilityResult {
  final List<String>? realOptions;
  final _ExclusionReason? reason;

  const _EligibilityResult.eligible(this.realOptions) : reason = null;
  const _EligibilityResult.excluded(this.reason) : realOptions = null;

  bool get isEligible => realOptions != null;
}

class DatabaseImporter {
  final AppDatabase db;

  DatabaseImporter(this.db);

  static const _letterIndex = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4};

  /// A well-formed question in this dataset never legitimately has more than
  /// 5 real options -- a handful of "Match List I/II" and Assertion-Reason
  /// questions have their options field corrupted upstream (in the JSON
  /// itself, not the Flutter importer) into 6-11 fragments. This threshold
  /// is a mechanical, content-blind way to catch that corruption without
  /// guessing at which fragments are "real".
  static const _maxRealOptions = 5;

  /// True if a non-empty raw option entry appears *after* a blank one that
  /// is itself followed by more non-empty content further down the array --
  /// i.e. blanks are interleaved with content rather than only trailing
  /// (padding-style). This is the fingerprint of the JSON's "one option got
  /// split across two array slots" corruption (seen in Assertion-Reason
  /// questions where an embedded "(A)"/"(R)" marker inside the option text
  /// confused the option-boundary detection upstream).
  static bool _isFragmented(List<String> rawOptions) {
    var seenBlank = false;
    for (final opt in rawOptions) {
      final blank = opt.trim().isEmpty;
      if (blank) {
        seenBlank = true;
      } else if (seenBlank) {
        return true;
      }
    }
    return false;
  }

  /// Undoes PDF line-wrap hyphenation artifacts (e.g. "op- tion" -> "option")
  /// before pattern matching below. Detection-only -- never changes what
  /// gets stored or displayed.
  static final RegExp _hyphenLineBreak = RegExp(r'(\w)-\s+(\w)');

  /// Phrases that only make sense as a post-hoc justification of which
  /// option/statement is correct -- never as part of a question *prompt*
  /// itself (a real question asks the reader to determine the answer; it
  /// doesn't declare it). Their presence in the `question` field is a
  /// mechanical, content-blind signature that a chunk of the *previous*
  /// question's explanation text bled into this question's stem during
  /// extraction upstream (the JSON's own defect, not this app's).
  ///
  /// Verified against the full 4,474-question dataset before adopting: only
  /// the 9 already-confirmed-corrupted records match any of these phrases --
  /// zero legitimate questions (including the ~125 "Consider the following
  /// statements: 1. ... 2. ... Which of the above is/are correct?" questions
  /// that a naive "embedded question number" check would have wrongly
  /// flagged) contain them. Each phrase below is deliberately narrow for
  /// that reason -- broader patterns (e.g. any digit+period inside the
  /// stem) were tried first and rejected for matching legitimate multi-
  /// statement questions.
  static final RegExp _contaminatedStemPattern = RegExp(
    r'\boption\s*\([a-e]\)\s+(is|has\s+been|was)\b'
    r'|\btherefore,?\s+(?:in\s+)?option\b'
    r'|\bhence,?\s+option\b'
    r'|\bthus,?\s+option\b'
    r'|\bis\s+the\s+correct\s+answer\b'
    r'|\bconsidered\s+option\s*\([a-e]\)'
    r'|\bcorrect\s+option\s+is\b'
    r'|\bthe\s+correct\s+answer\s+is\b'
    r'|\bstatement\s*\d+\s+is\s+(also\s+)?(correct|incorrect)\b'
    r'|\banswer\s+key\b'
    r'|\bit\s+is\s+clear\s+that\s+option\b'
    r'|\bclearly,?\s+option\b',
    caseSensitive: false,
  );

  static bool _hasContaminatedStem(String question) {
    final normalized = question.replaceAllMapped(
      _hyphenLineBreak,
      (m) => '${m[1]}${m[2]}',
    );
    return _contaminatedStemPattern.hasMatch(normalized);
  }

  _EligibilityResult _checkEligibility(ImportQuestion q) {
    if (q.question.trim().isEmpty) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.noQuestionText,
      );
    }

    if (_hasContaminatedStem(q.question)) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.contaminatedStem,
      );
    }

    final rawOptions = q.options.map((o) => (o ?? '').toString()).toList();
    final nonEmpty = rawOptions.map((o) => o.trim()).where(
          (o) => o.isNotEmpty,
        );
    final nonEmptyCount = nonEmpty.length;

    if (nonEmptyCount > _maxRealOptions) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.tooManyRawOptions,
      );
    }

    if (_isFragmented(rawOptions)) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.fragmentedOptions,
      );
    }

    if (nonEmptyCount < 2) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.fewerThanTwoOptions,
      );
    }

    final letter = q.answer.trim().toUpperCase();
    final answerIndex = _letterIndex[letter];

    if (answerIndex == null) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.invalidAnswerLetter,
      );
    }

    if (answerIndex >= rawOptions.length) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.answerIndexOutOfRange,
      );
    }

    if (rawOptions[answerIndex].trim().isEmpty) {
      return const _EligibilityResult.excluded(
        _ExclusionReason.answerPointsToBlankOption,
      );
    }

    // Not fragmented, and not over the max, so every non-blank entry is
    // already contiguous from the front (only trailing blanks, if any, were
    // dropped) -- compacting to just the non-empty entries preserves the
    // original letter-to-position mapping the answer index was validated
    // against above.
    return _EligibilityResult.eligible(nonEmpty.toList());
  }

  Future<void> importDatabase() async {
    // --- TEMPORARY DIAGNOSTIC INSTRUMENTATION (regression investigation) ---
    // Answers item 6/7 context: which AppDatabase instance is this importer
    // bound to, and when does its work actually start.
    print(
      "[IMPORTER] importDatabase() entered on db instance="
      "${identityHashCode(db)} at ${DateTime.now()}",
    );

    final subjectCount =
        await db.select(db.subjects).get().then((e) => e.length);

    print("[IMPORTER] pre-check: subjects currently in DB = $subjectCount "
        "at ${DateTime.now()}");

    if (subjectCount > 0) {
      print("Database already imported.");
      return;
    }

    print("Starting database import...");

    try {
      final jsonString = await rootBundle.loadString(
        'assets/data/questions_verified.json',
      );

      final List<dynamic> rawList = jsonDecode(jsonString);

      final allQuestions =
          rawList.map((e) => ImportQuestion.fromJson(e)).toList();

      print("Questions found: ${allQuestions.length}");

      // ---------- ELIGIBILITY ----------
      // Ineligible questions are excluded before subjects/chapters are even
      // derived, not filtered at query time later -- so `questionCount` on
      // every Subject/Chapter row, and the existence of the row itself,
      // always reflects what's actually playable. No subject or chapter
      // with zero playable questions is ever inserted, which is what
      // guarantees Chapter List / Topic List can never lead to a dead-end
      // empty quiz screen.
      final eligible = <(ImportQuestion, List<String>)>[];
      final exclusionCounts = <_ExclusionReason, int>{};

      for (final q in allQuestions) {
        final result = _checkEligibility(q);

        if (result.isEligible) {
          eligible.add((q, result.realOptions!));
        } else {
          exclusionCounts[result.reason!] =
              (exclusionCounts[result.reason!] ?? 0) + 1;
        }
      }

      print(
        "Eligible questions: ${eligible.length} / ${allQuestions.length} "
        "(excluded: ${allQuestions.length - eligible.length})",
      );
      for (final entry in exclusionCounts.entries) {
        print("  excluded[${entry.key.name}] = ${entry.value}");
      }

      // --- TEMPORARY DIAGNOSTIC INSTRUMENTATION (regression investigation) ---
      // Answers item 2: does execution actually reach and enter the
      // transaction callback.
      print("[IMPORTER] about to call db.transaction() at ${DateTime.now()}");

      await db.transaction(() async {
        print(
          "[IMPORTER] INSIDE transaction callback (entered) "
          "at ${DateTime.now()}",
        );

        // ---------- SUBJECTS ----------
        final Map<String, int> subjectIds = {};
        int nextSubjectId = 1;

        for (final (q, _) in eligible) {
          if (!subjectIds.containsKey(q.subject)) {
            subjectIds[q.subject] = nextSubjectId;

            await db.into(db.subjects).insert(
              SubjectsCompanion.insert(
                id: Value(nextSubjectId),
                name: q.subject,
                icon: const Value("book"),
                displayOrder: Value(nextSubjectId),
                questionCount: const Value(0),
              ),
            );

            nextSubjectId++;
          }
        }

        // Answers item 3 (subjects loop): did it run to completion, and how
        // many distinct subjects did it actually insert.
        print(
          "[IMPORTER] subjects loop finished: inserted ${subjectIds.length} "
          "distinct subjects at ${DateTime.now()}",
        );

        // ---------- CHAPTERS ----------
        final Map<String, int> chapterIds = {};
        int nextChapterId = 1;

        for (final (q, _) in eligible) {
          final subjectId = subjectIds[q.subject]!;
          final key = "$subjectId|${q.chapter}";

          if (!chapterIds.containsKey(key)) {
            chapterIds[key] = nextChapterId;

            await db.into(db.chapters).insert(
              ChaptersCompanion.insert(
                id: Value(nextChapterId),
                subjectId: subjectId,
                name: q.chapter,
                displayOrder: Value(nextChapterId),
                questionCount: const Value(0),
              ),
            );

            nextChapterId++;
          }
        }

        // Answers item 3 (chapters loop).
        print(
          "[IMPORTER] chapters loop finished: inserted ${chapterIds.length} "
          "distinct chapters at ${DateTime.now()}",
        );

        // ---------- UPDATE COUNTS ----------
        for (final entry in subjectIds.entries) {
          final count =
              eligible.where((e) => e.$1.subject == entry.key).length;

          await (db.update(db.subjects)
                ..where((tbl) => tbl.id.equals(entry.value)))
              .write(
            SubjectsCompanion(
              questionCount: Value(count),
            ),
          );
        }

        for (final entry in chapterIds.entries) {
          final parts = entry.key.split("|");
          final subjectId = int.parse(parts[0]);
          final chapter = parts[1];

          final count = eligible.where(
            (e) =>
                subjectIds[e.$1.subject] == subjectId &&
                e.$1.chapter == chapter,
          ).length;

          await (db.update(db.chapters)
                ..where((tbl) => tbl.id.equals(entry.value)))
              .write(
            ChaptersCompanion(
              questionCount: Value(count),
            ),
          );
        }

        // Answers item 3 (update-counts loops).
        print(
          "[IMPORTER] question-count update loops finished "
          "at ${DateTime.now()}",
        );

        // ---------- QUESTIONS ----------
        int questionId = 1;

        for (final (q, realOptions) in eligible) {
          final subjectId = subjectIds[q.subject]!;
          final chapterId = chapterIds["$subjectId|${q.chapter}"]!;

          await db.into(db.questions).insert(
            QuestionsCompanion.insert(
              id: Value(questionId),
              subjectId: subjectId,
              chapterId: chapterId,
              question: q.question,
              optionA: realOptions[0],
              optionB: realOptions[1],
              optionC: Value(
                realOptions.length > 2 ? realOptions[2] : null,
              ),
              optionD: Value(
                realOptions.length > 3 ? realOptions[3] : null,
              ),
              optionE: Value(
                realOptions.length > 4 ? realOptions[4] : null,
              ),
              correctAnswer: q.answer.trim().toUpperCase(),
              explanation: Value(q.explanation),
              difficulty: const Value("Medium"),
              year: const Value.absent(),
              exam: Value(q.exam.join(", ")),
              language: const Value("English"),
              isPreviousYear: const Value(true),
              imagePath: Value(q.imagePath),
              topic: Value(q.topic),
            ),
          );

          questionId++;
        }

        // Answers item 3 (questions loop): expected count is `eligible.length`
        // (4,145 per the last eligibility run) -- compare against this.
        print(
          "[IMPORTER] questions loop finished: inserted "
          "${questionId - 1} rows (eligible.length=${eligible.length}) "
          "at ${DateTime.now()}",
        );

        print(
          "[IMPORTER] reached end of transaction callback (about to return, "
          "commit happens after this) at ${DateTime.now()}",
        );
      });

      print(
        "[IMPORTER] db.transaction() returned normally (this only happens "
        "if it committed -- Drift rolls back and rethrows otherwise) "
        "at ${DateTime.now()}",
      );

      // --- TEMPORARY DIAGNOSTIC INSTRUMENTATION (regression investigation) ---
      // Answers item 1 directly: raw COUNT(*) against each table, executed
      // immediately after the transaction returns, on this same `db`
      // instance/connection -- not inferred from anything else.
      final subjectsCountRow = await db
          .customSelect('SELECT COUNT(*) AS c FROM subjects')
          .getSingle();
      final chaptersCountRow = await db
          .customSelect('SELECT COUNT(*) AS c FROM chapters')
          .getSingle();
      final questionsCountRow = await db
          .customSelect('SELECT COUNT(*) AS c FROM questions')
          .getSingle();

      print(
        "[IMPORTER] POST-COMMIT SELECT COUNT(*): "
        "subjects=${subjectsCountRow.data['c']} "
        "chapters=${chaptersCountRow.data['c']} "
        "questions=${questionsCountRow.data['c']} "
        "at ${DateTime.now()}",
      );

      print("Database import completed.");
    } catch (error, stackTrace) {
      // Previously there was no error handling here at all, so an exception
      // partway through the transaction would have aborted the import
      // silently. Drift rolls back and rethrows on any error inside
      // transaction(), so surfacing it here makes failures visible instead
      // of appearing as a harmless-looking empty database.
      //
      // Answers item 4 directly: if this branch never prints, no exception
      // is being swallowed anywhere in this method -- there is no other
      // catch block in this file.
      print("[IMPORTER] EXCEPTION DURING IMPORT: $error");
      print("[IMPORTER] STACK TRACE:\n$stackTrace");
      rethrow;
    }
  }
}
