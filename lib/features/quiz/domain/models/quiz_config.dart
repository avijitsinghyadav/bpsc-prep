import 'package:bpsc_prep/features/quiz/domain/models/chapter.dart';
import 'package:bpsc_prep/features/quiz/domain/models/study_mode.dart';

class QuizConfig {
  final Chapter chapter;
  final StudyMode mode;

  const QuizConfig({
    required this.chapter,
    required this.mode,
  });
}