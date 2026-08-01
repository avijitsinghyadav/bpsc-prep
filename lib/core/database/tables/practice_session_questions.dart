import 'package:drift/drift.dart';
import 'practice_sessions.dart';
import 'questions.dart';

class PracticeSessionQuestions extends Table {
  IntColumn get sessionId => integer().references(PracticeSessions, #id)();

  IntColumn get questionId => integer().references(Questions, #id)();

  BoolColumn get correct =>
      boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {sessionId, questionId};
}