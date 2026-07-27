import '../models/subject.dart';

abstract class HomeRepository {
  List<Subject> getSubjects();
}