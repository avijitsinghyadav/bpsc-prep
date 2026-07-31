import 'package:drift/drift.dart';

class Subjects extends Table {
  IntColumn get id => integer()();

  TextColumn get name => text().unique()();

  TextColumn get icon => text().withDefault(const Constant('book'))();

  IntColumn get displayOrder => integer().withDefault(const Constant(0))();

  IntColumn get questionCount => integer().withDefault(const Constant(0))();

  @override
  Set<Column> get primaryKey => {id};
}