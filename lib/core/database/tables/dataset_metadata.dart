import 'package:drift/drift.dart';

class DatasetMetadata extends Table {
  IntColumn get id => integer().autoIncrement()();

  TextColumn get version => text()();

  BoolColumn get imported =>
      boolean().withDefault(const Constant(false))();

  DateTimeColumn get importedAt => dateTime().nullable()();
}