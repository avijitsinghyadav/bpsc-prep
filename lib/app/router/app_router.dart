import 'package:go_router/go_router.dart';

import '../../features/home/presentation/pages/home_page.dart';
import '../../features/quiz/presentation/pages/chapter_list_page.dart';
import '../../features/quiz/presentation/pages/quiz_page.dart';
import '../../features/quiz/presentation/pages/study_mode_page.dart';
import '../../features/quiz/presentation/pages/subject_details_page.dart';
import '../../features/quiz/presentation/pages/topic_list_page.dart';
import '../../features/quiz/domain/models/chapter.dart';
import '../../features/quiz/domain/models/study_mode.dart';
import '../../features/splash/presentation/splash_page.dart';
import '../../core/database/models/subject_model.dart';

final GoRouter appRouter = GoRouter(
  initialLocation: '/',
  routes: [
    GoRoute(
      path: '/',
      builder: (context, state) => const SplashPage(),
    ),

    GoRoute(
      path: '/home',
      builder: (context, state) => const HomePage(),
    ),

    GoRoute(
      path: '/subject',
      builder: (context, state) {
        final subject = state.extra as SubjectModel;

        return SubjectDetailsPage(
          subject: subject,
        );
      },
    ),

    GoRoute(
      path: '/chapters',
      builder: (context, state) {
        final subject = state.extra as SubjectModel;

        return ChapterListPage(
          subject: subject,
        );
      },
    ),

    GoRoute(
      path: '/topics',
      builder: (context, state) {
        final chapter = state.extra as Chapter;

        return TopicListPage(
          chapter: chapter,
        );
      },
    ),

    GoRoute(
      path: '/study-mode',
      builder: (context, state) {
        final data = state.extra as Map<String, dynamic>;

        return StudyModePage(
          chapter: data['chapter'] as Chapter,
          topic: data['topic'] as String?,
        );
      },
    ),

    GoRoute(
      path: '/quiz',
      builder: (context, state) {
        final data = state.extra as Map<String, dynamic>;

        return QuizPage(
          chapter: data['chapter'] as Chapter,
          mode: data['mode'] as StudyMode,
          topic: data['topic'] as String?,
        );
      },
    ),
  ],
);