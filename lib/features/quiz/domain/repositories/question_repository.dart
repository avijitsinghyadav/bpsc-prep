import '../models/question.dart';

abstract class QuestionRepository {
  Future<List<Question>> getQuestionsByChapter(int chapterId);

  Future<List<Question>> getQuestionsByTopic(int chapterId, String topic);
}
