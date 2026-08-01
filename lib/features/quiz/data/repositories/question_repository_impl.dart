import '../../domain/models/question.dart';
import '../../domain/repositories/question_repository.dart';
import '../datasources/question_local_datasource.dart';

class QuestionRepositoryImpl implements QuestionRepository {
  final QuestionLocalDataSource _dataSource;

  QuestionRepositoryImpl(this._dataSource);

  @override
  Future<List<Question>> getQuestionsByChapter(int chapterId) {
    return _dataSource.getQuestionsByChapter(chapterId);
  }

  @override
  Future<List<Question>> getQuestionsByTopic(int chapterId, String topic) {
    return _dataSource.getQuestionsByTopic(chapterId, topic);
  }
}
