import 'package:sqflite/sqflite.dart';

import 'database_constants.dart';

class Migrations {
  static Future<void> onCreate(Database db, int version) async {
    print('Creating SQLite database...');
    await db.execute('''
      CREATE TABLE ${DatabaseConstants.questionsTable} (

        ${DatabaseConstants.id} INTEGER PRIMARY KEY,

        ${DatabaseConstants.subjectId} INTEGER NOT NULL,

        ${DatabaseConstants.chapterId} INTEGER NOT NULL,

        ${DatabaseConstants.question} TEXT NOT NULL,

        ${DatabaseConstants.optionA} TEXT NOT NULL,

        ${DatabaseConstants.optionB} TEXT NOT NULL,

        ${DatabaseConstants.optionC} TEXT NOT NULL,

        ${DatabaseConstants.optionD} TEXT NOT NULL,

        ${DatabaseConstants.correctAnswerIndex} INTEGER NOT NULL,

        ${DatabaseConstants.explanation} TEXT,

        ${DatabaseConstants.imagePath} TEXT,

        ${DatabaseConstants.examYear} INTEGER,

        ${DatabaseConstants.examName} TEXT

      );
    ''');

    await db.execute('''
      CREATE TABLE ${DatabaseConstants.subjectsTable} (

        ${DatabaseConstants.id} INTEGER PRIMARY KEY,

        ${DatabaseConstants.subjectName} TEXT NOT NULL

      );
    ''');

    await db.execute('''
      CREATE TABLE ${DatabaseConstants.chaptersTable} (

        ${DatabaseConstants.id} INTEGER PRIMARY KEY,

        ${DatabaseConstants.subjectId} INTEGER NOT NULL,

        ${DatabaseConstants.chapterName} TEXT NOT NULL

      );
    ''');

    await db.execute('''
      CREATE TABLE ${DatabaseConstants.userProgressTable} (

        ${DatabaseConstants.id} INTEGER PRIMARY KEY AUTOINCREMENT,

        question_id INTEGER NOT NULL UNIQUE,

        ${DatabaseConstants.selectedOption} INTEGER,

        ${DatabaseConstants.bookmarked} INTEGER DEFAULT 0,

        ${DatabaseConstants.lastAttempted} INTEGER,

        ${DatabaseConstants.attempts} INTEGER DEFAULT 0,

        ${DatabaseConstants.correctAttempts} INTEGER DEFAULT 0

      );
    ''');
    print('SQLite database created successfully.');
  }

  static Future<void> onUpgrade(
    Database db,
    int oldVersion,
    int newVersion,
  ) async {
    // Future database migrations will go here.
  }
}