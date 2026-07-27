import 'package:flutter/foundation.dart';
import 'package:sqflite/sqflite.dart';
import 'database_seeder.dart';

import 'database_constants.dart';

class Migrations {
  static Future<void> onCreate(Database db, int version) async {
    debugPrint('Creating SQLite database...');

    // Questions Table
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
        ${DatabaseConstants.examName} TEXT,
        source TEXT DEFAULT 'PYQ',
        FOREIGN KEY (${DatabaseConstants.subjectId})
            REFERENCES ${DatabaseConstants.subjectsTable}(${DatabaseConstants.id}),
        FOREIGN KEY (${DatabaseConstants.chapterId})
            REFERENCES ${DatabaseConstants.chaptersTable}(${DatabaseConstants.id})
      )
      ''');

    // Subjects Table
    await db.execute('''
      CREATE TABLE ${DatabaseConstants.subjectsTable} (
        ${DatabaseConstants.id} INTEGER PRIMARY KEY,
        ${DatabaseConstants.subjectName} TEXT NOT NULL,
        icon TEXT,
        display_order INTEGER NOT NULL,
        question_count INTEGER NOT NULL DEFAULT 0
      )
      ''');

    // Chapters Table
    await db.execute('''
    CREATE TABLE ${DatabaseConstants.chaptersTable} (
      ${DatabaseConstants.id} INTEGER PRIMARY KEY,
      ${DatabaseConstants.subjectId} INTEGER NOT NULL,
      ${DatabaseConstants.chapterName} TEXT NOT NULL,
      display_order INTEGER NOT NULL,
      question_count INTEGER NOT NULL DEFAULT 0,
      FOREIGN KEY (${DatabaseConstants.subjectId})
          REFERENCES ${DatabaseConstants.subjectsTable}(${DatabaseConstants.id})
    )
    ''');

    // User Progress Table
    await db.execute('''
    CREATE TABLE ${DatabaseConstants.userProgressTable} (
      ${DatabaseConstants.id} INTEGER PRIMARY KEY AUTOINCREMENT,
      ${DatabaseConstants.questionId} INTEGER UNIQUE NOT NULL,
      ${DatabaseConstants.selectedOption} INTEGER,
      ${DatabaseConstants.bookmarked} INTEGER NOT NULL DEFAULT 0,
      ${DatabaseConstants.lastAttempted} TEXT,
      ${DatabaseConstants.attempts} INTEGER NOT NULL DEFAULT 0,
      ${DatabaseConstants.correctAttempts} INTEGER NOT NULL DEFAULT 0,
      FOREIGN KEY (${DatabaseConstants.questionId})
          REFERENCES ${DatabaseConstants.questionsTable}(${DatabaseConstants.id})
    )
    ''');
    await DatabaseSeeder.seedSubjects(db);
    debugPrint('SQLite database created successfully.');

    final tables = await db.rawQuery(
      "SELECT name FROM sqlite_master WHERE type='table';",
    );

    debugPrint('Tables: $tables');

    final count = Sqflite.firstIntValue(
      await db.rawQuery(
        'SELECT COUNT(*) FROM ${DatabaseConstants.subjectsTable}',
      ),
    );

    debugPrint('Subjects inserted: $count');
  }

  static Future<void> onUpgrade(
    Database db,
    int oldVersion,
    int newVersion,
  ) async {
    await db.execute(
        'DROP TABLE IF EXISTS ${DatabaseConstants.questionsTable}');
    await db.execute(
        'DROP TABLE IF EXISTS ${DatabaseConstants.subjectsTable}');
    await db.execute(
        'DROP TABLE IF EXISTS ${DatabaseConstants.chaptersTable}');
    await db.execute(
        'DROP TABLE IF EXISTS ${DatabaseConstants.userProgressTable}');

    await onCreate(db, newVersion);
  }
}