import 'package:drift/drift.dart';

import 'chapters.dart';
import 'subjects.dart';

class Questions extends Table {
  IntColumn get id => integer()();

  IntColumn get subjectId => integer().references(Subjects, #id)();

  IntColumn get chapterId => integer().references(Chapters, #id)();

  TextColumn get question => text()();

  // Every eligible question has at least 2 real options, so A/B stay
  // required. C/D/E are nullable because the dataset legitimately has
  // questions with only 2 or 3 real options -- previously these were padded
  // with empty strings (schema v3 and earlier), which rendered as blank,
  // tappable option buttons in the UI. Nullable + "only render non-null
  // options" replaces that padding.
  TextColumn get optionA => text()();

  TextColumn get optionB => text()();

  TextColumn get optionC => text().nullable()();

  TextColumn get optionD => text().nullable()();

  // Added in schema v4: some questions have a genuine 5th option (~44% of
  // the dataset, per the frozen dataset's own validation report) that was
  // previously silently discarded at import because this column didn't
  // exist.
  TextColumn get optionE => text().nullable()();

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

  // Added in schema v2: the dataset's most granular, most reliable
  // categorization field (391 distinct values; ~2,662 records have an empty
  // `chapter` but a real `topic`). Previously parsed by nothing -- discarded
  // silently at import. Defaults to '' (not nullable) to match how `chapter`
  // already represents "no value" in this schema, so existing code that
  // treats an empty string as "no value" for `chapter` keeps working the
  // same way for `topic`.
  TextColumn get topic => text().withDefault(const Constant(''))();

  @override
  Set<Column> get primaryKey => {id};
}