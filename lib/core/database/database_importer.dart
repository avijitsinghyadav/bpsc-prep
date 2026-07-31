import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:drift/drift.dart';

import 'app_database.dart';
import 'models/import_question.dart';

class DatabaseImporter {
  final AppDatabase db;

  DatabaseImporter(this.db);

  Future<void> importDatabase() async {
    // Already imported?
    final subjectCount =
        await db.select(db.subjects).get().then((e) => e.length);

    if (subjectCount > 0) {
      print("Database already imported.");
      return;
    }

    print("Starting database import...");

    final jsonString = await rootBundle.loadString(
      'assets/data/questions_verified.json',
    );

     final List<dynamic> rawList = jsonDecode(jsonString);

    final questions = rawList
            .map((e) => ImportQuestion.fromJson(e))
            .toList();

    print("Questions found: ${questions.length}");
        await db.transaction(() async {
      // ---------- SUBJECTS ----------
      final Map<String, int> subjectIds = {};
      int nextSubjectId = 1;

      for (final q in questions) {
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

      // ---------- CHAPTERS ----------
      final Map<String, int> chapterIds = {};
      int nextChapterId = 1;

      for (final q in questions) {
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

      // ---------- UPDATE COUNTS ----------
      for (final entry in subjectIds.entries) {
        final count =
            questions.where((e) => e.subject == entry.key).length;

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

        final count = questions.where(
          (e) =>
              subjectIds[e.subject] == subjectId &&
              e.chapter == chapter,
        ).length;

        await (db.update(db.chapters)
              ..where((tbl) => tbl.id.equals(entry.value)))
            .write(
          ChaptersCompanion(
            questionCount: Value(count),
          ),
        );
      }

      // ---------- QUESTIONS ----------
      int questionId = 1;

      for (final q in questions) {
        final subjectId = subjectIds[q.subject]!;
        final chapterId =
            chapterIds["$subjectId|${q.chapter}"]!;

        final opts = List<String>.from(q.options);

        while (opts.length < 4) {
          opts.add("");
        }

        await db.into(db.questions).insert(
          QuestionsCompanion.insert(
            id: Value(questionId),
            subjectId: subjectId,
            chapterId: chapterId,
            question: q.question,
            optionA: opts[0],
            optionB: opts[1],
            optionC: opts[2],
            optionD: opts[3],
            correctAnswer: q.answer.toUpperCase(),
            explanation: Value(q.explanation),
            difficulty: const Value("Medium"),
            year: const Value.absent(),
            exam: Value(q.exam.join(", ")),
            language: const Value("English"),
            isPreviousYear: const Value(true),
            imagePath: Value(q.imagePath),
          ),
        );

        questionId++;
      }
    });

    print("Database import completed.");

    // Step 2 will go here.
  }
}