import 'package:bpsc_prep/core/database/app_database.dart';
import 'package:bpsc_prep/core/database/database_constants.dart';
import 'package:bpsc_prep/features/quiz/data/models/question_model.dart';

class QuestionLocalDataSource {
  final AppDatabase database;

  QuestionLocalDataSource(this.database);

  Future<List<QuestionModel>> getQuestionsByChapter(
      int chapterId) async {
    final db = await database.database;

    final result = await db.query(
      DatabaseConstants.questionsTable,
      where: '${DatabaseConstants.chapterId} = ?',
      whereArgs: [chapterId],
      orderBy: DatabaseConstants.id,
    );

    return result
        .map((e) => QuestionModel.fromMap(e))
        .toList();
  }

  Future<void> insertQuestions(
      List<QuestionModel> questions) async {
    final db = await database.database;

    final batch = db.batch();

    for (final question in questions) {
      batch.insert(
        DatabaseConstants.questionsTable,
        question.toMap(),
      );
    }

    await batch.commit(noResult: true);
  }

  Future<void> deleteAllQuestions() async {
    final db = await database.database;

    await db.delete(
      DatabaseConstants.questionsTable,
    );
  }
}