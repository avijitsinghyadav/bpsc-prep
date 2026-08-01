import '../../domain/models/chapter.dart';
import '../../domain/repositories/chapter_repository.dart';
import '../datasources/question_local_datasource.dart';

class ChapterRepositoryImpl implements ChapterRepository {
  final QuestionLocalDataSource _dataSource;

  ChapterRepositoryImpl(this._dataSource);

  @override
  Future<List<Chapter>> getChaptersBySubject(int subjectId) {
    return _dataSource.getChaptersBySubject(subjectId);
  }
}
