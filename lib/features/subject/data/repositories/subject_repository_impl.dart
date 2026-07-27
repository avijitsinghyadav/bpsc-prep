import '../../../../core/database/dao/subject_dao.dart';
import '../../../../core/database/models/subject_model.dart';
import '../../domain/repositories/subject_repository.dart';

class SubjectRepositoryImpl implements SubjectRepository {
  @override
  Future<List<SubjectModel>> getAllSubjects() {
    return SubjectDao.getAllSubjects();
  }

  @override
  Future<SubjectModel?> getSubjectById(int id) {
    return SubjectDao.getSubjectById(id);
  }

  @override
  Future<void> insertSubject(SubjectModel subject) async {
    await SubjectDao.insertSubject(subject);
  }

  @override
  Future<void> updateSubject(SubjectModel subject) async {
    await SubjectDao.updateSubject(subject);
  }

  @override
  Future<void> deleteSubject(int id) async {
    await SubjectDao.deleteSubject(id);
  }
}