import '../../domain/models/subject.dart';
import '../../domain/repositories/home_repository.dart';
import '../dummy_subjects.dart';

class HomeRepositoryImpl implements HomeRepository {
  @override
  List<Subject> getSubjects() {
    return dummySubjects;
  }
}