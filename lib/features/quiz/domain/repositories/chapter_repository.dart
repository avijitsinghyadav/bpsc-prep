import '../models/chapter.dart';

abstract class ChapterRepository {
  Future<List<Chapter>> getChaptersBySubject(int subjectId);
}
