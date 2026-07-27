import '../../domain/models/question.dart';
import '../../domain/repositories/question_repository.dart';
import '../dummy/dummy_questions.dart';

class QuestionRepositoryImpl implements QuestionRepository {
  @override
  List<Question> getQuestionsByChapter(int chapterId) {
    return dummyQuestions
        .where((question) => question.chapterId == chapterId)
        .toList();
  }
}