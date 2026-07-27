import 'package:sqflite/sqflite.dart';

import '../app_database.dart';
import '../database_constants.dart';
import '../models/subject_model.dart';

class SubjectDao {
  SubjectDao._();

  static Future<List<SubjectModel>> getAllSubjects() async {
    final db = await AppDatabase.instance.database;

    final result = await db.query(
      DatabaseConstants.subjectsTable,
      orderBy: DatabaseConstants.displayOrder,
    );

    return result.map(SubjectModel.fromMap).toList();
  }

  static Future<SubjectModel?> getSubjectById(int id) async {
    final db = await AppDatabase.instance.database;

    final result = await db.query(
      DatabaseConstants.subjectsTable,
      where: '${DatabaseConstants.id} = ?',
      whereArgs: [id],
      limit: 1,
    );

    if (result.isEmpty) return null;

    return SubjectModel.fromMap(result.first);
  }

  static Future<int> insertSubject(SubjectModel subject) async {
    final db = await AppDatabase.instance.database;

    return db.insert(
      DatabaseConstants.subjectsTable,
      subject.toMap(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  static Future<int> updateSubject(SubjectModel subject) async {
    final db = await AppDatabase.instance.database;

    return db.update(
      DatabaseConstants.subjectsTable,
      subject.toMap(),
      where: '${DatabaseConstants.id} = ?',
      whereArgs: [subject.id],
    );
  }

  static Future<int> deleteSubject(int id) async {
    final db = await AppDatabase.instance.database;

    return db.delete(
      DatabaseConstants.subjectsTable,
      where: '${DatabaseConstants.id} = ?',
      whereArgs: [id],
    );
  }
}