import 'package:drift/drift.dart';

class PracticeSessions extends Table {
  IntColumn get id => integer().autoIncrement()();

  DateTimeColumn get startedAt =>
      dateTime().withDefault(currentDateAndTime)();

  DateTimeColumn get completedAt => dateTime().nullable()();

  TextColumn get mode => text()();
}