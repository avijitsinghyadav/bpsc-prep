import 'package:drift/drift.dart';
import 'questions.dart';

class QuestionProgress extends Table {
  IntColumn get questionId => integer().references(Questions, #id)();

  BoolColumn get attempted =>
      boolean().withDefault(const Constant(false))();

  BoolColumn get correct =>
      boolean().withDefault(const Constant(false))();

  IntColumn get attemptCount =>
      integer().withDefault(const Constant(0))();

  IntColumn get correctCount =>
      integer().withDefault(const Constant(0))();

  DateTimeColumn get lastAttempted => dateTime().nullable()();

  @override
  Set<Column> get primaryKey => {questionId};
}