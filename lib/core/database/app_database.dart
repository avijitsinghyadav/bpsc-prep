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
    // --- TEMPORARY DIAGNOSTIC INSTRUMENTATION (regression investigation) ---
    // Answers "does more than one AppDatabase instance get created" (item 7
    // of the investigation) directly: if this print appears more than once
    // in one app run, HomePage and DatabaseImporter are NOT necessarily
    // sharing the same instance.
    print(
      "[DB] AppDatabase constructed. instance=${identityHashCode(this)} "
      "at ${DateTime.now()}",
    );
    _initialize();
  }

  Future<void> _initialize() async {
    print(
      "[DB] _initialize() calling DatabaseImporter.importDatabase() on "
      "instance=${identityHashCode(this)} at ${DateTime.now()}",
    );
    await DatabaseImporter(this).importDatabase();
    print(
      "[DB] _initialize() returned (importDatabase future completed) on "
      "instance=${identityHashCode(this)} at ${DateTime.now()}",
    );
  }

  @override
  int get schemaVersion => 5;

  // Schema v1 -> v2: adds `Questions.topic` and foreign-key constraints
  // across every FK-shaped column (see the table files under `tables/`).
  // SQLite can't add a foreign-key constraint to an already-existing table
  // via ALTER TABLE, so the constrained tables need to be recreated rather
  // than altered in place. This is safe to do destructively at this stage
  // specifically because: (a) `Subjects`/`Chapters`/`Questions` are content
  // tables fully repopulated from the bundled dataset by `DatabaseImporter`
  // on next launch, and (b) `QuestionProgress`/`Bookmarks`/`PracticeSessions`/
  // `PracticeSessionQuestions` are not yet written to by any code in the app
  // (confirmed during the architecture audit), so there is no real user data
  // to preserve across this particular migration. A later schema change that
  // *does* need to preserve real user data should use a genuine step-by-step
  // migration instead of this pattern.
  //
  // Schema v2 -> v3: no column changes. `Questions.topic` already existed in
  // v2, but `DatabaseImporter` never populated it, so any device that already
  // ran the v2 import has content tables full of rows with `topic == ''`.
  // The importer now reads and inserts `topic`, but it only ever imports
  // once (it skips itself when `Subjects` is non-empty), so bumping the
  // schema version forces the same destructive recreate as v1->v2, which in
  // turn makes `Subjects` empty again and lets the importer repopulate every
  // row with real topic values on next launch. Same no-real-user-data
  // justification as above applies.
  //
  // Schema v3 -> v4: `Questions.optionC`/`optionD` become nullable and a new
  // nullable `optionE` is added. Release-quality audit found that questions
  // with only 2-3 real options were being padded with empty strings to fill
  // all 4 columns (rendered as blank, tappable option buttons), and every
  // genuine 5th option was silently discarded (no column to hold it). Same
  // forced-reimport mechanism and no-real-user-data justification as v2->v3.
  //
  // Schema v4 -> v5: no column changes. `DatabaseImporter`'s eligibility
  // check gained a new rule (`contaminatedStem`) that rejects questions
  // whose stem contains bled-in explanation text from the previous question
  // (e.g. "Therefore, option (d) is not correct. 11. Which five year plan
  // ..."). Since the importer only ever imports once, a device that already
  // imported under the old rules would keep showing those 9 records forever
  // without this forced reimport. Same mechanism/justification as v2->v3.
  @override
  MigrationStrategy get migration => MigrationStrategy(
        onCreate: (m) => m.createAll(),
        onUpgrade: (m, from, to) async {
          if (from < 5) {
            for (final table in allTables) {
              await m.deleteTable(table.actualTableName);
            }
            await m.createAll();
          }
        },
      );
}

LazyDatabase _openConnection() {
  return LazyDatabase(() async {
    final dir = await getApplicationDocumentsDirectory();
    final file = File(p.join(dir.path, 'bpsc_prep.db'));

    // --- TEMPORARY DIAGNOSTIC INSTRUMENTATION (regression investigation) ---
    // Answers item 6: the absolute SQLite file path this connection opens.
    print("[DB] Opening SQLite file at absolute path: ${file.absolute.path}");

    return NativeDatabase.createInBackground(
      file,
      setup: (rawDb) {
        // Foreign-key constraints are declared on the tables (schema v2)
        // but SQLite does not enforce them unless this pragma is set on
        // every connection -- without it, the `.references(...)` clauses
        // would only be decorative.
        rawDb.execute('PRAGMA foreign_keys = ON;');
      },
    );
  });
}