import 'package:bpsc_prep/core/database/app_database.dart';
import 'package:bpsc_prep/core/database/models/subject_model.dart';

import '../../domain/repositories/subject_repository.dart';
import 'package:drift/drift.dart';

class SubjectRepositoryImpl implements SubjectRepository {
  final AppDatabase _db;

  SubjectRepositoryImpl(this._db);

  @override
  Future<List<SubjectModel>> getAllSubjects() async {

    final rows = await (_db.select(_db.subjects)).get();

  print("======================================");

  print("SUBJECTS IN DATABASE = ${rows.length}");

  for (final row in rows) {

    print("${row.id} -> ${row.name}");

  }

  print("======================================");

  return rows

      .map(

        (row) => SubjectModel(

          id: row.id,

          name: row.name,

          icon: row.icon,

          displayOrder: row.displayOrder,

          questionCount: row.questionCount,

        ),

      )

      .toList();

    

    
    // final rows = await (_db.select(_db.subjects)
    //       ..orderBy([
    //         (t) => OrderingTerm(expression: t.displayOrder),
    //       ]))
    //     .get();

    // return rows
    //     .map(
    //       (row) => SubjectModel(
    //         id: row.id,
    //         name: row.name,
    //         icon: row.icon,
    //         displayOrder: row.displayOrder,
    //         questionCount: row.questionCount,
    //       ),
    //     )
    //     .toList();
  }

  @override
  Future<SubjectModel?> getSubjectById(int id) async {
    final row = await (_db.select(_db.subjects)
          ..where((tbl) => tbl.id.equals(id)))
        .getSingleOrNull();

    if (row == null) return null;

    return SubjectModel(
      id: row.id,
      name: row.name,
      icon: row.icon,
      displayOrder: row.displayOrder,
      questionCount: row.questionCount,
    );
  }

  @override
  Future<void> insertSubject(SubjectModel subject) async {
    await _db.into(_db.subjects).insert(
          SubjectsCompanion.insert(
            id: Value(subject.id),
            name: subject.name,
            icon: Value(subject.icon),
            displayOrder: Value(subject.displayOrder),
            questionCount: Value(subject.questionCount),
          ),
        );
  }

  @override
  Future<void> updateSubject(SubjectModel subject) async {
    await (_db.update(_db.subjects)
          ..where((tbl) => tbl.id.equals(subject.id)))
        .write(
      SubjectsCompanion(
        name: Value(subject.name),
        icon: Value(subject.icon),
        displayOrder: Value(subject.displayOrder),
        questionCount: Value(subject.questionCount),
      ),
    );
  }

  @override
  Future<void> deleteSubject(int id) async {
    await (_db.delete(_db.subjects)
          ..where((tbl) => tbl.id.equals(id)))
        .go();
  }
}