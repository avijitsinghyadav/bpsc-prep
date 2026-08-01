import 'package:bpsc_prep/core/database/app_database.dart';
import 'package:bpsc_prep/features/quiz/data/models/question_model.dart';
import 'package:bpsc_prep/features/quiz/domain/models/chapter.dart'
    as domain;
import 'package:bpsc_prep/features/quiz/domain/models/topic.dart';
import 'package:drift/drift.dart';

class QuestionLocalDataSource {
  final AppDatabase database;

  QuestionLocalDataSource(this.database);

  Future<List<domain.Chapter>> getChaptersBySubject(int subjectId) async {
    final rows = await (database.select(database.chapters)
          ..where((c) => c.subjectId.equals(subjectId))
          ..orderBy([(c) => OrderingTerm(expression: c.displayOrder)]))
        .get();

    return rows
        .map(
          (row) => domain.Chapter(
            id: row.id,
            subjectId: row.subjectId,
            name: row.name,
            questionCount: row.questionCount,
          ),
        )
        .toList();
  }

  Future<List<Topic>> getTopicsByChapter(int chapterId) async {
    final countExpr = database.questions.id.count();

    final query = database.selectOnly(database.questions)
      ..addColumns([database.questions.topic, countExpr])
      ..where(
        database.questions.chapterId.equals(chapterId) &
            database.questions.topic.isNotValue(''),
      )
      ..groupBy([database.questions.topic]);

    final rows = await query.get();

    return rows
        .map(
          (row) => Topic(
            chapterId: chapterId,
            name: row.read(database.questions.topic)!,
            questionCount: row.read(countExpr)!,
          ),
        )
        .toList();
  }

  Future<List<QuestionModel>> getQuestionsByChapter(int chapterId) async {
    final rows = await (database.select(database.questions)
          ..where((q) => q.chapterId.equals(chapterId))
          ..orderBy([(q) => OrderingTerm(expression: q.id)]))
        .get();

    return rows.map(_mapQuestion).toList();
  }

  Future<List<QuestionModel>> getQuestionsByTopic(
    int chapterId,
    String topic,
  ) async {
    final rows = await (database.select(database.questions)
          ..where(
            (q) => q.chapterId.equals(chapterId) & q.topic.equals(topic),
          )
          ..orderBy([(q) => OrderingTerm(expression: q.id)]))
        .get();

    return rows.map(_mapQuestion).toList();
  }

  QuestionModel _mapQuestion(Question row) {
    return QuestionModel(
      id: row.id,
      subjectId: row.subjectId,
      chapterId: row.chapterId,
      question: row.question,
      optionA: row.optionA,
      optionB: row.optionB,
      optionC: row.optionC,
      optionD: row.optionD,
      optionE: row.optionE,
      correctAnswer: row.correctAnswer,
      explanation: row.explanation ?? '',
      year: row.year,
      exam: row.exam,
      isPreviousYear: row.isPreviousYear,
    );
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
            optionC: Value(q.optionC),
            optionD: Value(q.optionD),
            optionE: Value(q.optionE),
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