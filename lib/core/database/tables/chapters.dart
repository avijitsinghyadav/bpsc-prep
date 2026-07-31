import 'package:drift/drift.dart';

class Chapters extends Table {
  IntColumn get id => integer()();

  IntColumn get subjectId => integer()();

  TextColumn get name => text()();

  IntColumn get displayOrder => integer().withDefault(const Constant(0))();

  IntColumn get questionCount => integer().withDefault(const Constant(0))();

  @override
  Set<Column> get primaryKey => {id};
}