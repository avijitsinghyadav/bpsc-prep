import '../../../../core/database/models/subject_model.dart';

abstract class SubjectRepository {
  Future<List<SubjectModel>> getAllSubjects();

  Future<SubjectModel?> getSubjectById(int id);

  Future<void> insertSubject(SubjectModel subject);

  Future<void> updateSubject(SubjectModel subject);

  Future<void> deleteSubject(int id);
}