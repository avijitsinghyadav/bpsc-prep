import 'package:drift/drift.dart';

class Questions extends Table {
  IntColumn get id => integer()();

  IntColumn get subjectId => integer()();

  IntColumn get chapterId => integer()();

  TextColumn get question => text()();

  TextColumn get optionA => text()();

  TextColumn get optionB => text()();

  TextColumn get optionC => text()();

  TextColumn get optionD => text()();

  TextColumn get correctAnswer => text()();

  TextColumn get explanation => text().nullable()();

  TextColumn get difficulty =>
      text().withDefault(const Constant('Medium'))();

  IntColumn get year => integer().nullable()();

  TextColumn get exam => text().nullable()();

  TextColumn get language =>
      text().withDefault(const Constant('English'))();

  BoolColumn get isPreviousYear =>
      boolean().withDefault(const Constant(false))();

  TextColumn get imagePath => text().nullable()();

  @override
  Set<Column> get primaryKey => {id};
}