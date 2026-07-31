import 'package:bpsc_prep/core/database/app_database.dart';
import 'package:bpsc_prep/features/quiz/data/models/question_model.dart';
import 'package:drift/drift.dart';

class QuestionLocalDataSource {
  final AppDatabase database;

  QuestionLocalDataSource(this.database);

  Future<List<QuestionModel>> getQuestionsByChapter(int chapterId) async {
    final rows = await (database.select(database.questions)
          ..where((q) => q.chapterId.equals(chapterId))
          ..orderBy([(q) => OrderingTerm(expression: q.id)]))
        .get();

    return rows
        .map(
          (row) => QuestionModel(
            id: row.id,
            subjectId: row.subjectId,
            chapterId: row.chapterId,
            question: row.question,
            optionA: row.optionA,
            optionB: row.optionB,
            optionC: row.optionC,
            optionD: row.optionD,
            correctAnswer: row.correctAnswer,
            explanation: row.explanation ?? '',
            year: row.year,
            exam: row.exam,
            isPreviousYear: row.isPreviousYear,
          ),
        )
        .toList();
  }

  Future<void> insertQuestions(List<QuestionModel> questions) async {
    await database.batch((batch) {
      batch.insertAll(
        database.questions,
        questions.map(
          (q) => QuestionsCompanion.insert(
            id: Value(q.id),
            subjectId: q.subjectId,
            chapterId: q.chapterId,
            question: q.question,
            optionA: q.optionA,
            optionB: q.optionB,
            optionC: q.optionC,
            optionD: q.optionD,
            correctAnswer: q.correctAnswer,
            explanation: Value(q.explanation),
            difficulty: const Value('Medium'),
            year: Value(q.year),
            exam: Value(q.exam),
            language: const Value('English'),
            isPreviousYear: Value(q.isPreviousYear),
            imagePath: const Value(null),
          ),
        ).toList(),
      );
    });
  }

  Future<void> deleteAllQuestions() async {
    await database.delete(database.questions).go();
  }
}