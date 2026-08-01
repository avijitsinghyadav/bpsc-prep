import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/providers/database_provider.dart';
import '../../data/datasources/question_local_datasource.dart';
import '../../data/repositories/chapter_repository_impl.dart';
import '../../data/repositories/question_repository_impl.dart';
import '../../data/repositories/topic_repository_impl.dart';
import '../../domain/models/chapter.dart';
import '../../domain/models/question.dart';
import '../../domain/models/topic.dart';
import '../../domain/repositories/chapter_repository.dart';
import '../../domain/repositories/question_repository.dart';
import '../../domain/repositories/topic_repository.dart';

/// Single, real, DB-backed data-access class used by every repository below
/// -- Drift query logic for chapters/topics/questions lives here once, not
/// duplicated per repository.
final questionLocalDataSourceProvider =
    Provider<QuestionLocalDataSource>((ref) {
  final database = ref.watch(appDatabaseProvider);
  return QuestionLocalDataSource(database);
});

final chapterRepositoryProvider = Provider<ChapterRepository>((ref) {
  return ChapterRepositoryImpl(ref.watch(questionLocalDataSourceProvider));
});

final topicRepositoryProvider = Provider<TopicRepository>((ref) {
  return TopicRepositoryImpl(ref.watch(questionLocalDataSourceProvider));
});

final questionRepositoryProvider = Provider<QuestionRepository>((ref) {
  return QuestionRepositoryImpl(ref.watch(questionLocalDataSourceProvider));
});

/// Chapters for a given subject.
final chaptersProvider =
    FutureProvider.family<List<Chapter>, int>((ref, subjectId) {
  return ref.watch(chapterRepositoryProvider).getChaptersBySubject(subjectId);
});

/// Topics for a given chapter. Empty list means the chapter has no topic
/// breakdown and navigation should skip the topic list screen.
final topicsProvider =
    FutureProvider.family<List<Topic>, int>((ref, chapterId) {
  return ref.watch(topicRepositoryProvider).getTopicsByChapter(chapterId);
});

/// Identifies one quiz/practice run: a chapter, optionally narrowed to a
/// single topic within it.
typedef QuestionRunKey = ({int chapterId, String? topic});

/// Questions for a run -- by chapter alone, or by chapter+topic when a topic
/// was selected from the topic list.
final questionsForRunProvider =
    FutureProvider.family<List<Question>, QuestionRunKey>((ref, key) {
  final repository = ref.watch(questionRepositoryProvider);

  if (key.topic == null || key.topic!.isEmpty) {
    return repository.getQuestionsByChapter(key.chapterId);
  }

  return repository.getQuestionsByTopic(key.chapterId, key.topic!);
});
