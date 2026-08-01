import '../../domain/models/topic.dart';
import '../../domain/repositories/topic_repository.dart';
import '../datasources/question_local_datasource.dart';

class TopicRepositoryImpl implements TopicRepository {
  final QuestionLocalDataSource _dataSource;

  TopicRepositoryImpl(this._dataSource);

  @override
  Future<List<Topic>> getTopicsByChapter(int chapterId) {
    return _dataSource.getTopicsByChapter(chapterId);
  }
}
