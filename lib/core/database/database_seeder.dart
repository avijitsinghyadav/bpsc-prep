import 'package:sqflite/sqflite.dart';

import 'database_constants.dart';

class DatabaseSeeder {
  DatabaseSeeder._();

  static Future<void> seedSubjects(Database db) async {
    final subjects = [
      {
        DatabaseConstants.id: 1,
        DatabaseConstants.subjectName: 'History',
        DatabaseConstants.icon: 'history',
        DatabaseConstants.displayOrder: 1,
        DatabaseConstants.questionCount: 0,
      },
      {
        DatabaseConstants.id: 2,
        DatabaseConstants.subjectName: 'Geography',
        DatabaseConstants.icon: 'public',
        DatabaseConstants.displayOrder: 2,
        DatabaseConstants.questionCount: 0,
      },
      {
        DatabaseConstants.id: 3,
        DatabaseConstants.subjectName: 'Polity',
        DatabaseConstants.icon: 'gavel',
        DatabaseConstants.displayOrder: 3,
        DatabaseConstants.questionCount: 0,
      },
      {
        DatabaseConstants.id: 4,
        DatabaseConstants.subjectName: 'Economy',
        DatabaseConstants.icon: 'account_balance',
        DatabaseConstants.displayOrder: 4,
        DatabaseConstants.questionCount: 0,
      },
      {
        DatabaseConstants.id: 5,
        DatabaseConstants.subjectName: 'Science',
        DatabaseConstants.icon: 'science',
        DatabaseConstants.displayOrder: 5,
        DatabaseConstants.questionCount: 0,
      },
    ];

    for (final subject in subjects) {
      await db.insert(
        DatabaseConstants.subjectsTable,
        subject,
      );
    }
  }
}