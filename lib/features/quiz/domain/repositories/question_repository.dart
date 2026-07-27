import '../models/question.dart';

abstract class QuestionRepository {
  List<Question> getQuestionsByChapter(int chapterId);
}