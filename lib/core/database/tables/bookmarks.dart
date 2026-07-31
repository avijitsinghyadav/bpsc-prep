import 'package:drift/drift.dart';
import 'questions.dart';

class Bookmarks extends Table {
  IntColumn get questionId => integer()();

  DateTimeColumn get createdAt =>
      dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {questionId};
}