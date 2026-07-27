import '../models/chapter.dart';

abstract class ChapterRepository {
  List<Chapter> getChaptersBySubject(int subjectId);
}