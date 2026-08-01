import '../models/topic.dart';

abstract class TopicRepository {
  Future<List<Topic>> getTopicsByChapter(int chapterId);
}
