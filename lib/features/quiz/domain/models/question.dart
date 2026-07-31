class Question {
  final int id;
  final int subjectId;
  final int chapterId;

  final String question;

  final String optionA;
  final String optionB;
  final String optionC;
  final String optionD;

  /// "A", "B", "C", "D"
  final String correctAnswer;

  final String explanation;

  final String? imagePath;

  final int? year;

  final String? exam;

  final bool isPreviousYear;

  const Question({
    required this.id,
    required this.subjectId,
    required this.chapterId,
    required this.question,
    required this.optionA,
    required this.optionB,
    required this.optionC,
    required this.optionD,
    required this.correctAnswer,
    required this.explanation,
    this.imagePath,
    this.year,
    this.exam,
    this.isPreviousYear = false,
  });

  List<String> get options => [
        optionA,
        optionB,
        optionC,
        optionD,
      ];

  int get correctAnswerIndex {
    switch (correctAnswer.toUpperCase()) {
      case 'A':
        return 0;
      case 'B':
        return 1;
      case 'C':
        return 2;
      case 'D':
        return 3;
      default:
        return -1;
    }
  }
}