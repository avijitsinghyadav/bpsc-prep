class QuizSettings {
  final int questionCount;
  final Duration? timer;
  final bool randomOrder;

  const QuizSettings({
    required this.questionCount,
    required this.timer,
    required this.randomOrder,
  });
}