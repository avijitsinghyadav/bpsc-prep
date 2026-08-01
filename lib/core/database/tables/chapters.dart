import 'package:drift/drift.dart';

import 'subjects.dart';

class Chapters extends Table {
  IntColumn get id => integer()();

  IntColumn get subjectId => integer().references(Subjects, #id)();

  TextColumn get name => text()();

  IntColumn get displayOrder => integer().withDefault(const Constant(0))();

  IntColumn get questionCount => integer().withDefault(const Constant(0))();

  @override
  Set<Column> get primaryKey => {id};
}