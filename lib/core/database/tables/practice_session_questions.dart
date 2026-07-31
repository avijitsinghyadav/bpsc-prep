import 'package:drift/drift.dart';
import 'practice_sessions.dart';
import 'questions.dart';

class PracticeSessionQuestions extends Table {
  IntColumn get sessionId => integer()();

  IntColumn get questionId => integer()();

  BoolColumn get correct =>
      boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {sessionId, questionId};
}