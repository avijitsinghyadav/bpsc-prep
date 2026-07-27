import '../../domain/models/chapter.dart';
import '../../domain/repositories/chapter_repository.dart';
import '../dummy/dummy_chapters.dart';

class ChapterRepositoryImpl implements ChapterRepository {
  @override
  List<Chapter> getChaptersBySubject(int subjectId) {
    return dummyChapters
        .where((chapter) => chapter.subjectId == subjectId)
        .toList();
  }
}