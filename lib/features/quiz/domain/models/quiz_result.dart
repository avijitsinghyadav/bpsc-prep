class QuizResult {
  final int totalQuestions;
  final int correct;
  final int incorrect;
  final int skipped;
  final double accuracy;
  final Duration? timeTaken;

  const QuizResult({
    required this.totalQuestions,
    required this.correct,
    required this.incorrect,
    required this.skipped,
    required this.accuracy,
    this.timeTaken,
  });
}