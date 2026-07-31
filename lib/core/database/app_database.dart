import 'dart:io';

import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import 'tables/bookmarks.dart';
import 'tables/chapters.dart';
import 'tables/dataset_metadata.dart';
import 'tables/practice_session_questions.dart';
import 'tables/practice_sessions.dart';
import 'tables/question_progress.dart';
import 'tables/questions.dart';
import 'tables/subjects.dart';
import 'database_importer.dart';

part 'app_database.g.dart';

@DriftDatabase(
  tables: [
    Subjects,
    Chapters,
    Questions,
    QuestionProgress,
    Bookmarks,
    PracticeSessions,
    PracticeSessionQuestions,
    DatasetMetadata,
  ],
)
class AppDatabase extends _$AppDatabase {
  AppDatabase() : super(_openConnection()) {
    _initialize();
  }

  Future<void> _initialize() async {
    await DatabaseImporter(this).importDatabase();
  }

  @override
  int get schemaVersion => 1;
}

LazyDatabase _openConnection() {
  return LazyDatabase(() async {
    final dir = await getApplicationDocumentsDirectory();
    final file = File(p.join(dir.path, 'bpsc_prep.db'));

    return NativeDatabase.createInBackground(file);
  });
}